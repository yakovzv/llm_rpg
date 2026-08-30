import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.pkg.settings import settings

__all__ = ["Checkpointer", "checkpointer"]


class Checkpointer:
    def __init__(self, path: str):
        self.path = path
        self._conn: aiosqlite.Connection | None = None
        self.saver: AsyncSqliteSaver | None = None

    async def setup(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        self.saver = AsyncSqliteSaver(self._conn)
        await self.saver.setup()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None
            self.saver = None


checkpointer = Checkpointer(settings.SQLITE.path)
