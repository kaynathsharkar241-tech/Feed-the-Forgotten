import os

# Change these to match your MySQL setup, or set them as environment variables.
MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "feed_the_forgotten")

SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key")
