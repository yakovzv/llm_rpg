from langgraph.graph import END, START, StateGraph

from app.internal.game.state import NpcState

__all__ = ["build_npc_subgraph"]


def build_npc_subgraph(nodes) -> object:
    builder = StateGraph(NpcState)
    builder.add_node("npc_reply", nodes.npc_reply)
    builder.add_node("npc_update_memory", nodes.npc_update_memory)
    builder.add_edge(START, "npc_reply")
    builder.add_edge("npc_reply", "npc_update_memory")
    builder.add_edge("npc_update_memory", END)
    return builder.compile()
