class User:
    role = "user"
    can_donate = False
    can_request = False
    can_volunteer = False
    is_admin = False

    def __init__(self, row):
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
        self.phone = row.get("phone") or ""
        self.address = row.get("address") or ""

    @property
    def role_label(self):
        return self.role.capitalize() if self.role != "ngo" else "NGO"


class Donor(User):
    role = "donor"
    can_donate = True


class Receiver(User):
    role = "receiver"
    can_request = True


class Volunteer(User):
    role = "volunteer"
    can_volunteer = True


class NGO(User):
    role = "ngo"
    can_request = True
    can_volunteer = True


class Admin(User):
    role = "admin"
    is_admin = True


class UserFactory:
    _types = {
        "donor": Donor,
        "receiver": Receiver,
        "volunteer": Volunteer,
        "ngo": NGO,
        "admin": Admin,
    }

    SIGNUP_ROLES = ["donor", "receiver", "volunteer", "ngo"]

    @classmethod
    def create(cls, row):
        user_class = cls._types.get(row["role"])
        if user_class is None:
            raise ValueError(f"Unknown role: {row['role']}")
        return user_class(row)
