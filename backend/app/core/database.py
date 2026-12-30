from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings

# pool_pre_ping replaces connections that died with a database restart
engine = create_async_engine(
    settings.async_database_url,
    pool_size=10,
    max_overflow=5,
    pool_pre_ping=True,
    # Compiling a query (JIT) costs more than these short queries take
    connect_args={"server_settings": {"jit": "off"}},
)
SessionFactory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
