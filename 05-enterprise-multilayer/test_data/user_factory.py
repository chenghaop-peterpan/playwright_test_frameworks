"""Dynamic Faker test data factories preventing parallel test collisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from faker import Faker

_faker = Faker("en_US")


@dataclass(frozen=True)
class DynamicUser:
    """Unique synthetic customer profile safe for parallel test execution."""

    first_name: str
    last_name: str
    email: str
    password: str
    phone: str
    street: str
    city: str
    state: str
    country: str
    postal_code: str
    dob: str

    def to_register_payload(self) -> dict[str, Any]:
        """Serialize to Practice Software Testing /users/register JSON schema."""
        return {
            "first_name": self.first_name,
            "last_name": self.last_name,
            "address": {
                "street": self.street,
                "city": self.city,
                "state": self.state,
                "country": self.country,
                "postal_code": self.postal_code,
            },
            "phone": self.phone,
            "dob": self.dob,
            "password": self.password,
            "email": self.email,
        }


def build_dynamic_user() -> DynamicUser:
    """Generate a guaranteed-unique user profile using Faker + UUID suffix."""
    unique_suffix = uuid4().hex[:8]
    return DynamicUser(
        first_name=_faker.first_name(),
        last_name=_faker.last_name(),
        email=f"qa.{unique_suffix}@example.test",
        password=f"Qa!{unique_suffix.capitalize()}9a",
        phone=_faker.numerify("555#######"),
        street=_faker.street_address(),
        city=_faker.city(),
        state=_faker.state_abbr(),
        country="US",
        postal_code=_faker.postcode(),
        dob="1992-05-14",
    )


def build_mock_product(
    *,
    name: str | None = None,
    price: float | None = None,
) -> dict[str, Any]:
    """Generate a synthetic product payload matching the /products API contract for Route-Mocked UI tests."""
    unique_id = uuid4().hex[:26].upper()
    product_name = name or f"Precision {_faker.word().capitalize()} Wrench"
    product_price = price if price is not None else round(_faker.pyfloat(min_value=9.99, max_value=199.99), 2)
    return {
        "id": unique_id,
        "name": product_name,
        "description": _faker.sentence(nb_words=10),
        "price": product_price,
        "is_location_offer": False,
        "is_rental": False,
        "co2_rating": "B",
        "in_stock": True,
        "is_eco_friendly": True,
        "product_image": {
            "id": uuid4().hex[:26].upper(),
            "by_name": "Toolshop QA",
            "by_url": "https://practicesoftwaretesting.com",
            "source_name": "Toolshop",
            "source_url": "https://practicesoftwaretesting.com",
            "file_name": "pliers01.avif",
            "title": product_name,
        },
        "category": {"id": "CAT01", "name": "Hand Tools", "slug": "hand-tools"},
        "brand": {"id": "BRD01", "name": "ForgeFlex Tools", "slug": "forgeflex-tools"},
    }
