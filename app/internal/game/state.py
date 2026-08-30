from typing import Annotated, Literal, Optional, TypedDict

from pydantic import BaseModel


def append_or_replace(current: list | None, update) -> list:
    if isinstance(update, dict) and "__replace__" in update:
        return list(update["__replace__"])
    return (current or []) + list(update or [])

__all__ = [
    "GameState",
    "NpcState",
    "ParsedIntent",
    "RulesResult",
    "KeeperVerdict",
    "INITIAL_WORLD",
]


class ParsedIntent(BaseModel):
    action_type: Literal["move", "attack", "take", "talk", "use", "look", "other"]
    target: Optional[str] = None
    risky: bool = False
    rationale: str = ""


class RulesResult(BaseModel):
    success: bool
    detail: str
    dice: Optional[int] = None


class KeeperVerdict(BaseModel):
    consistent: bool
    problem: str = ""
    fix_hint: str = ""


class GameState(TypedDict, total=False):
    player_input: str
    intent: dict
    resolution: dict
    pending_narration: str

    keeper_iterations: int
    keeper_consistent: bool
    keeper_problem: str
    keeper_fix: str

    hp: int
    max_hp: int
    location: str
    inventory: list[str]
    reputation: dict
    journal: list
    npc_memory: dict

    event_log: Annotated[list, append_or_replace]
    summary: str


class NpcState(TypedDict, total=False):
    player_input: str
    intent: dict
    location: str
    pending_narration: str
    npc_memory: dict


INITIAL_WORLD: GameState = {
    "hp": 20,
    "max_hp": 20,
    "location": "деревня Дубровка",
    "inventory": ["ржавый меч", "3 золотых"],
    "reputation": {},
    "journal": [],
    "npc_memory": {},
    "event_log": [],
    "summary": "",
}
