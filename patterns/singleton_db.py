
import threading

import pymysql
import pymysql.cursors

import config


class Database:
    __instance = None                 # the one private static instance (like loggerInstance = nullptr)
    __mutex = threading.Lock()        # like "static mutex mtx" in the thread-safe Logger
    __allow_create = False            # only get_instance() may call the constructor
    instance_count = 0                # like "static int counter" in the Logger

    def __init__(self):
        # "Private" constructor: Python has no private keyword,
        # so we block any direct call like Database()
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
        self._query_lock = threading.Lock()   # threads share one connection, so one query at a time

    @staticmethod
    def get_instance():
        # Public static getter (like Logger::getLogger())
        Database.__mutex.acquire()            # like mtx.lock()
        try:
            if Database.__instance is None:   # like if (loggerInstance == nullptr)
                Database.__allow_create = True
                try:
                    Database.__instance = Database()   # like loggerInstance = new Logger()
                finally:
                    Database.__allow_create = False
        finally:
            Database.__mutex.release()        # like mtx.unlock()
        return Database.__instance            # always the same instance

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
