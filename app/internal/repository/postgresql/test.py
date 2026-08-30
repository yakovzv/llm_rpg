from typing import List

from app.internal.pkg.connectors import db_instance
from app.internal.repository.handlers.collect_response import collect_response
#from app.internal.repository.postgresql.connection import get_connect
from app.internal.repository.repository import Repository
from pydantic import BaseModel
from app.internal.pkg.models.defects import DefectType

__all__ = ["TestRepo"]




class TestRepo(Repository):
    async def create(self, cmd: BaseModel) -> BaseModel:
        raise NotImplementedError

    async def read(self, query: BaseModel) -> BaseModel:
        raise NotImplementedError

    @collect_response
    async def read_all(self) -> List[DefectType]:
        async with db_instance.get_connect() as conn:
            q = """
                select * from defect_types
                """
            rows = await conn.fetch(q)
            return rows

    async def update(self, cmd: BaseModel) -> BaseModel:
        raise NotImplementedError

    async def delete(self, cmd: BaseModel) -> BaseModel:
        raise NotImplementedError
