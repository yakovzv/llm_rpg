import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse, StreamingResponse
from langgraph.types import Command
from pydantic import BaseModel

from app.internal.game.saves import list_saves, load_save
from app.internal.game.state import INITIAL_WORLD

router = APIRouter(
    tags=["game"],
    prefix="/game",
)

_UI_PATH = Path(__file__).resolve().parents[2] / "web" / "play.html"


@router.get("/play", include_in_schema=False)
async def play_ui():
    return FileResponse(_UI_PATH)


class ActionIn(BaseModel):
    text: str


class ResumeIn(BaseModel):
    decision: str


class LoadIn(BaseModel):
    checkpoint_id: str


def _turn_input(snapshot, text: str) -> dict:
    payload = {"player_input": text}
    if not snapshot.values:
        payload = {**INITIAL_WORLD, **payload}
    return payload


def _result(state: dict) -> dict:
    return {
        "narration": state.get("pending_narration"),
        "location": state.get("location"),
        "hp": state.get("hp"),
        "inventory": state.get("inventory"),
        "resolution": state.get("resolution"),
    }


def _interrupt_payload(result: dict):
    intr = result.get("__interrupt__")
    if not intr:
        return None
    return intr[0].value


@router.post("/{party_id}/action", status_code=status.HTTP_200_OK)
async def action(party_id: str, body: ActionIn, request: Request):
    graph = request.app.state.game_graph
    config = {"configurable": {"thread_id": party_id}}

    snapshot = await graph.aget_state(config)
    result = await graph.ainvoke(_turn_input(snapshot, body.text), config)

    pending = _interrupt_payload(result)
    if pending is not None:
        return {"interrupt": pending}
    return _result(result)


@router.post("/{party_id}/resume", status_code=status.HTTP_200_OK)
async def resume(party_id: str, body: ResumeIn, request: Request):
    graph = request.app.state.game_graph
    config = {"configurable": {"thread_id": party_id}}
    result = await graph.ainvoke(Command(resume=body.decision), config)
    pending = _interrupt_payload(result)
    if pending is not None:
        return {"interrupt": pending}
    return _result(result)


@router.post("/{party_id}/action/stream")
async def action_stream(party_id: str, body: ActionIn, request: Request):
    graph = request.app.state.game_graph
    config = {"configurable": {"thread_id": party_id}}
    snapshot = await graph.aget_state(config)
    payload = _turn_input(snapshot, body.text)

    def sse(obj: dict) -> str:
        return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"

    async def events():
        yield sse({"type": "start"})
        try:
            async for mode, chunk in graph.astream(payload, config, stream_mode=["custom", "updates"]):
                if mode == "custom":
                    yield sse(chunk)
                elif mode == "updates" and isinstance(chunk, dict) and "__interrupt__" in chunk:
                    yield sse({"type": "interrupt", "payload": chunk["__interrupt__"][0].value})
                    return
            final = (await graph.aget_state(config)).values
            yield sse(
                {
                    "type": "done",
                    "location": final.get("location"),
                    "hp": final.get("hp"),
                    "max_hp": final.get("max_hp"),
                    "inventory": final.get("inventory"),
                }
            )
        except Exception as exc:
            import traceback

            traceback.print_exc()
            yield sse({"type": "error", "message": f"{type(exc).__name__}: {exc}"})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{party_id}/saves", status_code=status.HTTP_200_OK)
async def saves(party_id: str, request: Request):
    return {"saves": await list_saves(request.app.state.game_graph, party_id)}


@router.post("/{party_id}/load", status_code=status.HTTP_200_OK)
async def load(party_id: str, body: LoadIn, request: Request):
    loaded = await load_save(request.app.state.game_graph, party_id, body.checkpoint_id)
    if loaded is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="checkpoint not found")
    return {"loaded": loaded}
