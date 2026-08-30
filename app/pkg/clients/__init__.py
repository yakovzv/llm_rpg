from dependency_injector import containers, providers

from app.pkg.clients.client import ChatMessage, LLMClient, build_llm_client

__all__ = ["Clients", "ChatMessage", "LLMClient", "build_llm_client"]


class Clients(containers.DeclarativeContainer):
    llm = providers.Singleton(build_llm_client)
