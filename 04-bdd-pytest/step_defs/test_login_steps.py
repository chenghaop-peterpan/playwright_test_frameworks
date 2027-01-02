"""Thin pytest-bdd step definitions for features/login.feature delegating to LoginPage."""

from __future__ import annotations

from pytest_bdd import given, parsers, scenarios, then, when

from pages.login_page import LoginPage

scenarios("login.feature")


@given("the user is on the SauceDemo login page")
def open_login_page(login_page: LoginPage) -> None:
    login_page.open()


@when(parsers.parse('the user logs in as "{username}" with password "{password}"'))
def submit_login_credentials(login_page: LoginPage, username: str, password: str) -> None:
    login_page.login(username, password)


@then("the user should see the Products catalog page")
def verify_products_catalog_visible(login_page: LoginPage) -> None:
    login_page.expect_catalog_loaded()


@then(parsers.parse('the login error banner should contain "{error_message}"'))
def verify_login_error_banner(login_page: LoginPage, error_message: str) -> None:
    login_page.expect_error_contains(error_message)
