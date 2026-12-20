
import mysql.connector
from mysql.connector import pooling

_pool = None


def init_db_pool(app):
    global _pool

    if _pool is not None:
        return

    db_config = {
        "pool_name": "smart_kisan_pool",
        "pool_size": 5,
        "host": app.config["MYSQL_HOST"],
        "port": app.config["MYSQL_PORT"],
        "user": app.config["MYSQL_USER"],
        "password": app.config["MYSQL_PASSWORD"],
        "database": app.config["MYSQL_DATABASE"],
        "charset": "utf8mb4",
        "use_unicode": True,
    }

    _pool = pooling.MySQLConnectionPool(**db_config)


def get_db_connection():
    if _pool is None:
        raise RuntimeError(
            "Database connection pool has not been initialized. "
            "Call create_app() before accessing the database."
        )

    return _pool.get_connection()
