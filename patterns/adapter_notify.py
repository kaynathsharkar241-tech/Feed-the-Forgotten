from abc import ABC, abstractmethod

from patterns.singleton_db import Database


class Notifier(ABC):

    @abstractmethod
    def send(self, user_id, message):
        pass


class InAppNotifier(Notifier):

    def send(self, user_id, message):
        Database.get_instance().execute(
            "INSERT INTO notifications (user_id, message) VALUES (%s, %s)",
            (user_id, message),
        )


class EmailService:

    def send_email(self, to_address, subject, body):
        print(f"[EMAIL] To: {to_address} | {subject} | {body}")


class EmailAdapter(Notifier):
    def __init__(self, email_service):
        self._email_service = email_service

    def send(self, user_id, message):
        user = Database.get_instance().fetch_one("SELECT email FROM users WHERE id = %s", (user_id,))
        if user:
            self._email_service.send_email(user["email"], "Feed the Forgotten", message)


class NotificationService:

    def __init__(self):
        self._notifiers = [InAppNotifier(), EmailAdapter(EmailService())]

    def notify(self, user_id, message):
        for notifier in self._notifiers:
            notifier.send(user_id, message)
