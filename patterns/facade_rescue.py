"""
FACADE PATTERN
--------------
FoodRescueFacade is the one simple entry point the web pages use.
Behind it are several services (accounts, donations, requests, pickups,
reviews, reports, notifications). A page calls one method, for example
approve_request(), and the facade does all the steps in the right order.
"""
from datetime import datetime

from patterns.adapter_notify import NotificationService
from patterns.builder_donation import DonationBuilder
from patterns.decorator_badges import decorate
from patterns.factory_user import UserFactory
from patterns.singleton_db import Database
from services import (AccountService, DonationService, PickupService,
                      ReportService, RequestService, ReviewService)


class FoodRescueFacade:
    def __init__(self):
        self.accounts = AccountService()
        self.donations = DonationService()
        self.requests = RequestService()
        self.pickups = PickupService()
        self.reviews = ReviewService()
        self.reports = ReportService()
        self.notifier = NotificationService()

    # ---------- Accounts and profile ----------

    def register(self, name, email, password, role, phone="", address=""):
        if role not in UserFactory.SIGNUP_ROLES:
            raise ValueError("Please choose a valid role.")
        if not name.strip() or not email.strip() or len(password) < 6:
            raise ValueError("Name and email are required, and the password needs 6+ characters.")
        if self.accounts.find_by_email(email.strip().lower()):
            raise ValueError("An account with this email already exists.")
        user_id = self.accounts.register(name.strip(), email.strip().lower(), password,
                                         role, phone.strip(), address.strip())
        self.notifier.notify(user_id, "Welcome to Feed the Forgotten!")
        return user_id

    def login(self, email, password):
        row = self.accounts.check_login(email.strip().lower(), password)
        if row is None:
            raise ValueError("Wrong email or password.")
        if not row["is_active"]:
            raise ValueError("This account has been deactivated by an admin.")
        return UserFactory.create(row)

    def get_user(self, user_id):
        return self.accounts.get_user(user_id)

    def update_profile(self, user, name, phone, address):
        if not name.strip():
            raise ValueError("Name is required.")
        self.accounts.update_profile(user.id, name.strip(), phone.strip(), address.strip())

    def public_profile(self, user_id):
        user = self.accounts.get_user(user_id)
        if user is None:
            raise ValueError("User not found.")
        reviews = self.reviews.for_user(user_id)
        average = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else None
        return user, reviews, average

    # ---------- Donations ----------

    def _build_donation(self, form, check_future=True):
        return (DonationBuilder()
                .title(form.get("title"))
                .food_type(form.get("food_type"))
                .quantity(form.get("quantity"))
                .unit(form.get("unit"))
                .location(form.get("location"))
                .pickup_deadline(form.get("pickup_deadline"))
                .notes(form.get("notes"))
                .vegetarian(form.get("is_vegetarian"))
                .build(check_future))

    def _own_donation(self, user, donation_id):
        donation = self.donations.get(donation_id)
        if donation is None:
            raise ValueError("Donation not found.")
        if donation["donor_id"] != user.id:
            raise PermissionError("This is not your donation.")
        return donation

    def post_donation(self, user, form):
        if not user.can_donate:
            raise PermissionError("Only donors can post food.")
        return self.donations.create(user.id, self._build_donation(form))

    def update_donation(self, user, donation_id, form):
        donation = self._own_donation(user, donation_id)
        if donation["status"] != "available" or self._has_given_out(donation_id):
            raise ValueError("You can't edit a donation after a request has been approved.")
        self.donations.update(donation_id, self._build_donation(form))

    def _has_given_out(self, donation_id):
        return any(r["status"] in ("approved", "completed")
                   for r in self.requests.for_donation(donation_id))

    def delete_donation(self, user, donation_id):
        donation = self._own_donation(user, donation_id)
        if self._has_given_out(donation_id):
            raise ValueError("Some of this food is already approved for pickup, so it can't be removed.")
        for req in self.requests.for_donation(donation_id):
            if req["status"] == "pending":
                self.notifier.notify(req["receiver_id"],
                                     f"The donation '{donation['title']}' was removed by the donor.")
        self.donations.delete(donation_id)

    def search(self, keyword="", food_type="", location=""):
        return [decorate(d) for d in self.donations.search(keyword, food_type, location)]

    def donation_details(self, user, donation_id):
        donation = self.donations.get(donation_id)
        if donation is None:
            raise ValueError("Donation not found.")
        info = {
            "donation": decorate(donation),
            "requests": [],
            "my_request": None,
            "expired": donation["pickup_deadline"] <= datetime.now(),
            "can_edit": not self._has_given_out(donation_id),
        }
        if user and user.id == donation["donor_id"]:
            info["requests"] = self.requests.for_donation(donation_id)
        elif user and user.can_request:
            info["my_request"] = self.requests.find(donation_id, user.id)
        return info

    # ---------- Requests, approval and pickups ----------

    def request_food(self, user, donation_id, quantity, message):
        if not user.can_request:
            raise PermissionError("Only receivers and NGOs can request food.")
        donation = self.donations.get(donation_id)
        if donation is None or donation["status"] != "available":
            raise ValueError("This donation is no longer available.")
        if donation["pickup_deadline"] <= datetime.now():
            raise ValueError("The pickup deadline for this donation has passed.")
        if self.requests.find(donation_id, user.id):
            raise ValueError("You have already requested this donation.")
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            quantity = 0
        if quantity < 1:
            raise ValueError("Please enter how much you need (1 or more).")
        if quantity > donation["quantity"]:
            raise ValueError(f"Insufficient quantity: only {donation['quantity']} "
                             f"{donation['unit']} left.")
        self.requests.create(donation_id, user.id, quantity, message.strip())
        self.notifier.notify(donation["donor_id"],
                             f"{user.name} requested {quantity} {donation['unit']} "
                             f"of your donation '{donation['title']}'.")

    def _own_pending_request(self, user, request_id):
        req = self.requests.get(request_id)
        if req is None:
            raise ValueError("Request not found.")
        if req["donor_id"] != user.id:
            raise PermissionError("This request is not for your donation.")
        if req["status"] != "pending":
            raise ValueError("This request has already been answered.")
        return req

    def approve_request(self, user, request_id, pickup_time_text):
        """One call does every step: check stock, take the amount off, schedule pickup, notify."""
        req = self._own_pending_request(user, request_id)
        if req["quantity"] > req["remaining"]:
            raise ValueError(f"Insufficient quantity: only {req['remaining']} {req['unit']} left, "
                             f"but {req['receiver_name']} asked for {req['quantity']}.")
        try:
            pickup_time = datetime.strptime(pickup_time_text, "%Y-%m-%dT%H:%M")
        except (TypeError, ValueError):
            raise ValueError("Please choose a pickup time.")

        self.requests.set_status(request_id, "approved")
        self.donations.take_quantity(req["donation_id"], req["quantity"])
        self.pickups.create(request_id, pickup_time)
        self.notifier.notify(
            req["receiver_id"],
            f"Your request for {req['quantity']} {req['unit']} of '{req['title']}' was approved. "
            f"Pickup at {pickup_time:%d %b %Y, %I:%M %p} from {req['location']}.",
        )
        left = req["remaining"] - req["quantity"]
        if left == 0:
            # Nothing left: close the donation and decline anyone still waiting.
            self.donations.set_status(req["donation_id"], "reserved")
            for other in self.requests.for_donation(req["donation_id"]):
                if other["status"] == "pending":
                    self.requests.set_status(other["id"], "rejected")
                    self.notifier.notify(other["receiver_id"],
                                         f"Sorry, '{req['title']}' has run out.")

    def reject_request(self, user, request_id):
        req = self._own_pending_request(user, request_id)
        self.requests.set_status(request_id, "rejected")
        self.notifier.notify(req["receiver_id"], f"Your request for '{req['title']}' was declined.")

    def open_pickups(self):
        return self.pickups.open_pickups()

    def take_pickup(self, user, pickup_id):
        if not user.can_volunteer:
            raise PermissionError("Only volunteers and NGOs can take pickups.")
        pickup = self.pickups.get(pickup_id)
        if pickup is None or pickup["volunteer_id"] is not None or pickup["status"] != "scheduled":
            raise ValueError("This pickup is no longer open.")
        self.pickups.assign(pickup_id, user.id)
        req = self.requests.get(pickup["request_id"])
        message = f"{user.name} will help deliver '{req['title']}'."
        self.notifier.notify(req["donor_id"], message)
        self.notifier.notify(req["receiver_id"], message)

    def complete_pickup(self, user, request_id):
        req = self.requests.get(request_id)
        if req is None or req["status"] != "approved":
            raise ValueError("This pickup can't be completed.")
        if user.id not in (req["donor_id"], req["receiver_id"], req["volunteer_id"]):
            raise PermissionError("You are not part of this pickup.")
        self.requests.set_status(request_id, "completed")
        self.pickups.complete(req["pickup_id"])
        # The donation is finished when nothing is left and every pickup is done.
        still_open = [r for r in self.requests.for_donation(req["donation_id"])
                      if r["status"] == "approved"]
        if req["remaining"] == 0 and not still_open:
            self.donations.set_status(req["donation_id"], "completed")
        for person in {req["donor_id"], req["receiver_id"], req["volunteer_id"]} - {None, user.id}:
            self.notifier.notify(person, f"'{req['title']}' was picked up. You can now leave a review.")

    # ---------- Reviews and reports ----------

    def review_target(self, user, request_id):
        """Returns (request, person being reviewed) if the user may review this pickup."""
        req = self.requests.get(request_id)
        if req is None or req["status"] != "completed":
            raise ValueError("You can review only after the pickup is completed.")
        if user.id == req["donor_id"]:
            other_id, other_name = req["receiver_id"], req["receiver_name"]
        elif user.id == req["receiver_id"]:
            other_id, other_name = req["donor_id"], req["donor_name"]
        else:
            raise PermissionError("You are not part of this pickup.")
        if self.reviews.exists(request_id, user.id):
            raise ValueError("You have already reviewed this pickup.")
        return req, other_id, other_name

    def add_review(self, user, request_id, rating, comment):
        req, other_id, _ = self.review_target(user, request_id)
        try:
            rating = int(rating)
        except (TypeError, ValueError):
            rating = 0
        if rating < 1 or rating > 5:
            raise ValueError("Rating must be from 1 to 5.")
        self.reviews.add(request_id, user.id, other_id, rating, comment.strip())
        self.notifier.notify(other_id, f"{user.name} gave you {rating} stars for '{req['title']}'.")

    def report_donation(self, user, donation_id, reason):
        if not reason.strip():
            raise ValueError("Please say what is wrong.")
        if self.donations.get(donation_id) is None:
            raise ValueError("Donation not found.")
        self.reports.add(user.id, donation_id, reason.strip())

    # ---------- Notifications, dashboard and history ----------

    def notifications(self, user):
        rows = Database().fetch_all(
            "SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC, id DESC",
            (user.id,),
        )
        Database().execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (user.id,))
        return rows

    def unread_count(self, user):
        row = Database().fetch_one(
            "SELECT COUNT(*) AS n FROM notifications WHERE user_id = %s AND is_read = 0", (user.id,)
        )
        return row["n"]

    def dashboard(self, user):
        data = {}
        if user.can_donate:
            data["donations"] = [d for d in self.donations.by_donor(user.id)
                                 if d["status"] != "completed"]
            data["to_answer"] = [r for d in data["donations"]
                                 for r in self.requests.for_donation(d["id"])
                                 if r["status"] in ("pending", "approved")]
        if user.can_request:
            data["my_requests"] = [r for r in self.requests.by_receiver(user.id)
                                   if r["status"] in ("pending", "approved")]
        if user.can_volunteer:
            data["open_pickups"] = self.pickups.open_pickups()
            data["my_pickups"] = [p for p in self.pickups.by_volunteer(user.id)
                                  if p["pickup_status"] == "assigned"]
        return data

    def history(self, user):
        data = {}
        if user.can_donate:
            data["donations"] = self.donations.by_donor(user.id)
            data["given"] = [r for d in data["donations"]
                             for r in self.requests.for_donation(d["id"])
                             if r["status"] == "completed"]
        if user.can_request:
            data["requests"] = self.requests.by_receiver(user.id)
        if user.can_volunteer:
            data["pickups"] = self.pickups.by_volunteer(user.id)
        return data
