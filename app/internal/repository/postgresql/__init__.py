from dependency_injector import containers, providers

from app.internal.repository.postgresql.test import TestRepo


class Repositories(containers.DeclarativeContainer):
    test_repository = providers.Factory(TestRepo)
