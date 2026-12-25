"""Online migrations use the application's environment and dialect."""

from alembic import context
from backend.app.storage import engine, metadata

with engine().connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
