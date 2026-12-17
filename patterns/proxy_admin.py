import logging

from patterns.singleton_db import Database

log = logging.getLogger("admin")


class AdminService:

    def stats(self):
        db = Database.get_instance()
        return {
            "users": db.fetch_one("SELECT COUNT(*) AS n FROM users")["n"],
            "donations": db.fetch_one("SELECT COUNT(*) AS n FROM donations")["n"],
            "completed": db.fetch_one(
                "SELECT COUNT(*) AS n FROM donations WHERE status = 'completed'")["n"],
            "open_reports": db.fetch_one(
                "SELECT COUNT(*) AS n FROM reports WHERE status = 'open'")["n"],
        }

    def all_users(self):
        return Database.get_instance().fetch_all("SELECT * FROM users ORDER BY created_at DESC")

    def set_user_active(self, user_id, active):
        Database.get_instance().execute("UPDATE users SET is_active = %s WHERE id = %s", (active, user_id))

    def all_donations(self):
        return Database.get_instance().fetch_all(
            "SELECT d.*, u.name AS donor_name FROM donations d "
            "JOIN users u ON u.id = d.donor_id ORDER BY d.created_at DESC"
        )

    def delete_donation(self, donation_id):
        Database.get_instance().execute("DELETE FROM donations WHERE id = %s", (donation_id,))

    def all_reports(self):
        return Database.get_instance().fetch_all(
            "SELECT rp.*, u.name AS reporter_name, d.title "
            "FROM reports rp JOIN users u ON u.id = rp.reporter_id "
            "JOIN donations d ON d.id = rp.donation_id ORDER BY rp.status = 'open' DESC, rp.created_at DESC"
        )

    def resolve_report(self, report_id):
        Database.get_instance().execute("UPDATE reports SET status = 'resolved' WHERE id = %s", (report_id,))


class AdminServiceProxy:
    def __init__(self, user):
        self._user = user
        self._real = AdminService()

    def _check(self, action):
        if self._user is None or not self._user.is_admin:
            raise PermissionError("Only admins can do this.")
        log.warning("Admin %s (id %s): %s", self._user.email, self._user.id, action)

    def stats(self):
        self._check("viewed stats")
        return self._real.stats()

    def all_users(self):
        self._check("viewed users")
        return self._real.all_users()

    def set_user_active(self, user_id, active):
        self._check(f"set user {user_id} active={active}")
        if user_id == self._user.id:
            raise ValueError("You can't deactivate your own account.")
        self._real.set_user_active(user_id, active)

    def all_donations(self):
        self._check("viewed donations")
        return self._real.all_donations()

    def delete_donation(self, donation_id):
        self._check(f"deleted donation {donation_id}")
        self._real.delete_donation(donation_id)

    def all_reports(self):
        self._check("viewed reports")
        return self._real.all_reports()

    def resolve_report(self, report_id):
        self._check(f"resolved report {report_id}")
        self._real.resolve_report(report_id)
