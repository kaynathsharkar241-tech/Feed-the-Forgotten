"""
FACTORY PATTERN
---------------
UserFactory.create() looks at the role and returns the right kind of user
(Donor, Receiver, Volunteer, NGO or Admin). The rest of the app never needs
an if/else on the role to know what a user is allowed to do.
"""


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

    # Roles people can choose on the sign-up page (admin is not one of them).
    SIGNUP_ROLES = ["donor", "receiver", "volunteer", "ngo"]

    @classmethod
    def create(cls, row):
        user_class = cls._types.get(row["role"])
        if user_class is None:
            raise ValueError(f"Unknown role: {row['role']}")
        return user_class(row)
