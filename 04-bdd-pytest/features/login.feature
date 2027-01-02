Feature: User Authentication on Swag Labs
  As a registered customer
  I want to sign in with valid credentials and see clear errors for invalid credentials
  So that I can securely access the product catalog

  @smoke @auth @p0
  Scenario: Standard user logs in successfully
    Given the user is on the SauceDemo login page
    When the user logs in as "standard_user" with password "secret_sauce"
    Then the user should see the Products catalog page

  @auth @p1 @regression
  Scenario Outline: Unsuccessful login shows a clear error message
    Given the user is on the SauceDemo login page
    When the user logs in as "<username>" with password "<password>"
    Then the login error banner should contain "<error_message>"

    Examples:
      | username        | password       | error_message                                             |
      | locked_out_user | secret_sauce   | Sorry, this user has been locked out.                     |
      | standard_user   | wrong_password | Username and password do not match any user in this service |
