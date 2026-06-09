import os
import logging
import threading
import psycopg2
import psycopg2.extensions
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
        keepalives=1,
        keepalives_idle=60,
        keepalives_interval=10,
        keepalives_count=5,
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
    p = get_pool()
    conn = p.getconn()
    if conn.status != psycopg2.extensions.STATUS_READY:
        try:
            conn.rollback()
        except psycopg2.OperationalError:
            logger.warning("conexion rota en pool, reemplazando")
            try:
                p.putconn(conn, close=True)
            except Exception:
                pass
            conn = p.getconn()
    return conn


def release_connection(conn):
    if conn is None:
        return
    try:
        if conn.status != psycopg2.extensions.STATUS_READY:
            conn.rollback()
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
