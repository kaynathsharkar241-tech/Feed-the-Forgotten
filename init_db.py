"""
Run this once:  python init_db.py
Start over with empty tables:  python init_db.py --reset   (deletes all data!)

It creates the MySQL database and tables, an admin account,
and a few sample users and donations so you can try the app.
"""
import sys
from datetime import datetime, timedelta

import pymysql

import config
from patterns.builder_donation import DonationBuilder


def create_database(reset=False):
    connection = pymysql.connect(host=config.MYSQL_HOST, port=config.MYSQL_PORT,
                                 user=config.MYSQL_USER, password=config.MYSQL_PASSWORD)
    with connection.cursor() as cursor:
        if reset:
            cursor.execute(f"DROP DATABASE IF EXISTS `{config.MYSQL_DATABASE}`")
            print("Old database deleted.")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{config.MYSQL_DATABASE}` "
                       "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    connection.close()


def create_tables():
    from patterns.singleton_db import Database
    with open("schema.sql", encoding="utf-8") as f:
        statements = [s.strip() for s in f.read().split(";")]
    for statement in statements:
        lines = [l for l in statement.splitlines() if not l.strip().startswith("--")]
        if "".join(lines).strip():
            Database().execute("\n".join(lines))


def add_sample_data():
    from patterns.singleton_db import Database
    from services import AccountService, DonationService

    if Database().fetch_one("SELECT id FROM users LIMIT 1"):
        print("Users already exist, so no sample data was added.")
        return

    accounts = AccountService()
    accounts.register("Admin", "admin@fff.com", "admin123", "admin", "", "")
    donor = accounts.register("Star Kabab", "donor@fff.com", "password123", "donor",
                              "01700000001", "Dhanmondi, Dhaka")
    accounts.register("Rahim", "receiver@fff.com", "password123", "receiver",
                      "01700000002", "Mohammadpur, Dhaka")
    accounts.register("Nadia", "volunteer@fff.com", "password123", "volunteer",
                      "01700000003", "Gulshan, Dhaka")
    accounts.register("Hope Foundation", "ngo@fff.com", "password123", "ngo",
                      "01700000004", "Mirpur, Dhaka")

    donations = DonationService()
    soon = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
    later = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    donations.create(donor, DonationBuilder().title("Chicken biryani").food_type("Cooked meal")
                     .quantity("15").unit("plates").location("Dhanmondi 27, Dhaka")
                     .pickup_deadline(soon).notes("Packed in boxes.").build())
    donations.create(donor, DonationBuilder().title("Bread and buns").food_type("Bakery")
                     .quantity("30").unit("pieces").location("Dhanmondi 27, Dhaka")
                     .pickup_deadline(later).vegetarian(True).build())
    print("Sample data added.")


if __name__ == "__main__":
    create_database(reset="--reset" in sys.argv)
    create_tables()
    add_sample_data()
    print("Database is ready.")
    print("Admin login: admin@fff.com / admin123")
    print("Sample logins (password123): donor@fff.com, receiver@fff.com, "
          "volunteer@fff.com, ngo@fff.com")
