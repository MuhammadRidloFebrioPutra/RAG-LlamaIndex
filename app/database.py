from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app.config import ConfigurationError, get_settings


def postgres_url(value: str):
    if not value:
        raise ConfigurationError("URL database belum diisi.")
    url = make_url(value)
    if url.get_backend_name() != "postgresql":
        raise ConfigurationError("Database harus PostgreSQL.")
    return url.set(drivername="postgresql+psycopg2")


@lru_cache
def get_sql_engine():
    # Tidak fallback ke akun penulis milik vector store.
    url = postgres_url(get_settings().sql_database_url.get_secret_value())
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})
