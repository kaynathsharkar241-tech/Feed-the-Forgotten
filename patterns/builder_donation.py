"""
BUILDER PATTERN
---------------
A donation has many fields. DonationBuilder sets them one step at a time,
checks them, and build() returns a finished Donation only if it is valid.

    donation = (DonationBuilder()
                .title("Rice and curry")
                .quantity("10")
                .unit("plates")
                .location("Bashundhara R/A")
                .pickup_deadline("2026-12-06T20:00")
                .build())
"""
from dataclasses import dataclass
from datetime import datetime

FOOD_TYPES = ["Cooked meal", "Bakery", "Fruits & vegetables", "Packaged food", "Drinks", "Other"]


@dataclass
class Donation:
    title: str
    food_type: str
    quantity: int
    unit: str
    location: str
    pickup_deadline: datetime
    notes: str
    is_vegetarian: bool


class DonationBuilder:
    def __init__(self):
        self._title = ""
        self._food_type = "Other"
        self._quantity = None
        self._unit = ""
        self._location = ""
        self._pickup_deadline = None
        self._notes = ""
        self._is_vegetarian = False
        self._errors = []

    def title(self, value):
        self._title = (value or "").strip()
        return self

    def food_type(self, value):
        self._food_type = value if value in FOOD_TYPES else "Other"
        return self

    def quantity(self, value):
        try:
            self._quantity = int(value)
        except (TypeError, ValueError):
            self._quantity = None
        return self

    def unit(self, value):
        self._unit = (value or "").strip()
        return self

    def location(self, value):
        self._location = (value or "").strip()
        return self

    def pickup_deadline(self, value):
        try:
            self._pickup_deadline = datetime.strptime(value, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            self._errors.append("Pickup deadline is not a valid date and time.")
        return self

    def notes(self, value):
        self._notes = (value or "").strip()
        return self

    def vegetarian(self, value):
        self._is_vegetarian = bool(value)
        return self

    def build(self, check_future=True):
        errors = list(self._errors)
        if not self._title:
            errors.append("Title is required.")
        if self._quantity is None or self._quantity < 1:
            errors.append("Quantity must be a whole number of 1 or more.")
        if not self._unit:
            errors.append("Unit is required (for example plates, kg or pieces).")
        if not self._location:
            errors.append("Pickup location is required.")
        if self._pickup_deadline is None and not self._errors:
            errors.append("Pickup deadline is required.")
        if check_future and self._pickup_deadline and self._pickup_deadline <= datetime.now():
            errors.append("Pickup deadline must be in the future.")
        if errors:
            raise ValueError(" ".join(errors))
        return Donation(
            self._title, self._food_type, self._quantity, self._unit, self._location,
            self._pickup_deadline, self._notes, self._is_vegetarian,
        )
