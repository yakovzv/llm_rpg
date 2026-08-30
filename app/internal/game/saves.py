__all__ = ["list_saves", "load_save"]


async def list_saves(graph, party_id: str) -> list[dict]:
    cfg = {"configurable": {"thread_id": party_id}}
    saves: list[dict] = []
    async for snap in graph.aget_state_history(cfg):
        if snap.next:
            continue
        values = snap.values
        if not values:
            continue
        log = values.get("event_log") or []
        saves.append(
            {
                "checkpoint_id": snap.config["configurable"]["checkpoint_id"],
                "step": snap.metadata.get("step") if snap.metadata else None,
                "location": values.get("location"),
                "hp": values.get("hp"),
                "turns": len(log),
                "last": (log[-1].get("text", "")[:100] if log else ""),
                "created_at": snap.created_at,
            }
        )
    return saves


async def load_save(graph, party_id: str, checkpoint_id: str) -> dict | None:
    cfg = {"configurable": {"thread_id": party_id}}
    target_cfg = None
    values = None
    async for snap in graph.aget_state_history(cfg):
        if snap.config["configurable"].get("checkpoint_id") == checkpoint_id:
            target_cfg = snap.config
            values = snap.values
            break
    if target_cfg is None or not values:
        return None

    await graph.aupdate_state(target_cfg, {})
    return {
        "location": values.get("location"),
        "hp": values.get("hp"),
        "inventory": values.get("inventory"),
        "turns": len(values.get("event_log", [])),
    }
