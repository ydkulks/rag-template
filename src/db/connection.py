import psycopg2
from contextlib import contextmanager
from typing import Generator, Any
import logging

from config import db_config

logger = logging.getLogger(__name__)


def get_db_config():
    return {
        "host": db_config.DB_HOST,
        "port": db_config.DB_PORT,
        "user": db_config.DB_USER,
        "password": db_config.DB_PASSWORD,
        "database": db_config.DB_DATABASE,
    }


def create_connection():
    return psycopg2.connect(**get_db_config())


@contextmanager
def get_connection() -> Generator[Any, None, None]:
    conn = create_connection()
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()


@contextmanager
def get_cursor() -> Generator[Any, None, None]:
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            yield cursor
        finally:
            cursor.close()


def test_connection() -> bool:
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
        return True
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False
