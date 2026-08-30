from typing import List

from app.internal.repository.postgresql.test import TestRepo
from app.pkg.logger import get_logger


__all__ = ["TestService"]

from app.internal.pkg.models.defects import DefectType


class TestService:
    test_repo: TestRepo

    def __init__(self, test_repo: TestRepo):
        self.test_repo = test_repo
        self.__logger = get_logger(__name__)

    async def get_test(self) -> List[DefectType] | DefectType:
        try:
            data = await self.test_repo.read_all()
        except Exception:
            self.__logger.exception("Ошибка")
            raise
        return data