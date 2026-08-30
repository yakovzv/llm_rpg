import random

from langgraph.graph import END
from langgraph.types import interrupt

from app.internal.game.state import GameState, KeeperVerdict, ParsedIntent, RulesResult
from app.pkg.clients import LLMClient
from app.pkg.settings import settings

__all__ = ["GameNodes"]

KEEPER_CAP = 2
SUMMARY_THRESHOLD = 10
SUMMARY_KEEP = 6


def _stream_writer():
    try:
        from langgraph.config import get_stream_writer

        return get_stream_writer()
    except Exception:
        return lambda *_a, **_k: None

_INTENT_SYSTEM = (
    "Ты парсер намерений игрока в текстовой RPG. По реплике игрока определи "
    "тип действия и цель. Отвечай строго по JSON-схеме, без пояснений.\n"
    "Правила:\n"
    "- action_type: move только если игрок ЯВНО куда-то идёт; look — осмотр/оглядеться/"
    "что вокруг; take — взять/подобрать; attack — атака; talk — говорить с кем-то; "
    "use — применить предмет; other — всё остальное.\n"
    "- target: цель ДОСЛОВНО словами игрока и на его языке (не переводи, не придумывай "
    "англ. слаги). Если цели нет (например look или осмотр) — null.\n"
    "Примеры:\n"
    "  «осматриваюсь вокруг» -> action_type=look, target=null\n"
    "  «иду в тёмный лес» -> action_type=move, target=\"тёмный лес\"\n"
    "  «беру факел» -> action_type=take, target=\"факел\"\n"
    "  «бью гоблина» -> action_type=attack, target=\"гоблин\""
)

_NARRATOR_SYSTEM = (
    "Ты — мастер подземелий в текстовой RPG. Описывай сцену и последствия УЖЕ "
    "решённого действия во втором лице, атмосферно, 2–4 предложения, на русском. "
    "Не придумывай исход броска и не меняй механику — она уже посчитана. "
    "Разнообразь тон и формулировки от хода к ходу."
)

_NPC_SYSTEM = (
    "Ты играешь роль NPC по имени «{npc}» в фэнтезийном мире (сейчас — {location}). "
    "У тебя свой характер, мотивация и память о прошлых встречах с игроком. "
    "Отвечай коротко, от первого лица, в характере, на русском. Без размышлений."
)

_SUMMARIZER_SYSTEM = (
    "Ты сжимаешь хронику текстовой RPG. Обнови краткое резюме прошлых событий одним "
    "связным абзацем на русском, сохранив факты, важные для сюжета (квесты, потери, "
    "отношения с NPC). Без размышлений, только резюме."
)

_KEEPER_SYSTEM = (
    "Ты — хранитель мира текстовой RPG. Проверь, не противоречит ли новая сцена "
    "журналу квестов, недавним событиям и фактам мира (локация, инвентарь, HP). "
    "consistent=false СТАВЬ ТОЛЬКО при явном противоречии: упомянут предмет, которого "
    "нет; погибший ранее NPC снова жив; описана не та локация; итог не совпадает с "
    "механикой. Мелкие стилистические вольности — это consistent=true. "
    "Кратко заполни problem и fix_hint при противоречии. Отвечай строго по JSON-схеме."
)


