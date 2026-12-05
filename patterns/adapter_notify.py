"""
ADAPTER PATTERN
---------------
The app always sends notifications the same way: notifier.send(user_id, message).

EmailService is like an outside library: its method is different
(send_email(to_address, subject, body)) and it needs an email address,
not a user id. EmailAdapter converts our call into the call it expects,
so the rest of the app never has to know how email works.
"""
from patterns.singleton_db import Database


class Notifier:
    """The interface the app uses."""

    def send(self, user_id, message):
        raise NotImplementedError


class InAppNotifier(Notifier):
    """Saves the notification so the user sees it on the Notifications page."""

    def send(self, user_id, message):
        Database().execute(
            "INSERT INTO notifications (user_id, message) VALUES (%s, %s)",
            (user_id, message),
        )


class EmailService:
    """Stands in for a real email library. For this project it prints to the terminal."""

    def send_email(self, to_address, subject, body):
        print(f"[EMAIL] To: {to_address} | {subject} | {body}")


class EmailAdapter(Notifier):
    def __init__(self, email_service):
        self._email_service = email_service

    def send(self, user_id, message):
        user = Database().fetch_one("SELECT email FROM users WHERE id = %s", (user_id,))
        if user:
            self._email_service.send_email(user["email"], "Feed the Forgotten", message)


class NotificationService:
    """Sends each message through every notifier (in-app and email)."""

    def __init__(self):
        self._notifiers = [InAppNotifier(), EmailAdapter(EmailService())]

    def notify(self, user_id, message):
        for notifier in self._notifiers:
            notifier.send(user_id, message)
