import asyncio
import datetime
import logging
from asyncio import gather


from app.internal.repository.postgresql import (
    TestRepo,
)
from app.pkg.logger import get_logger


class TestWorker:
    test_repo: TestRepo
    logger: logging.Logger

    def __init__(
        self,
        test_repo: TestRepo,
    ):
        self.logger = get_logger(__name__)
        self.test_repo = test_repo

    def main(self):
        pass
