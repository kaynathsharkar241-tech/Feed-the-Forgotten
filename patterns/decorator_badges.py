"""
DECORATOR PATTERN
-----------------
A plain donation can be wrapped by decorators that each add a badge,
without changing the donation itself:

    BasicDonationView  ->  UrgentBadge(...)  ->  VegetarianBadge(...)

The page just calls .badges() and gets every badge the wrappers added.
"""
from datetime import datetime, timedelta


class BasicDonationView:
    def __init__(self, donation):
        self.data = donation  # the donation row from the database

    def badges(self):
        return []


class DonationDecorator:
    """Base decorator: holds the wrapped object and passes calls through."""

    def __init__(self, wrapped):
        self._wrapped = wrapped
        self.data = wrapped.data

    def badges(self):
        return self._wrapped.badges()


class UrgentBadge(DonationDecorator):
    def badges(self):
        return self._wrapped.badges() + [("Urgent", "danger")]


class VegetarianBadge(DonationDecorator):
    def badges(self):
        return self._wrapped.badges() + [("Vegetarian", "success")]


def decorate(donation):
    """Wraps a donation with every badge that applies to it."""
    view = BasicDonationView(donation)
    deadline = donation["pickup_deadline"]
    if donation["status"] == "available" and deadline - datetime.now() < timedelta(hours=2):
        view = UrgentBadge(view)
    if donation["is_vegetarian"]:
        view = VegetarianBadge(view)
    return view
