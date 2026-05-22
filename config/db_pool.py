import os
import logging
import threading
import psycopg2
from psycopg2 import pool
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

_pool = None
_lock = threading.Lock()


def _build_pool():
    minconn = int(os.getenv("DB_POOL_MIN", "1"))
    maxconn = int(os.getenv("DB_POOL_MAX", "10"))
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL no configurado")
    return pool.ThreadedConnectionPool(
        minconn,
        maxconn,
        dsn=dsn,
        options="-c client_encoding=UTF8",
    )


def get_pool():
    global _pool
    if _pool is None:
        with _lock:
            if _pool is None:
                _pool = _build_pool()
                logger.info("pool de conexiones inicializado")
    return _pool


def get_connection():
    return get_pool().getconn()


def release_connection(conn):
    if conn is None:
        return
    try:
        get_pool().putconn(conn)
    except Exception as err:
        logger.error(f"error devolviendo conexion al pool: {err}")
        try:
            conn.close()
        except Exception:
            pass


def close_pool():
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None