class GameNodes:
    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.models = settings.LLM.models

    def _phase(self, name: str) -> None:
        _stream_writer()({"type": "phase", "name": name})

    async def parse_intent(self, state: GameState) -> dict:
        self._phase("Разбираю намерение…")
        prompt = (
            f"Локация: {state.get('location')}\n"
            f"Инвентарь: {', '.join(state.get('inventory', []))}\n"
            f"Реплика игрока: {state['player_input']}"
        )
        intent = await self.llm.complete(
            system=_INTENT_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
            model=self.models["intent"],
            response_model=ParsedIntent,
        )
        return {"intent": intent.model_dump()}

    def rules_engine(self, state: GameState) -> dict:
        intent = ParsedIntent(**state["intent"])

        if intent.risky:
            decision = interrupt(
                {
                    "type": "confirm",
                    "action": intent.action_type,
                    "target": intent.target,
                    "prompt": f"Рискованное действие: {intent.action_type} "
                    f"{intent.target or ''}. Подтвердить? (да/нет)",
                }
            )
            if str(decision).strip().lower() not in ("да", "д", "yes", "y"):
                return {"resolution": RulesResult(success=False, detail="Действие отменено игроком").model_dump()}

        world_update: dict = {}

        if intent.action_type == "move" and intent.target:
            world_update["location"] = intent.target
            res = RulesResult(success=True, detail=f"Перемещение в {intent.target}")
        elif intent.action_type == "take" and intent.target:
            inventory = list(state.get("inventory", []))
            inventory.append(intent.target)
            world_update["inventory"] = inventory
            res = RulesResult(success=True, detail=f"Взято: {intent.target}")
        elif intent.action_type == "attack":
            dice = random.randint(1, 20)
            hit = dice >= 10
            res = RulesResult(
                success=hit,
                detail="Попадание" if hit else "Промах",
                dice=dice,
            )
        else:
            res = RulesResult(success=True, detail="Без механических последствий")

        return {"resolution": res.model_dump(), **world_update}

    async def narrator(self, state: GameState) -> dict:
        resolution = state.get("resolution", {})
        recent = state.get("event_log", [])[-3:]
        prompt = (
            f"Локация: {state.get('location')}\n"
            f"HP: {state.get('hp')}/{state.get('max_hp')}\n"
            f"Действие игрока: {state.get('player_input')}\n"
            f"Итог по правилам: {resolution.get('detail')}"
            + (f" (бросок d20 = {resolution.get('dice')})" if resolution.get("dice") else "")
            + "\n"
            + (
                "Недавние события:\n" + "\n".join(f"- {e.get('text', '')}" for e in recent)
                if recent
                else ""
            )
        )
        if state.get("keeper_problem"):
            prompt += (
                f"\n\nПЕРЕПИШИ сцену: прошлая версия противоречила миру — "
                f"{state['keeper_problem']}. Исправь так: {state.get('keeper_fix', '')}"
            )
        self._phase("Рассказываю…")
        text = await self._stream_complete(
            _NARRATOR_SYSTEM, prompt, self.models["narrator"], "narration"
        )
        return {"pending_narration": text}

    async def _stream_complete(self, system: str, prompt: str, model: str, kind: str) -> str:
        writer = _stream_writer()
        chunks: list[str] = []
        async for token in self.llm.stream(
            system=system, messages=[{"role": "user", "content": prompt}], model=model
        ):
            chunks.append(token)
            writer({"type": kind, "delta": token})
        return "".join(chunks)

    async def world_keeper(self, state: GameState) -> dict:
        self._phase("Проверяю мир…")
        recent = state.get("event_log", [])[-5:]
        prompt = (
            f"Локация: {state.get('location')} | HP: {state.get('hp')}/{state.get('max_hp')}\n"
            f"Инвентарь: {', '.join(state.get('inventory', []))}\n"
            f"Журнал квестов: {state.get('journal') or 'пуст'}\n"
            + (
                "Недавние события:\n" + "\n".join(f"- {e.get('text', '')}" for e in recent)
                if recent
                else "Недавних событий нет.\n"
            )
            + f"\nНОВАЯ СЦЕНА для проверки:\n{state.get('pending_narration', '')}"
        )
        verdict: KeeperVerdict = await self.llm.complete(
            system=_KEEPER_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
            model=self.models["keeper"],
            response_model=KeeperVerdict,
        )
        return {
            "keeper_iterations": state.get("keeper_iterations", 0) + 1,
            "keeper_consistent": verdict.consistent,
            "keeper_problem": "" if verdict.consistent else verdict.problem,
            "keeper_fix": "" if verdict.consistent else verdict.fix_hint,
        }

    def commit(self, state: GameState) -> dict:
        event = {"player": state.get("player_input", ""), "text": state.get("pending_narration", "")}
        return {
            "event_log": [event],
            "keeper_iterations": 0,
            "keeper_consistent": True,
            "keeper_problem": "",
            "keeper_fix": "",
        }

    def route_after_narrator(self, state: GameState) -> str:
        if state.get("journal") or state.get("event_log"):
            return "world_keeper"
        return "commit"

    def route_after_keeper(self, state: GameState) -> str:
        if state.get("keeper_consistent", True) or state.get("keeper_iterations", 0) >= KEEPER_CAP:
            return "commit"
        return "narrator"

    def route_after_rules(self, state: GameState) -> str:
        if state.get("intent", {}).get("action_type") == "talk":
            return "npc"
        return "narrator"

    @staticmethod
    def _npc_name(state: GameState) -> str:
        return (state.get("intent", {}).get("target") or "незнакомец").strip()

    async def npc_reply(self, state: GameState) -> dict:
        npc = self._npc_name(state)
        history = state.get("npc_memory", {}).get(npc, [])[-4:]
        convo = "\n".join(f"Игрок: {m['player']}\n{npc}: {m['npc']}" for m in history)
        prompt = (
            (f"История ваших прошлых разговоров:\n{convo}\n\n" if convo else "")
            + f"Игрок говорит: {state.get('player_input')}\n"
            + "Ответь одной-двумя репликами от первого лица, в характере."
        )
        self._phase(f"{npc} отвечает…")
        reply = await self._stream_complete(
            _NPC_SYSTEM.format(npc=npc, location=state.get("location")),
            prompt,
            self.models["npc"],
            "npc",
        )
        return {"pending_narration": reply}

    def npc_update_memory(self, state: GameState) -> dict:
        npc = self._npc_name(state)
        memory = dict(state.get("npc_memory", {}))
        convo = list(memory.get(npc, []))
        convo.append({"player": state.get("player_input", ""), "npc": state.get("pending_narration", "")})
        memory[npc] = convo[-10:]
        return {"npc_memory": memory}

    def route_after_commit(self, state: GameState) -> str:
        if len(state.get("event_log", [])) > SUMMARY_THRESHOLD:
            return "summarizer"
        return END

    async def summarizer(self, state: GameState) -> dict:
        log = state.get("event_log", [])
        old, tail = log[:-SUMMARY_KEEP], log[-SUMMARY_KEEP:]
        if not old:
            return {}
        prompt = (
            f"Прошлое резюме:\n{state.get('summary') or 'нет'}\n\n"
            f"События для сжатия:\n" + "\n".join(f"- {e.get('text', '')}" for e in old)
            + "\n\nОбнови резюме одним абзацем."
        )
        new_summary = await self.llm.complete(
            system=_SUMMARIZER_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
            model=self.models["summarizer"],
        )
        return {"summary": new_summary, "event_log": {"__replace__": tail}}
