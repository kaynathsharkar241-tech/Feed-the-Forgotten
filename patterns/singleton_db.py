import threading

import pymysql
import pymysql.cursors

import config


class Database:
    __instance = None
    __mutex = threading.Lock()
    __allow_create = False
    instance_count = 0

    def __init__(self):
        if not Database.__allow_create:
            raise RuntimeError("Database is a Singleton. Use Database.get_instance() instead.")

        Database.instance_count += 1
        print("New instance of Database created. Number of instances created:",
              Database.instance_count)

        self._connection = pymysql.connect(
            host=config.MYSQL_HOST,
            port=config.MYSQL_PORT,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )
        self._query_lock = threading.Lock()

    @staticmethod
    def get_instance():
        Database.__mutex.acquire()
        try:
            if Database.__instance is None:
                Database.__allow_create = True
                try:
                    Database.__instance = Database()
                finally:
                    Database.__allow_create = False
        finally:
            Database.__mutex.release()
        return Database.__instance

    def fetch_all(self, sql, params=()):
        with self._query_lock:
            self._connection.ping(reconnect=True)
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.fetchall()

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        with self._query_lock:
            self._connection.ping(reconnect=True)
            with self._connection.cursor() as cursor:
                cursor.execute(sql, params)
                return cursor.lastrowid
