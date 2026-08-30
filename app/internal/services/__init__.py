from dependency_injector import containers, providers

from app.internal.repository.postgresql import Repositories
from app.internal.services.test import TestService


class Services(containers.DeclarativeContainer):
    repositories = providers.Container(Repositories)
    test_service = providers.Factory(
        TestService,
        test_repo=repositories.test_repository,
    )
