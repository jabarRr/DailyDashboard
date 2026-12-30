from alembic import context
from sqlalchemy import create_engine, pool

from app.config import get_config
from app.tables import Base

config = get_config()
# Migrations need a direct connection, not Neon's pooled one.
engine = create_engine(config.database_url_unpooled or config.database_url, poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
