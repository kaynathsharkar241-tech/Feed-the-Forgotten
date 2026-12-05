from datetime import datetime, timedelta


class BasicDonationView:
    def __init__(self, donation):
        self.data = donation

    def badges(self):
        return []


class DonationDecorator:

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
    view = BasicDonationView(donation)
    deadline = donation["pickup_deadline"]
    if donation["status"] == "available" and deadline - datetime.now() < timedelta(hours=2):
        view = UrgentBadge(view)
    if donation["is_vegetarian"]:
        view = VegetarianBadge(view)
    return view
