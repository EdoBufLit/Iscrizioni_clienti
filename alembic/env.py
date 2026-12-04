import logging
import os
import sys
from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from alembic import context

# Add the project root to sys.path to ensure 'app' is importable
# This assumes alembic is run from the project root
sys.path.append(os.getcwd())

from app.db import Base, SQLALCHEMY_DATABASE_URL
from app import models  # Ensure models are registered
from app import models_affiliation_telegram
from app import models_file_deletion  # Ensure file-deletion outbox is registered
from app import models_super_admin_notifications  # Ensure affiliation notice receipts are registered

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None and not logging.getLogger().handlers:
    # Alembic can run in-process during application startup and test database
    # initialization.  Replacing an existing root configuration would remove
    # framework/pytest handlers and make later security/operational events
    # disappear depending on import order. Standalone Alembic still receives
    # the logging configuration from alembic.ini.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata
IS_SQLITE = SQLALCHEMY_DATABASE_URL.startswith("sqlite")

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    # Use the URL from app.db logic
    url = SQLALCHEMY_DATABASE_URL
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=IS_SQLITE,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    # Use the URL from app.db logic instead of config.ini
    engine_kwargs = {"poolclass": pool.NullPool}
    if IS_SQLITE:
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    connectable = create_engine(SQLALCHEMY_DATABASE_URL, **engine_kwargs)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=IS_SQLITE,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
