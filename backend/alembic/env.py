from logging.config import fileConfig
import os
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

# importuj swoje modele, żeby metadata była załadowana
from sqlmodel import SQLModel
import sys
sys.path.append(os.path.abspath(os.path.join(os.getcwd(), "backend")))
from app.models import *  # importuje Event, User itp.

config = context.config
fileConfig(config.config_file_name)

def get_url():
    return os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@db:5432/zadane")

config.set_main_option("sqlalchemy.url", get_url())

target_metadata = SQLModel.metadata

def run_migrations_offline():
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
