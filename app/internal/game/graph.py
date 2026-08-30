from langgraph.graph import END, START, StateGraph

from app.internal.game.nodes import GameNodes
from app.internal.game.npc import build_npc_subgraph
from app.internal.game.state import GameState
from app.pkg.clients import LLMClient

__all__ = ["build_graph"]


def build_graph(llm: LLMClient, checkpointer) -> object:
    nodes = GameNodes(llm)
    builder = StateGraph(GameState)
    builder.add_node("parse_intent", nodes.parse_intent)
    builder.add_node("rules_engine", nodes.rules_engine)
    builder.add_node("narrator", nodes.narrator)
    builder.add_node("npc", build_npc_subgraph(nodes))
    builder.add_node("world_keeper", nodes.world_keeper)
    builder.add_node("commit", nodes.commit)
    builder.add_node("summarizer", nodes.summarizer)

    builder.add_edge(START, "parse_intent")
    builder.add_edge("parse_intent", "rules_engine")
    builder.add_conditional_edges(
        "rules_engine",
        nodes.route_after_rules,
        {"npc": "npc", "narrator": "narrator"},
    )
    builder.add_conditional_edges(
        "narrator",
        nodes.route_after_narrator,
        {"world_keeper": "world_keeper", "commit": "commit"},
    )
    builder.add_conditional_edges(
        "npc",
        nodes.route_after_narrator,
        {"world_keeper": "world_keeper", "commit": "commit"},
    )
    builder.add_conditional_edges(
        "world_keeper",
        nodes.route_after_keeper,
        {"narrator": "narrator", "commit": "commit"},
    )
    builder.add_conditional_edges(
        "commit",
        nodes.route_after_commit,
        {"summarizer": "summarizer", END: END},
    )
    builder.add_edge("summarizer", END)

    return builder.compile(checkpointer=checkpointer)
