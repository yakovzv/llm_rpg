from app.internal.pkg.connectors.postgresql import Postgresql
from app.pkg.settings import settings


__all__ = ["Postgresql"]


db_instance = Postgresql(
        username=settings.POSTGRES.login,
        password=settings.POSTGRES.password,
        host=settings.POSTGRES.host,
        port=settings.POSTGRES.port,
        database_name=settings.POSTGRES.database,
        min_size=settings.POSTGRES.pool_min_size,
        max_size=settings.POSTGRES.pool_max_size,
        timeout=settings.POSTGRES.pool_timeout,
)
