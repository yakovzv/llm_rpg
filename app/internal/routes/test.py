from typing import List
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, status

from app.internal.services import TestService, Services
from app.internal.workers import TestWorker, Workers
from app.internal.pkg.models.defects import DefectType

router = APIRouter(
    tags=["test"],
    prefix="/test",
)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    description="test",
)
@inject
async def get_test(
    test_service: TestService = Depends(Provide[Services.test_service]),
    test_worker: TestWorker = Depends(Provide[Workers.test_worker]),
) -> List[DefectType]:
    test_worker.logger.info("Лог из контейнера test_worker")
    return await test_service.get_test()
