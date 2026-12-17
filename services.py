from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from patterns.singleton_db import Database
from patterns.factory_user import UserFactory

DONATION_SELECT = """
    SELECT d.*, u.name AS donor_name
    FROM donations d JOIN users u ON u.id = d.donor_id
"""

REQUEST_SELECT = """
    SELECT r.*, d.title, d.location, d.donor_id, d.status AS donation_status,
           d.unit, d.quantity AS remaining,
           rec.name AS receiver_name, don.name AS donor_name,
           p.id AS pickup_id, p.pickup_time, p.volunteer_id, p.status AS pickup_status,
           vol.name AS volunteer_name
    FROM requests r
    JOIN donations d ON d.id = r.donation_id
    JOIN users rec ON rec.id = r.receiver_id
    JOIN users don ON don.id = d.donor_id
    LEFT JOIN pickups p ON p.request_id = r.id
    LEFT JOIN users vol ON vol.id = p.volunteer_id
"""


class AccountService:
    def register(self, name, email, password, role, phone, address):
        return Database.get_instance().execute(
            "INSERT INTO users (name, email, password_hash, role, phone, address) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (name, email, generate_password_hash(password), role, phone, address),
        )

    def find_by_email(self, email):
        return Database.get_instance().fetch_one("SELECT * FROM users WHERE email = %s", (email,))

    def check_login(self, email, password):
        row = self.find_by_email(email)
        if row and check_password_hash(row["password_hash"], password):
            return row
        return None

    def get_user(self, user_id):
        row = Database.get_instance().fetch_one("SELECT * FROM users WHERE id = %s", (user_id,))
        if row is None or not row["is_active"]:
            return None
        return UserFactory.create(row)

    def update_profile(self, user_id, name, phone, address):
        Database.get_instance().execute(
            "UPDATE users SET name = %s, phone = %s, address = %s WHERE id = %s",
            (name, phone, address, user_id),
        )


class DonationService:
    def create(self, donor_id, d):
        return Database.get_instance().execute(
            "INSERT INTO donations (donor_id, title, food_type, quantity, unit, location, "
            "pickup_deadline, notes, is_vegetarian) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (donor_id, d.title, d.food_type, d.quantity, d.unit, d.location,
             d.pickup_deadline, d.notes, d.is_vegetarian),
        )

    def update(self, donation_id, d):
        Database.get_instance().execute(
            "UPDATE donations SET title = %s, food_type = %s, quantity = %s, unit = %s, "
            "location = %s, pickup_deadline = %s, notes = %s, is_vegetarian = %s WHERE id = %s",
            (d.title, d.food_type, d.quantity, d.unit, d.location, d.pickup_deadline,
             d.notes, d.is_vegetarian, donation_id),
        )

    def delete(self, donation_id):
        Database.get_instance().execute("DELETE FROM donations WHERE id = %s", (donation_id,))

    def get(self, donation_id):
        return Database.get_instance().fetch_one(DONATION_SELECT + " WHERE d.id = %s", (donation_id,))

    def set_status(self, donation_id, status):
        Database.get_instance().execute("UPDATE donations SET status = %s WHERE id = %s", (status, donation_id))

    def take_quantity(self, donation_id, amount):
        Database.get_instance().execute("UPDATE donations SET quantity = quantity - %s WHERE id = %s",
                           (amount, donation_id))

    def search(self, keyword="", food_type="", location=""):
        sql = DONATION_SELECT + " WHERE d.status = 'available' AND d.quantity > 0 AND d.pickup_deadline > %s"
        params = [datetime.now()]
        if keyword:
            sql += " AND (d.title LIKE %s OR d.notes LIKE %s)"
            params += [f"%{keyword}%", f"%{keyword}%"]
        if food_type:
            sql += " AND d.food_type = %s"
            params.append(food_type)
        if location:
            sql += " AND d.location LIKE %s"
            params.append(f"%{location}%")
        sql += " ORDER BY d.pickup_deadline"
        return Database.get_instance().fetch_all(sql, params)

    def by_donor(self, donor_id):
        return Database.get_instance().fetch_all(
            DONATION_SELECT + " WHERE d.donor_id = %s ORDER BY d.created_at DESC", (donor_id,)
        )


