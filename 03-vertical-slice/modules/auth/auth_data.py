"""Domain-local test data for the Auth vertical slice."""

from __future__ import annotations

from dataclasses import dataclass

LOGIN_PATH = "/web/index.php/auth/login"


@dataclass(frozen=True)
class CredentialCase:
    case_id: str
    username: str
    password: str
    expected_error: str = ""


ADMIN_ACCOUNT = CredentialCase(
    case_id="admin_valid",
    username="Admin",
    password="admin123",
)

INVALID_CREDENTIAL_CASES = [
    CredentialCase(
        case_id="wrong_password",
        username="Admin",
        password="invalid_password_999",
        expected_error="Invalid credentials",
    ),
    CredentialCase(
        case_id="unknown_username",
        username="non_existent_user_999",
        password="admin123",
        expected_error="Invalid credentials",
    ),
]
