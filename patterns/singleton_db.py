"""
SINGLETON PATTERN
-----------------
Only one Database object is ever created. Every part of the app that calls
Database() gets the same object and shares the same MySQL connection.
"""
import threading

import pymysql
import pymysql.cursors

import config


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            instance = super().__new__(cls)
            instance._connection = pymysql.connect(
                host=config.MYSQL_HOST,
                port=config.MYSQL_PORT,
                user=config.MYSQL_USER,
                password=config.MYSQL_PASSWORD,
                database=config.MYSQL_DATABASE,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
            )
            instance._lock = threading.Lock()
            cls._instance = instance
        return cls._instance

    def fetch_all(self, sql, params=()):
        with self._lock:
            self._connection.ping(reconnect=True)
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        """Runs INSERT / UPDATE / DELETE. Returns the new row id for INSERT."""
        with self._lock:
            self._connection.ping(reconnect=True)
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.lastrowid
