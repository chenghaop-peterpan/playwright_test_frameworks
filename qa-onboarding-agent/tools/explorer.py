"""Stage 0-1 Hybrid SUT Explorer CLI (`tools/explorer.py`).

Uses Playwright's modern `locator("body").aria_snapshot()` API with bounded
same-origin BFS, dynamic route deduplication, destructive-link blocking, and
80/20 CAPTCHA / auth-wall fail-fast detection.

Outputs into `--output-dir` (e.g., `workspace/<slug>/`):
- `discovery_report.md`: Human & LLM-ready Markdown report with ARIA YAML snapshots.
- `discovery_signals.json`: Structured quantitative signals for `tools/router.py`.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from playwright.sync_api import ConsoleMessage, Page, Request, Response, sync_playwright

DESTRUCTIVE_KEYWORDS: tuple[str, ...] = (
    "logout",
    "log-out",
    "signout",
    "sign-out",
    "delete",
    "remove",
    "destroy",
    "checkout",
    "pay",
    "payment",
    "place-order",
    "reset",
    "unsubscribe",
)

CAPTCHA_SIGNALS: tuple[str, ...] = (
    "verify you are human",
    "attention required",
    "cloudflare",
    "turnstile",
    "recaptcha",
    "hcaptcha",
    "checking your browser",
    "access denied",
)

_UUID_SEGMENT_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_ULID_OR_HEX_ID_RE = re.compile(r"^[0-9A-Za-z]{20,}$")
_NUMERIC_ID_RE = re.compile(r"^\d+$")


@dataclass
class PageFinding:
    url: str
    route_pattern: str
    depth: int
    status: int
    title: str
    aria_snapshot: str
    captcha_detected: bool
    auth_wall_detected: bool
    same_origin_errors: list[str] = field(default_factory=list)
    third_party_warnings: list[str] = field(default_factory=list)


@dataclass
class DiscoveryResult:
    target_url: str
    profile_requested: str
    profile_resolved: str
    has_storage_state: bool
    captcha_detected: bool
    auth_wall_detected: bool
    unauthenticated_auth_wall: bool
    pages_discovered: int
    nav_modules_count: int
    api_endpoints: list[dict[str, Any]]
    api_endpoints_count: int
    same_origin_errors_count: int
    third_party_warnings_count: int
    pages: list[PageFinding]

    def to_signals(self) -> dict[str, Any]:
        """Return compact quantitative signals consumed deterministically by tools/router.py."""
        return {
            "target_url": self.target_url,
            "profile_resolved": self.profile_resolved,
            "has_storage_state": self.has_storage_state,
            "captcha_detected": self.captcha_detected,
            "auth_wall_detected": self.auth_wall_detected,
            "unauthenticated_auth_wall": self.unauthenticated_auth_wall,
            "pages_discovered": self.pages_discovered,
            "nav_modules_count": self.nav_modules_count,
            "api_endpoints_count": self.api_endpoints_count,
            "same_origin_errors_count": self.same_origin_errors_count,
            "third_party_warnings_count": self.third_party_warnings_count,
        }


def strip_query_string(url: str) -> str:
    """Strip query parameters and fragments to prevent leaking tokens or pagination loops."""
    return url.split("#", 1)[0].split("?", 1)[0]


def extract_origin(url: str) -> str:
    """Return normalized 'scheme://host[:port]' origin."""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def normalize_route_pattern(url: str) -> str:
    """Collapse numeric, UUID, and long ULID/hex path segments into `{id}` templates."""
    parsed = urlparse(strip_query_string(url))
    segments = [seg for seg in parsed.path.split("/") if seg]
    normalized: list[str] = []
    for seg in segments:
        if (
            _NUMERIC_ID_RE.match(seg)
            or _UUID_SEGMENT_RE.match(seg)
            or (_ULID_OR_HEX_ID_RE.match(seg) and any(ch.isdigit() for ch in seg))
        ):
            normalized.append("{id}")
        else:
            normalized.append(seg)
    return "/" + "/".join(normalized)


def is_destructive_link(href: str, text: str = "") -> bool:
    """Return True if a link URL or label implies a destructive or session-terminating action."""
    haystack = f"{href} {text}".lower()
    return any(keyword in haystack for keyword in DESTRUCTIVE_KEYWORDS)


def detect_captcha_signals(title: str, body_text: str, url: str = "") -> bool:
    """Detect anti-bot challenges (Cloudflare Turnstile, reCAPTCHA, hCaptcha) for fail-fast halt."""
    haystack = f"{title} {url} {body_text[:1500]}".lower()
    return any(signal in haystack for signal in CAPTCHA_SIGNALS)


def detect_auth_wall(url: str, aria_snapshot: str, *, has_storage_state: bool) -> bool:
    """Detect an unauthenticated login gate so the explorer can safely degrade to public smoke."""
    if has_storage_state:
        return False
    lower_url = url.lower()
    lower_aria = aria_snapshot.lower()
    has_login_form = (
        'textbox "password"' in lower_aria
        and ('button "login"' in lower_aria or 'button "sign in"' in lower_aria)
    )
    is_login_route = any(token in lower_url for token in ("/login", "/signin", "/auth/login"))
    return has_login_form or is_login_route


def select_discovery_profile(
    requested: str,
    *,
    has_storage_state: bool,
    api_endpoints_count: int,
) -> str:
    """Resolve `auto` discovery profile based on observed authentication and API activity."""
    if requested != "auto":
        return requested
    if has_storage_state:
        return "auth-gated"
    if api_endpoints_count >= 3:
        return "ui-api-dual"
    return "public-spa"


def _truncate_snapshot(snapshot: str, max_lines: int) -> str:
    lines = snapshot.splitlines()
    if len(lines) <= max_lines:
        return snapshot
    omitted = len(lines) - max_lines
    return "\n".join(lines[:max_lines]) + f"\n# ... ({omitted} lines truncated for token budget)"


def _collect_same_origin_links(page: Page, target_origin: str) -> list[str]:
    raw_links: list[dict[str, str]] = page.eval_on_selector_all(
        "a[href]",
        "els => els.map(e => ({ href: e.getAttribute('href') || '', text: (e.innerText || '').trim() }))",
    )
    results: list[str] = []
    for item in raw_links:
        href = item["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        if is_destructive_link(href, item["text"]):
            continue
        absolute = strip_query_string(urljoin(page.url, href))
        if extract_origin(absolute) != target_origin:
            continue
        results.append(absolute)
    return results


def _count_nav_modules(page: Page, target_origin: str) -> int:
    """Estimate distinct top-level navigation modules inside <nav> or <aside>."""
    nav_hrefs: list[str] = page.eval_on_selector_all(
        "aside a[href], nav a[href]",
        "els => els.map(e => e.getAttribute('href') || '')",
    )
    patterns: set[str] = set()
    for href in nav_hrefs:
        cleaned = href.strip()
        if not cleaned or cleaned.startswith(("#", "javascript:")):
            continue
        absolute = strip_query_string(urljoin(page.url, cleaned))
        if extract_origin(absolute) == target_origin:
            pattern = normalize_route_pattern(absolute)
            if pattern != "/":
                patterns.add(pattern)
    return len(patterns)


def explore_sut(
    target_url: str,
    *,
    profile: str = "auto",
    max_depth: int = 2,
    max_pages: int = 10,
    storage_state: Path | None = None,
    timeout_ms: int = 20_000,
    max_snapshot_lines: int = 120,
) -> DiscoveryResult:
    """Run bounded Playwright read-only exploration against target_url."""
    target_origin = extract_origin(target_url)
    has_storage = bool(storage_state and storage_state.is_file())

    visited_patterns: set[str] = set()
    queue: deque[tuple[str, int]] = deque([(strip_query_string(target_url), 0)])
    pages: list[PageFinding] = []
    observed_apis: dict[tuple[str, str], int] = {}
    max_nav_modules = 0
    any_captcha = False
    any_auth_wall = False

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context_kwargs: dict[str, Any] = {"viewport": {"width": 1280, "height": 720}}
        if has_storage:
            context_kwargs["storage_state"] = str(storage_state)
        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        page.set_default_timeout(timeout_ms)
        page.set_default_navigation_timeout(max(timeout_ms, 30_000))

        try:
            while queue and len(pages) < max_pages:
                current_url, depth = queue.popleft()
                pattern = normalize_route_pattern(current_url)
                if pattern in visited_patterns:
                    continue
                visited_patterns.add(pattern)

                same_origin_errors: list[str] = []
                third_party_warnings: list[str] = []

                def on_page_error(exc: Exception) -> None:
                    same_origin_errors.append(f"pageerror: {exc}")

                def on_console(msg: ConsoleMessage) -> None:
                    if msg.type == "error":
                        third_party_warnings.append(f"console.error: {msg.text}")

                def on_response(resp: Response) -> None:
                    req: Request = resp.request
                    clean = strip_query_string(resp.url)
                    if req.resource_type in ("xhr", "fetch"):
                        observed_apis[(req.method, clean)] = resp.status
                    if resp.status >= 500:
                        entry = f"HTTP {resp.status} {req.method} {clean}"
                        if extract_origin(resp.url) == target_origin:
                            same_origin_errors.append(entry)
                        else:
                            third_party_warnings.append(entry)

                page.on("pageerror", on_page_error)
                page.on("console", on_console)
                page.on("response", on_response)

                status = 0
                try:
                    response = page.goto(current_url, wait_until="domcontentloaded")
                    status = response.status if response else 0
                    # Allow initial client-side SPA hydration / XHR calls to settle briefly
                    try:
                        page.wait_for_load_state("networkidle", timeout=4_000)
                    except Exception:
                        pass
                except Exception as exc:
                    same_origin_errors.append(f"navigation_error: {exc}")

                title = ""
                aria_raw = ""
                body_text = ""
                try:
                    title = page.title()
                    aria_raw = page.locator("body").aria_snapshot()
                    body_text = page.locator("body").inner_text()
                except Exception as exc:
                    same_origin_errors.append(f"snapshot_error: {exc}")

                captcha = detect_captcha_signals(title, body_text, page.url)
                auth_wall = detect_auth_wall(page.url, aria_raw, has_storage_state=has_storage)
                any_captcha = any_captcha or captcha
                any_auth_wall = any_auth_wall or auth_wall

                nav_count = 0
                if not captcha:
                    try:
                        nav_count = _count_nav_modules(page, target_origin)
                        max_nav_modules = max(max_nav_modules, nav_count)
                    except Exception:
                        pass

                pages.append(
                    PageFinding(
                        url=strip_query_string(page.url or current_url),
                        route_pattern=pattern,
                        depth=depth,
                        status=status,
                        title=title,
                        aria_snapshot=_truncate_snapshot(aria_raw, max_snapshot_lines),
                        captcha_detected=captcha,
                        auth_wall_detected=auth_wall,
                        same_origin_errors=same_origin_errors,
                        third_party_warnings=third_party_warnings,
                    )
                )

                page.remove_listener("pageerror", on_page_error)
                page.remove_listener("console", on_console)
                page.remove_listener("response", on_response)

                # Fail-fast halt on CAPTCHA or unauthenticated login gate
                if captcha:
                    break
                if depth < max_depth and not auth_wall:
                    try:
                        for next_url in _collect_same_origin_links(page, target_origin):
                            if normalize_route_pattern(next_url) not in visited_patterns:
                                queue.append((next_url, depth + 1))
                    except Exception:
                        pass
        finally:
            context.close()
            browser.close()

    api_list = [
        {"method": method, "url": url, "status": code}
        for (method, url), code in sorted(observed_apis.items())
    ]
    resolved_profile = select_discovery_profile(
        profile,
        has_storage_state=has_storage,
        api_endpoints_count=len(api_list),
    )

    return DiscoveryResult(
        target_url=target_url,
        profile_requested=profile,
        profile_resolved=resolved_profile,
        has_storage_state=has_storage,
        captcha_detected=any_captcha,
        auth_wall_detected=any_auth_wall,
        unauthenticated_auth_wall=any_auth_wall and not has_storage,
        pages_discovered=len(pages),
        nav_modules_count=max_nav_modules,
        api_endpoints=api_list,
        api_endpoints_count=len(api_list),
        same_origin_errors_count=sum(len(p.same_origin_errors) for p in pages),
        third_party_warnings_count=sum(len(p.third_party_warnings) for p in pages),
        pages=pages,
    )


def render_discovery_report(result: DiscoveryResult) -> str:
    """Render a clean Markdown discovery report with ARIA YAML snapshots."""
    lines: list[str] = [
        f"# SUT Discovery Report — `{result.target_url}`",
        "",
        "## 1. Summary & Guardrail Status",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Target URL | `{result.target_url}` |",
        f"| Discovery Profile | `{result.profile_resolved}` (requested: `{result.profile_requested}`) |",
        f"| Pre-authenticated `storage_state` | `{result.has_storage_state}` |",
        f"| CAPTCHA / Anti-Bot Detected | `{result.captcha_detected}` |",
        f"| Unauthenticated Auth Wall | `{result.unauthenticated_auth_wall}` |",
        f"| Pages Discovered | `{result.pages_discovered}` |",
        f"| Distinct Nav Modules | `{result.nav_modules_count}` |",
        f"| Observed API Endpoints (XHR/Fetch) | `{result.api_endpoints_count}` |",
        f"| Same-Origin Errors | `{result.same_origin_errors_count}` |",
        f"| Third-Party / Console Warnings | `{result.third_party_warnings_count}` |",
        "",
    ]

    if result.captcha_detected:
        lines.extend(
            [
                "> [!CAUTION]",
                "> CAPTCHA or anti-bot challenge detected. Exploration halted immediately per 80/20 guardrail.",
                "",
            ]
        )
    elif result.unauthenticated_auth_wall:
        lines.extend(
            [
                "> [!WARNING]",
                "> Unauthenticated login wall detected without `storage_state.json`. Degraded to public routes only.",
                "",
            ]
        )

    lines.extend(
        [
            "## 2. Discovered Routes",
            "",
            "| Depth | Route Pattern | HTTP | Title | Same-Origin Errors |",
            "| :-: | :--- | :-: | :--- | :-: |",
        ]
    )
    for finding in result.pages:
        safe_title = finding.title.replace("|", "\\|")
        lines.append(
            f"| {finding.depth} | `{finding.route_pattern}` | {finding.status} | {safe_title} | {len(finding.same_origin_errors)} |"
        )
    lines.append("")

    lines.append("## 3. Observed API Endpoints (Query-Stripped)")
    lines.append("")
    if result.api_endpoints:
        lines.extend(["| Method | Endpoint | HTTP |", "| :-: | :--- | :-: |"])
        for api in result.api_endpoints:
            lines.append(f"| `{api['method']}` | `{api['url']}` | {api['status']} |")
    else:
        lines.append("_No XHR/Fetch API requests observed during exploration._")
    lines.append("")

    lines.append("## 4. Per-Page ARIA Accessibility Tree Snapshots")
    lines.append("")
    for idx, finding in enumerate(result.pages, start=1):
        lines.append(f"### 4.{idx} `{finding.route_pattern}` — {finding.title or '(untitled)'}")
        lines.append("")
        if finding.same_origin_errors:
            lines.append("**Same-Origin Errors:**")
            for err in finding.same_origin_errors:
                lines.append(f"- `{err}`")
            lines.append("")
        lines.append("```yaml")
        lines.append(finding.aria_snapshot or "# (empty snapshot)")
        lines.append("```")
        lines.append("")

    return "\n".join(lines)


def write_outputs(result: DiscoveryResult, output_dir: Path) -> tuple[Path, Path]:
    """Write `discovery_report.md` and `discovery_signals.json` to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "discovery_report.md"
    signals_path = output_dir / "discovery_signals.json"

    report_path.write_text(render_discovery_report(result), encoding="utf-8")
    signals_path.write_text(
        json.dumps(result.to_signals(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report_path, signals_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 0-1 Hybrid Playwright SUT Explorer")
    parser.add_argument("--url", required=True, help="Target SUT entry URL")
    parser.add_argument(
        "--profile",
        default="auto",
        choices=("auto", "public-spa", "auth-gated", "ui-api-dual"),
        help="Discovery profile (default: auto)",
    )
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum BFS link depth (default: 2)")
    parser.add_argument("--max-pages", type=int, default=10, help="Maximum pages to explore (default: 10)")
    parser.add_argument("--storage-state", type=Path, default=None, help="Optional storage_state.json path")
    parser.add_argument("--output-dir", type=Path, required=True, help="Workspace output directory")
    parser.add_argument("--timeout-ms", type=int, default=20_000, help="Per-action timeout in ms")
    parser.add_argument("--max-snapshot-lines", type=int, default=120, help="Max ARIA snapshot lines per page")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    result = explore_sut(
        args.url,
        profile=args.profile,
        max_depth=args.max_depth,
        max_pages=args.max_pages,
        storage_state=args.storage_state,
        timeout_ms=args.timeout_ms,
        max_snapshot_lines=args.max_snapshot_lines,
    )
    report_path, signals_path = write_outputs(result, args.output_dir)
    print(f"Discovery report written to: {report_path}")
    print(f"Discovery signals written to: {signals_path}")
    print(json.dumps(asdict(result)["pages_discovered"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
