"""Try Redis Agent Memory with the sample shop's first customer.

    python scripts/try_memory.py save     # save a short conversation for customer cust-001
    python scripts/try_memory.py recall   # search the long-term memories extracted from it
    python scripts/try_memory.py forget   # delete every session and memory of cust-001

Reads IRIS_AGENT_MEMORY_URL, IRIS_AGENT_MEMORY_STORE_ID and IRIS_AGENT_MEMORY_API_KEY from .env.
"""

import sys
from pathlib import Path
import time

# setup.py is in scripts/seed, next to this file's folder.
sys.path.insert(0, str(Path(__file__).resolve().parent / "seed"))
from setup import load_env  # noqa: E402

OWNER_ID = "cust-001"
SESSION_ID = "shop-chat-001"
QUESTION = "What shoe size and colors does the shopper prefer?"


def save(memory) -> None:
    conversation = memory.conversation(owner=OWNER_ID, session_id=SESSION_ID)
    conversation.user("I am looking for running shoes. I wear a size 8 and I prefer neutral colors such as gray and navy.")
    conversation.assistant("Noted. I will show running shoes in size 8, in gray and navy first.")
    conversation.user("Please always ship to my Austin address, and never suggest leather products.")
    transcript = conversation.transcript()
    print(f"saved session {SESSION_ID} for {transcript.owner}:")
    for event in transcript.events:
        print(f"  {event.role}: {event.text}")


def recall(memory) -> None:
    print(f"question: {QUESTION}")
    for attempt in range(36):  # extraction runs in the background
        known = memory.recall(QUESTION, owner=OWNER_ID)
        if known:
            print(known.as_prompt())
            return
        print(f"  no memories yet, checking again in 10 seconds ({attempt + 1}/36)")
        time.sleep(10)
    print("No memories yet. Extraction runs on the service's cadence, so try again in a few minutes.")


def forget(memory) -> None:
    forgotten = memory.forget(OWNER_ID)
    print(f"forgot {OWNER_ID}: {forgotten}")


def main() -> None:
    load_env()
    from redis_iris.agent_memory import AgentMemory

    steps = {"save": save, "recall": recall, "forget": forget}
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step not in steps:
        sys.exit(__doc__)
    steps[step](AgentMemory.from_env())


if __name__ == "__main__":
    main()
