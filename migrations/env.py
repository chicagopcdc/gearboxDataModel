"""Alembic environment for the gearbox data model.

This file is copied into a consuming service (see that service's ``build.py``)
and must NOT import anything from the consumer, so that any service that
depends on ``gearboxdatamodel`` (gearbox-middleware, gearbox-matching, ...)
can run ``alembic upgrade head`` with nothing but its own ``alembic.ini``.

Configuration is read the same way the services read it: environment
variables first, then a ``.env`` file in the working directory.

    DB_HOST, DB_PORT (5432), DB_USER, DB_PASSWORD, DB_DATABASE
    DB_DRIVER            sync driver used by alembic (default: postgresql+psycopg2)
    DB_CONNECT_RETRIES   attempts to reach the database (default: 32)
    TESTING              if true, use database ``test_<DB_DATABASE>`` on
                         ``DB_PORT_TESTING`` (same behaviour as the services)
"""

import logging
import time
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool, text
from sqlalchemy.engine import URL
from starlette.config import Config

# Importing the package registers every model on Base.metadata (used by
# ``alembic revision --autogenerate`` and ``alembic check``).
import gearboxdatamodel.models  # noqa: F401
from gearboxdatamodel.models.base_class import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

logger = logging.getLogger("alembic.env")

_env = Config(".env")

# ALEMBIC DOES NOT SUPPORT ASYNC DRIVERS, SO A SYNC DRIVER IS USED HERE.
DB_DRIVER = _env("DB_DRIVER", default="postgresql+psycopg2")
DB_HOST = _env("DB_HOST", default=None)
DB_PORT = _env("DB_PORT", cast=int, default=5432)
DB_USER = _env("DB_USER", default=None)
DB_PASSWORD = _env("DB_PASSWORD", default=None)
DB_DATABASE = _env("DB_DATABASE", default=None)
DB_CONNECT_RETRIES = _env("DB_CONNECT_RETRIES", cast=int, default=32)

if _env("TESTING", cast=bool, default=False):
    DB_DATABASE = "test_" + (DB_DATABASE or "gearbox")
    DB_PORT = _env("DB_PORT_TESTING", cast=int)

# Arbitrary constant. Serialises concurrent ``upgrade``/``downgrade`` runs
# (e.g. several pods starting at once) so that only one applies the migrations
# and the others wait, then find nothing left to do.
MIGRATION_LOCK_ID = 7_413_051_907


def get_url() -> URL:
    missing = [
        name
        for name, value in (
            ("DB_HOST", DB_HOST),
            ("DB_USER", DB_USER),
            ("DB_DATABASE", DB_DATABASE),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            "Cannot build the database URL, missing: " + ", ".join(missing)
        )
    return URL.create(
        drivername=DB_DRIVER,
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_DATABASE,
    )


def run_migrations_offline():
    """Run migrations in 'offline' mode (emit SQL, no database needed)."""
    context.configure(
        url=get_url().render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    # The engine is built from the URL object directly (not through the ini
    # file) so passwords containing '%' are not mangled by ConfigParser.
    connectable = create_engine(get_url(), poolclass=pool.NullPool)

    retries = 0
    while True:
        # noinspection PyBroadException
        try:
            retries += 1
            connection = connectable.connect()
        except Exception:
            if retries < DB_CONNECT_RETRIES:
                logger.info("Waiting for the database to start...")
                time.sleep(1)
            else:
                logger.error("Max retries reached.")
                raise
        else:
            break

    with connection:
        # Session-level advisory lock, taken outside the migration
        # transaction and released explicitly below. Only on PostgreSQL.
        locked = connection.dialect.name == "postgresql"
        if locked:
            connection.execute(
                text("SELECT pg_advisory_lock(:id)"), {"id": MIGRATION_LOCK_ID}
            )
            connection.commit()
        try:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
        finally:
            if locked:
                connection.rollback()
                connection.execute(
                    text("SELECT pg_advisory_unlock(:id)"), {"id": MIGRATION_LOCK_ID}
                )
                connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
