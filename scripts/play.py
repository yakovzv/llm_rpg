import asyncio

from langgraph.types import Command

from app.internal.game.graph import build_graph
from app.internal.game.saves import list_saves, load_save
from app.internal.game.state import INITIAL_WORLD
from app.internal.pkg.connectors.checkpointer import checkpointer
from app.pkg.clients import build_llm_client

PARTY_ID = "cli-party"


async def main() -> None:
    await checkpointer.setup()
    graph = build_graph(build_llm_client(), checkpointer.saver)
    config = {"configurable": {"thread_id": PARTY_ID}}

    snapshot = await graph.aget_state(config)
    seeded = bool(snapshot.values)

    print("Мастер подземелий. Команды: /saves, /load <id>. Пустая строка — выход.")
    if seeded:
        print(f"[Загружен сейв: {snapshot.values.get('location')}]")

    try:
        while True:
            text = (await asyncio.to_thread(input, "\n> ")).strip()
            if not text:
                break

            if text == "/saves":
                for s in await list_saves(graph, PARTY_ID):
                    print(
                        f"  {s['checkpoint_id']}  ход {s['turns']} | "
                        f"{s['location']} HP{s['hp']} | {s['last']}"
                    )
                continue

            if text.startswith("/load "):
                cid = text.split(maxsplit=1)[1].strip()
                loaded = await load_save(graph, PARTY_ID, cid)
                if loaded is None:
                    print("  [сейв не найден]")
                else:
                    print(f"  [загружено: {loaded['location']} HP{loaded['hp']}, ходов {loaded['turns']}]")
                continue

            payload = {"player_input": text}
            if not seeded:
                payload = {**INITIAL_WORLD, **payload}
                seeded = True
            result = await graph.ainvoke(payload, config)

            while result.get("__interrupt__"):
                ask = result["__interrupt__"][0].value
                answer = (await asyncio.to_thread(input, f"  {ask['prompt']} ")).strip()
                result = await graph.ainvoke(Command(resume=answer), config)

            print("\n" + (result.get("pending_narration") or ""))
            print(
                f"[HP {result.get('hp')}/{result.get('max_hp')} | "
                f"{result.get('location')} | инв: {', '.join(result.get('inventory', []))}]"
            )
    finally:
        await checkpointer.close()


if __name__ == "__main__":
    asyncio.run(main())