class RequestService:
    def create(self, donation_id, receiver_id, quantity, message):
        return Database.get_instance().execute(
            "INSERT INTO requests (donation_id, receiver_id, quantity, message) "
            "VALUES (%s, %s, %s, %s)",
            (donation_id, receiver_id, quantity, message),
        )

    def get(self, request_id):
        return Database.get_instance().fetch_one(REQUEST_SELECT + " WHERE r.id = %s", (request_id,))

    def for_donation(self, donation_id):
        return Database.get_instance().fetch_all(
            REQUEST_SELECT + " WHERE r.donation_id = %s ORDER BY r.created_at", (donation_id,)
        )

    def by_receiver(self, receiver_id):
        return Database.get_instance().fetch_all(
            REQUEST_SELECT + " WHERE r.receiver_id = %s ORDER BY r.created_at DESC", (receiver_id,)
        )

    def find(self, donation_id, receiver_id):
        return Database.get_instance().fetch_one(
            "SELECT * FROM requests WHERE donation_id = %s AND receiver_id = %s",
            (donation_id, receiver_id),
        )

    def set_status(self, request_id, status):
        Database.get_instance().execute("UPDATE requests SET status = %s WHERE id = %s", (status, request_id))


class PickupService:
    def create(self, request_id, pickup_time):
        return Database.get_instance().execute(
            "INSERT INTO pickups (request_id, pickup_time) VALUES (%s, %s)",
            (request_id, pickup_time),
        )

    def get(self, pickup_id):
        return Database.get_instance().fetch_one("SELECT * FROM pickups WHERE id = %s", (pickup_id,))

    def open_pickups(self):
        return Database.get_instance().fetch_all(
            REQUEST_SELECT + " WHERE p.status = 'scheduled' AND p.volunteer_id IS NULL "
            "ORDER BY p.pickup_time"
        )

    def by_volunteer(self, volunteer_id):
        return Database.get_instance().fetch_all(
            REQUEST_SELECT + " WHERE p.volunteer_id = %s ORDER BY p.pickup_time DESC", (volunteer_id,)
        )

    def assign(self, pickup_id, volunteer_id):
        Database.get_instance().execute(
            "UPDATE pickups SET volunteer_id = %s, status = 'assigned' WHERE id = %s",
            (volunteer_id, pickup_id),
        )

    def complete(self, pickup_id):
        Database.get_instance().execute("UPDATE pickups SET status = 'completed' WHERE id = %s", (pickup_id,))


class ReviewService:
    def add(self, request_id, reviewer_id, reviewee_id, rating, comment):
        Database.get_instance().execute(
            "INSERT INTO reviews (request_id, reviewer_id, reviewee_id, rating, comment) "
            "VALUES (%s, %s, %s, %s, %s)",
            (request_id, reviewer_id, reviewee_id, rating, comment),
        )

    def exists(self, request_id, reviewer_id):
        return Database.get_instance().fetch_one(
            "SELECT id FROM reviews WHERE request_id = %s AND reviewer_id = %s",
            (request_id, reviewer_id),
        ) is not None

    def for_user(self, user_id):
        return Database.get_instance().fetch_all(
            "SELECT rv.*, u.name AS reviewer_name FROM reviews rv "
            "JOIN users u ON u.id = rv.reviewer_id WHERE rv.reviewee_id = %s "
            "ORDER BY rv.created_at DESC",
            (user_id,),
        )


class ReportService:
    def add(self, reporter_id, donation_id, reason):
        Database.get_instance().execute(
            "INSERT INTO reports (reporter_id, donation_id, reason) VALUES (%s, %s, %s)",
            (reporter_id, donation_id, reason),
        )
