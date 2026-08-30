
import asyncio

from dependency_injector.wiring import Provide, inject

from app.internal.pkg.connectors import db_instance
from app.internal.workers import Workers, TestWorker



@inject
async def start_base_worker(
    test_worker: TestWorker = Provide[Workers.test_worker],
):
    test_worker.logger.info("Запуск базового воркера")
    await asyncio.sleep(5)

async def close_pool():
    if db_instance.pool is not None:
        await db_instance.pool.close()



startup_events = [start_base_worker,]
shutdown_events = [close_pool,]