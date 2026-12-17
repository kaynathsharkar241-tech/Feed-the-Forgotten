from patterns.singleton_db import Database
from patterns.adapter_notify import (EmailAdapter, EmailService, InAppNotifier,
                                     NotificationService, Notifier)


print("=========== SINGLETON ===========")
db1 = Database.get_instance()
db2 = Database.get_instance()
print("db1 id:", id(db1))
print("db2 id:", id(db2))
print("Same object?", db1 is db2)
print("Number of instances created:", Database.instance_count)

print("\nTrying to call the private constructor Database() directly:")
try:
    Database()
except RuntimeError as error:
    print("Blocked ->", error)


print("\n=========== ADAPTER ===========")
print("Trying to create the abstract Target Notifier():")
try:
    Notifier()
except TypeError as error:
    print("Blocked ->", error)

user = Database.get_instance().fetch_one("SELECT id, email FROM users ORDER BY id LIMIT 1")
print("\nSending to user", user["id"], user["email"])

print("\n1) InAppNotifier.send()  (class that already fits, like MallardDuck)")
InAppNotifier().send(user["id"], "Hello from InAppNotifier")
print("   -> saved in the notifications table")

print("\n2) EmailAdapter.send()  (adapter: send() -> send_email(), like quack() -> gooble())")
EmailAdapter(EmailService()).send(user["id"], "Hello from EmailAdapter")

print("\n3) Client NotificationService.notify() calls send() on both:")
NotificationService().notify(user["id"], "Hello from NotificationService")

print("\nNumber of Database instances created in this whole run:", Database.instance_count)
