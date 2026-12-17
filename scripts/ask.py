"""Send one shopper request through Redis Iris, with no model in the loop.

    python scripts/ask.py "where is my order"
    python scripts/ask.py "how long do refunds take"
    python scripts/ask.py "show me running shoes under 80 dollars"

The script plays the part of your app for the sample shop's first customer:

    1. Intent Router   matches the request to an intent and returns its target.
    2. Your app        reads the target and decides where the request goes.
    3. Agent Playbooks answers a policy question with a published FAQ, or
       Context Gateway reads the shop's records with a generated tool.
    4. Agent Memory    recalls what the shop already knows about the customer.

A real agent hands these results to a model, which writes the reply and
chooses the tool arguments. Here the arguments are fixed so you can see
each service's answer as it is.
"""

import json
import sys
from pathlib import Path

# setup.py is in scripts/seed, next to this file's folder.
sys.path.insert(0, str(Path(__file__).resolve().parent / "seed"))
from setup import load_env  # noqa: E402

CUSTOMER_ID = "cust-001"


def order_status(gateway) -> str:
    orders = gateway.call(
        "shop__filter_order",
        {"tag_conditions": [{"field": "customerId", "value": CUSTOMER_ID}], "sort_by": "placedAt", "limit": 1},
    )
    order = json.loads(orders.text)["results"][0]
    shipments = gateway.call(
        "shop__filter_shipment",
        {"tag_conditions": [{"field": "orderId", "value": order["id"]}], "limit": 1},
    )
    found = json.loads(shipments.text)["results"]
    line = f"Order {order['orderNumber']} is {order['status']} ({order['itemCount']} item(s), {order['total']} {order['currency']})."
    if not found:
        return f"{line} No parcel has been created for it yet."
    shipment = found[0]
    last_scan = shipment["events"][-1]
    return f"{line} Parcel {shipment['trackingNumber']} with {shipment['carrier']} is {shipment['status']}: {last_scan['note']} ({last_scan['location']})."


def search_products(gateway) -> str:
    # A model would choose these arguments from the request. This script always asks for sports shoes up to 80 USD.
    result = gateway.call(
        "shop__filter_product",
        {
            "tag_conditions": [{"field": "subCategory", "value": "Shoes"}, {"field": "usage", "value": "Sports"}],
            "numeric_conditions": [{"field": "price", "max_value": 80}],
            "sort_by": "rating",
            "limit": 3,
        },
    )
    products = json.loads(result.text)["results"]
    if not products:
        return "  No product matched those conditions."
    return "\n".join(f"  {product['name']}, {product['price']} USD, rated {product['rating']}" for product in products)


def shop_policy(playbooks, request: str) -> str:
    faq = playbooks.discover(request, limit=1).best_faq
    if not faq:
        return "No published FAQ is close enough to that question."
    return f"{faq.faq.answer}\n  (FAQ {faq.entry_key}, version {faq.version}, score {faq.score:.2f})"


def recall_memories(memory, request: str):
    import httpx

    for attempt in range(3):  # the first connection to a service can time out
        try:
            return memory.recall(request, owner=CUSTOMER_ID)
        except httpx.TimeoutException:
            if attempt == 2:
                raise


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    request = " ".join(sys.argv[1:])
    load_env()
    from redis_iris.agent_memory import AgentMemory
    from redis_iris.agent_playbooks import AgentPlaybooks
    from redis_iris.context_gateway import ContextGateway
    from redis_iris.intent_router import IntentRouter

    print(f"request: {request}\n")

    best = IntentRouter.from_env().match(request, limit=1).best
    if not best:
        print("1. Intent Router: no match. Your app would hand the request to the model.")
        return
    print(f"1. Intent Router: {best.name}, score {best.score:.2f}, closest example \"{best.matched_example.text}\"")
    print(f"   target: {best.target.type} {best.target.ref}\n")

    if best.target.ref == "shop_policy":
        print("2. Agent Playbooks:")
        print(f"  {shop_policy(AgentPlaybooks.from_env(), request)}\n")
    elif best.target.ref == "order_status":
        print("2. Context Gateway:")
        print(f"  {order_status(ContextGateway.from_env())}\n")
    elif best.target.ref == "search_products":
        print("2. Context Gateway:")
        print(f"{search_products(ContextGateway.from_env())}\n")
    else:
        print("2. Your app: this request is not about shopping, so it answers with a polite redirect.\n")
        return

    known = recall_memories(AgentMemory.from_env(), request)
    print("3. Agent Memory:")
    text = known.as_prompt() if known else "No memories for this customer yet. After `python scripts/try_memory.py save`, extraction takes about a minute, so run this again."
    print("\n".join(f"  {line}" for line in text.splitlines()))


if __name__ == "__main__":
    main()
