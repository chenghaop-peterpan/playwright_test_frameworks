Feature: Shopping Cart and Checkout on Swag Labs
  As an authenticated shopper
  I want to manage items in my shopping cart and complete checkout
  So that I can purchase selected products accurately

  Background:
    Given the user is signed in as "standard_user"

  @smoke @cart @p0
  Scenario: Add two products to cart and verify cart badge and contents
    When the user adds "Sauce Labs Backpack" to the cart
    And the user adds "Sauce Labs Bike Light" to the cart
    Then the cart badge should display "2"
    When the user opens the shopping cart
    Then the cart should contain "Sauce Labs Backpack" and "Sauce Labs Bike Light"

  @cart @p1 @regression
  Scenario: Remove an item from the shopping cart updates the cart badge
    When the user adds "Sauce Labs Backpack" to the cart
    And the user adds "Sauce Labs Bike Light" to the cart
    And the user opens the shopping cart
    And the user removes "Sauce Labs Bike Light" from the cart
    Then the cart badge should display "1"
    And the cart should contain only "Sauce Labs Backpack"

  @cart @p0
  Scenario: Complete end-to-end checkout for a selected product
    When the user adds "Sauce Labs Backpack" to the cart
    And the user opens the shopping cart
    And the user completes checkout for "Peter" "Pan" with postal code "10001"
    Then the order confirmation should display "Thank you for your order!"
    And the cart badge should be hidden
