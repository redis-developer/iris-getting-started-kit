# Getting Started with Redis Iris Intent Router

> **TL;DR:** Intent Router is the Redis Iris capability that tells your app what a request is asking for. You define intents with a few example phrasings each, and the Router matches a request to an intent by meaning and returns the intent's target. This tutorial explains how a match works, then creates a Router for a sample shop, loads its intents, and matches real requests. Every step is shown with the `iris` command-line interface (CLI) and with Python.

An agent has to decide where each request goes before it can answer. [Intent Router](https://redis.io/intent-router/) makes that decision from the meaning of the request, with one embedding call and one vector search. No large language model (LLM) reads the request.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the Router that the assistant asks first on every turn. Intent Router is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and it works on its own.

## What Intent Router is

Intent Router is a service that holds your intents. An intent is a named thing a user may want, such as `order_status`. Each intent has example phrasings and a target, which says where a matched request should go. Your app sends a request to the Router and gets back the intents that match, best first, each with its score and its target.

```mermaid
graph LR
    A["where is my parcel"] --> B["Intent Router"]
    B --> C["order_status, score 0.73, target tool:order_status"]
    C --> D["Your app calls the order tool"]
```

## The problem Intent Router solves

Shoppers ask one thing in many ways. "Where is my parcel", "has my order shipped yet", and "track my package" all ask for the status of an order, and your agent has to send all three to the same place. Agents usually make that decision in one of two ways:

| How your agent routes today                 | What goes wrong                                                            |
| ------------------------------------------- | -------------------------------------------------------------------------- |
| Keyword rules or regular expressions        | A new phrasing matches no rule, so the rules grow with every missed case   |
| An extra model call that only picks a route | Every turn pays for a model call, in latency and tokens, before any answer |

Intent Router replaces both. You give each intent a few example phrasings, and the Router matches a request to the intent whose examples mean the same thing. A phrasing the Router hasn't seen still matches when its meaning is close to an example.

## What the Router does and what your app does

The Router finds the intent. Your app acts on it. The Router never calls a tool, a model, or another service:

| Step          | Intent Router                                                               | Your app                                                             |
| ------------- | --------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Define        | Stores your intents, their examples, and their targets                      | Decides which intents exist and what each target means               |
| Match         | Embeds the request, searches the examples, and returns the matching intents | Sends the request and reads the result                               |
| Dispatch      | Returns the target as data                                                  | Calls the tool, the agent, the model, or the person the target names |
| No match      | Returns an empty list                                                       | Hands the request to the model, or asks the user what they need      |
| Close matches | Returns each matching intent with its score, best first                     | Takes the best one, or asks the user which one they mean             |

A match names where a request should go. Your app still checks that the user is allowed to go there.

## When to use Intent Router

A target is data that your app reads, so one Router can serve several kinds of routing decision. The CLI has a starter template for three of them (`agent`, `guardrails`, and `model`):

| Use                      | What the intent's target names                 | Example                                                                              |
| ------------------------ | ---------------------------------------------- | ------------------------------------------------------------------------------------ |
| Route to a tool or agent | The tool or the agent that owns the request    | "Where is my order" goes to the shop's order tool                                    |
| Reuse an approved answer | A published answer or procedure                | "How long do refunds take" goes to the shop's published refund policy                |
| Guardrails               | A handler for requests your agent won't answer | "Tell me a joke" gets a polite redirect, and no other service is called              |
| Choose a model           | The model that suits the request               | A routine question goes to a fast model, and a planning request to a reasoning model |
| Hand off to a person     | A queue or a team                              | A refund request outside the return policy goes to a person who can approve it       |

The sample shop uses the first three.

## Core concepts

| Term          | What it is                                                                                                               | In the sample shop                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| Router        | One set of intents, with one embedding model and one minimum score                                                       | `shop-router`                                                    |
| Intent        | A named thing a user may want                                                                                            | `search_products`, `order_status`, `returns_policy`, `off_topic` |
| Example       | One phrasing of an intent                                                                                                | `where is my order`                                              |
| Target        | Where a matched request should go: a type, a reference, and optional arguments. The Router returns it and never runs it. | `tool: order_status`                                             |
| Minimum score | The lowest score that counts as a match. You set it on the Router, on one intent, or on one request.                     | The Router's is 0.70. `off_topic` sets a stricter 0.72.          |

## How a match works

```mermaid
graph LR
    A["Request"] --> B["Embed the request"]
    B --> C["Vector search over every example"]
    C --> D["Each intent scores as its closest example"]
    D --> E["Drop intents under the minimum score"]
    E --> F["Matches: intent, score, target, closest example"]
    F --> G["Your app sends the request to the target"]
```

1. The Router turns the request into a vector with its embedding model.
2. A vector search finds the example phrasings closest in meaning, across all intents.
3. Each intent takes the score of its closest example, from 0 to 1.
4. The Router drops every intent under the minimum score in force: the request's, or else the intent's, or else the Router's.
5. The Router returns the remaining intents, best first, each with its score, its target, and the example that was closest.

No large language model (LLM) reads the request. The only model involved is the embedding model, so a match costs one embedding call and one vector search.

This design has four consequences for how you build with it:

- **Examples decide every match.** An intent's name and description don't count, and an intent with no examples never matches.
- **Examples are how you tune.** When a request you expect to match returns nothing, add it as an example. One close example is enough for a high score.
- **Your app acts on the match.** The Router returns the target and stops there. It doesn't call a tool, a model, or another Iris service.
- **A guardrail is an intent.** `off_topic` is an ordinary intent whose target your app treats as "answer with a polite redirect".

## Install and set up

You need a Redis Cloud database for the Router's intents, the sample kit, and the `iris` CLI connected to your Redis Cloud account. If you followed [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), you have all three, so continue at [Create an Intent Router](#create-an-intent-router).

Otherwise, download the kit and install the CLI:

```bash
git clone https://github.com/redis-developer/iris-getting-started-kit.git
cd iris-getting-started-kit
cp .env.example .env
cp .env.cloud.example .env.cloud
chmod 600 .env .env.cloud
python3 -m venv .venv
source .venv/bin/activate
python -m pip install redis-iris redis
```

Then connect the CLI to your account:

1. Create a database in the [Redis Cloud console](https://cloud.redis.io/), as [Create a database](https://redis.io/tutorials/getting-started-with-redis-iris/#create-a-database) describes.
2. Add your two Redis Cloud API keys to `.env.cloud`, as [Connect the CLI to Redis Cloud](https://redis.io/tutorials/getting-started-with-redis-iris/#connect-the-cli-to-redis-cloud) describes.
3. List your databases, and save the ID of the one you created:

    ```bash
    python scripts/seed/setup.py databases
    python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>
    ```

## Create an Intent Router

Create the shop's Router with the kit's setup script, `scripts/seed/setup.py`. Run it from the kit's top folder:

```bash
python scripts/seed/setup.py router
```

Redis Cloud assigns a Router's endpoint when it creates the Router. The script creates the Router, reads the endpoint with `iris --json intent-router service list`, and then runs this command. The command waits until the Router is ready, creates the Router's key, and writes the Router's values to `.env`:

```bash
iris intent-router service create \
    --name shop-router \
    --database-id <database-id> \
    --provider openai --model text-embedding-3-small --dimensions 1536 \
    --template custom \
    --min-score 0.7 \
    --url <router-endpoint> \
    --wait --wait-timeout 600 \
    --reuse \
    --write-env .env
```

| Option                                  | What it sets                                                                                                                         |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `--name`                                | The Router's name                                                                                                                    |
| `--database-id`                         | The database that holds the intents and their search index                                                                           |
| `--provider`, `--model`, `--dimensions` | The embedding model that turns examples and requests into vectors                                                                    |
| `--template`                            | The starter intents. `custom` starts with none. `model`, `guardrails`, and `agent` add starter intents.                              |
| `--min-score`                           | The Router's minimum score                                                                                                           |
| `--url`                                 | The Router's endpoint, which the CLI writes to `.env`                                                                                |
| `--wait`, `--wait-timeout`              | Returns only when the Router is ready to take intents, and gives up after this many seconds. The default is 120.                     |
| `--reuse`                               | Uses the Router that already has this name instead of failing. The command can also run again after a wait that timed out.           |
| `--write-env`                           | Creates the Router's key, and writes `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID`, and `IRIS_INTENT_ROUTER_API_KEY` to the file |

You can't change the database or the embedding model after you create the Router. A new Router can take a few minutes to become ready, so the script waits for it.

The Router's key can do everything on this one Router, because `--role` defaults to `full`. The kit's script needs to define intents, which takes `write`. For an app that only matches requests, create the key with `--role read`.

## Load the sample data

The Router's sample data is the shop's intents. The step has a CLI variant and a Python variant that do the same work, so run either one.

The `iris` commands and the Python snippets read the Router's values from your shell. Load `.env` once in the terminal you use for the rest of this tutorial, and save each Python snippet to a file in the kit's top folder before you run it:

```bash
set -a; source .env; set +a
```

### Load the intents (CLI)

Each intent in `data/iris/intents.json` has a name, a description, a target, and its examples:

```json
{
    "name": "order_status",
    "description": "The shopper asks where an order or parcel is, when it arrives, or what happened to it.",
    "target": { "type": "tool", "ref": "order_status" },
    "examples": [
        "where is my order",
        "track my package",
        "has my parcel shipped yet",
        "when will my delivery arrive"
    ]
}
```

Define the shop's intents on your Router, and list them:

```bash
python scripts/seed/setup.py intents
iris intent-router intents list
```

```text
$ iris intent-router intents add --file data/iris/intents.json
added 4 intents
search_products
order_status
returns_policy
off_topic
intents: defined the intents in data/iris/intents.json
NAME             EXAMPLES  TARGET                MIN SCORE
search_products  13        tool:search_products  -
order_status     9         tool:order_status     -
returns_policy   16        tool:shop_policy      -
off_topic        8         handler:off_topic     0.72
```

The kit's script defines the intents with `iris intent-router intents add --file data/iris/intents.json`, which stores each intent's target, so your app can read where to send the request. To add an intent of your own, add it to that file and run the step again.

### Load the intents (Python)

Your app can define the same intents with the SDK. `IntentRouter.from_env()` reads the Router's endpoint, ID, and key from the environment, and `define` creates an intent or replaces the one that has the same name:

```python
import json

from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

with open("data/iris/intents.json", encoding="utf-8") as file:
    intents = json.load(file)["intents"]

for intent in intents:
    router.define(
        intent["name"],
        description=intent["description"],
        target=intent["target"],
        examples=intent["examples"],
        min_score=intent.get("minScore"),
    )

for intent in router.intents():
    print(intent.name, len(router.examples(intent.name)), intent.target.type, intent.target.ref, intent.min_score)
```

```text
search_products 13 tool search_products None
order_status 9 tool order_status None
returns_policy 16 tool shop_policy None
off_topic 8 handler off_topic 0.72
```

## Try the Router

`match` is the call your app makes on every turn. It returns the intents that match a request, best first.

### Match a request (CLI)

Match a request in words that no example uses:

```bash
iris intent-router match "where is my parcel"
```

```text
SCORE  INTENT        TARGET             EXAMPLE
0.73   order_status  tool:order_status  where is my order
```

A request that no intent covers returns no match:

```bash
iris intent-router match "what's the weather in Paris"
```

```text
no match
```

### Match a request (Python)

Each match has the intent's name, its score, its target, and the closest example. When nothing matches, the result is empty and its `best` is `None`:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

for match in router.match("where is my parcel"):
    print(match.name, round(match.score, 2), match.target.type, match.target.ref)
    print(match.matched_example.text)

best = router.match("what's the weather in Paris").best
print(best)
```

```text
order_status 0.73 tool order_status
where is my order
None
```

### Compare more requests

With the shop's intents, we got these results:

| Request                                | Result                                     | Closest example                                |
| -------------------------------------- | ------------------------------------------ | ---------------------------------------------- |
| where is my parcel                     | `order_status`, with a score of 0.73       | where is my order                              |
| has my order shipped yet               | `order_status`, with a score of 0.87       | has my parcel shipped yet                      |
| show me running shoes under 80 dollars | `search_products`, with a score of 0.93    | show me running shoes for men under 80 dollars |
| how long do refunds take               | `returns_policy`, with a score of 0.72     | how do refunds work                            |
| tell me a joke                         | `off_topic`, with a score of 1.00          | tell me a joke                                 |
| what's the weather in Paris            | No match                                   | None                                           |
| can I send these back                  | No match. The closest example scored 0.68. | can I return them if they don't fit            |

Only `tell me a joke` is one of the examples. The Router matches by meaning, so a request doesn't have to repeat an example word for word. Scores depend on the embedding model, so your numbers can differ.

When nothing matches, the Router returns an empty list, and your app decides what happens next. A common choice is to hand the request to the model.

### Add an example for a request that didn't match (CLI)

The last request in the table is a returns question, but it scored under the Router's minimum score of 0.70. When a request you expect to match returns nothing, add an example. Don't lower the minimum score, because a lower minimum also lets unrelated requests match:

```bash
iris intent-router examples add returns_policy "can I send these back"
iris intent-router match "could I send this jacket back"
```

```text
exm_62e21fc5e158cc5a164d92f295319013  can I send these back
SCORE  INTENT          TARGET            EXAMPLE
0.73   returns_policy  tool:shop_policy  can I send these back
```

The first line is the new example with its ID. The new example also catches a request the Router hasn't seen before. You can run the same checks in the console: on your Router's **Intents** tab, enter a request under **Try a query** and select **Match**.

### Add an example for a request that didn't match (Python)

`add_examples` adds phrasings to an intent from your app:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

router.add_examples("returns_policy", ["can I send these back"])
best = router.match("could I send this jacket back", limit=1).best
print(best.name, round(best.score, 2), best.matched_example.text)
```

```text
returns_policy 0.73 can I send these back
```

## Use the match in your app

Your app branches on the target of the best match. The kit's `scripts/ask.py` does this for the shop: it calls the order tool for `order_status`, reads the published policy for `shop_policy`, and answers `off_topic` with a redirect.

A few habits keep routing reliable as your intents grow:

- **Treat the score as similarity.** A score says how close the request is to an example. It doesn't say how likely the intent is to be right, so test real requests before you change a minimum score.
- **Add an example before you lower a minimum score.** A lower minimum also lets unrelated requests match.
- **Test requests that should match nothing.** Unrelated requests and requests that sit between two intents show whether your examples overlap.
- **Handle a failed call apart from an empty list.** An empty list means the Router found no intent. A failed call means your app doesn't know the intent yet, so it shouldn't run an action that needs one.

## Clean up (CLI)

To empty the Router and keep it, remove its intents and their examples. The command asks you to confirm:

```bash
iris intent-router clear --scope intents
```

To delete the Router itself, use the two Redis Cloud keys in `.env.cloud`. A delete can't be undone:

```bash
(set -a; source .env.cloud; source .env; set +a; iris intent-router service delete "$IRIS_INTENT_ROUTER_ID")
```

The Router finishes deleting after about two minutes. Until then, its name is still taken. Deleting a Router keeps its key. List the Router's keys with `iris identity keys list --resource-id <router-id>`, and delete them with `iris identity keys revoke <key-id>`. Then remove the `IRIS_INTENT_ROUTER_*` lines from `.env`.

## Clean up (Python)

Your app's key can remove the Router's intents and their examples:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()
router.clear()
print(len(router.intents()))
```

```text
0
```

`clear` keeps the Router. Deleting the Router takes the CLI, because a delete needs your Redis Cloud keys, and your app holds only the Router's own key.

## Next steps

- [Intent Router quickstart](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/quickstart/)
- [How Redis Iris works](https://redis.io/docs/latest/develop/ai/context-engine/concepts/)
- [Getting started with Redis Iris Agent Playbooks](https://redis.io/tutorials/getting-started-with-redis-iris-agent-playbooks/), the capability that holds the approved answers and procedures a target can point to
- [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
