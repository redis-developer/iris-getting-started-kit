# Getting Started with Redis Iris Intent Router

> **TL;DR:** Intent Router is the Redis Iris capability that tells your app what a request is asking for. You define intents with a few example phrasings each, and the Router matches a request to an intent by meaning and returns the intent's target. This tutorial explains how a match works, then creates a Router for a sample shop, loads its intents, and matches real requests. It also checks the Router, compares every intent's score, tunes a minimum score, and sends each match to its target. Every step is shown with the `iris` command-line interface (CLI) and with Python.

An agent has to decide where each request goes before it can answer. [Intent Router](https://redis.io/intent-router/) makes that decision from the meaning of the request, with one embedding call and one vector search. No large language model (LLM) reads the request.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the Router that the assistant asks first on every turn. Intent Router is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and it works on its own.

The tutorial uses the CLI and Python. Intent Router also has a TypeScript client and an HTTP API, and you can manage a Router in the Redis Cloud console. The [Intent Router documentation](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/) covers each of them, and each section of this tutorial links to the page that goes deeper.

## What is Intent Router?

Intent Router is a service that holds your intents. An intent is a named thing a user may want, such as `order_status`. Each intent has example phrasings and a target, which says where a matched request should go. Your app sends a request to the Router and gets back the intents that match, best first, each with its score and its target.

```mermaid
graph LR
    A["where is my parcel"] --> B["Intent Router"]
    B --> C["order_status, score 0.73, target tool:order_status"]
    C --> D["Your app calls the order tool"]
```

[Choose a client](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/developer-guide/#choose-a-client) compares the Python package, the TypeScript client, the CLI, and the HTTP API.

## The problem Intent Router solves

Shoppers ask one thing in many ways. "Where is my parcel", "has my order shipped yet", and "track my package" all ask for the status of an order, and your agent has to send all three to the same place. Agents usually make that decision in one of two ways:

| How your agent routes today                 | What goes wrong                                                            |
| ------------------------------------------- | -------------------------------------------------------------------------- |
| Keyword rules or regular expressions        | A new phrasing matches no rule, so the rules grow with every missed case   |
| An extra model call that only picks a route | Every turn pays for a model call, in latency and tokens, before any answer |

Intent Router replaces both. You give each intent a few example phrasings, and the Router matches a request to the intent whose examples mean the same thing. A phrasing the Router hasn't seen still matches when its meaning is close to an example.

## What does the Router do, and what does your app do?

The Router finds the intent. Your app acts on it. The Router never calls a tool, a model, or another service:

| Step          | Intent Router                                                               | Your app                                                             |
| ------------- | --------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Define        | Stores your intents, their examples, and their targets                      | Decides which intents exist and what each target means               |
| Match         | Embeds the request, searches the examples, and returns the matching intents | Sends the request and reads the result                               |
| Dispatch      | Returns the target as data                                                  | Calls the tool, the agent, the model, or the person the target names |
| No match      | Returns an empty list                                                       | Hands the request to the model, or asks the user what they need      |
| Close matches | Returns each matching intent with its score, best first                     | Takes the best one, or asks the user which one they mean             |

A match names where a request should go. Your app still checks that the user is allowed to go there.

## When should you use Intent Router?

A target is data that your app reads, so one Router can serve several kinds of routing decision. A Router's template is a label for three of them (`agent`, `guardrails`, and `model`):

| Use                      | What the intent's target names                 | Example                                                                              |
| ------------------------ | ---------------------------------------------- | ------------------------------------------------------------------------------------ |
| Route to a tool or agent | The tool or the agent that owns the request    | "Where is my order" goes to the shop's order tool                                    |
| Reuse an approved answer | A published answer or procedure                | "How long do refunds take" goes to the shop's published refund policy                |
| Guardrails               | A handler for requests your agent won't answer | "Tell me a joke" gets a polite redirect, and no other service is called              |
| Choose a model           | The model that suits the request               | A routine question goes to a fast model, and a planning request to a reasoning model |
| Hand off to a person     | A queue or a team                              | A refund request outside the return policy goes to a person who can approve it       |

The sample shop uses the first three. [Choose how to use it](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/#choose-how-to-use-it) describes the uses that the documentation covers.

## Core concepts

| Term          | What it is                                                                                                                                   | In the sample shop                                                                       |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Router        | One set of intents, with one embedding model and one minimum score                                                                           | `shop-router`                                                                            |
| Intent        | A named thing a user may want                                                                                                                | `search_products`, `order_status`, `returns_policy`, `off_topic`                         |
| Example       | One phrasing of an intent                                                                                                                    | `where is my order`                                                                      |
| Target        | Where a matched request should go: a type, a reference, and optional arguments. The Router returns it and never runs it.                     | `tool: order_status`                                                                     |
| Minimum score | The lowest score that counts as a match. You set it on the Router, on one intent, or on one request.                                         | The Router's is 0.70. `off_topic` sets a stricter 0.72.                                  |
| Description   | A sentence that says when the intent should win. People read it, and a match returns it.                                                     | "The shopper asks where an order or parcel is, when it arrives, or what happened to it." |
| Metadata      | Labels on an intent, such as an owner or tags                                                                                                | None                                                                                     |
| Revision      | A value that changes on every write to an intent. Send it back with a change, and the change fails if someone else changed the intent first. | Shown by `iris intent-router intents show`                                               |
| Agent key     | The key your app sends with every request. Its role is `read`, `write`, or `full`, on one Router.                                            | `IRIS_INTENT_ROUTER_API_KEY` in `.env`                                                   |

[Intent Router concepts](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/concepts/) describes each of these in more detail.

## How does a match work?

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

Three numbers shape a match. The Router reads the 50 examples closest to the request, unless a self-managed deployment sets another number. It returns up to five intents unless your app asks for more, and it rejects a request for more than 50. A score is 1 minus the cosine distance between the request and an example, so it runs from 0 to 1, and a higher score is a closer match.

An intent whose minimum score is 0 uses the Router's minimum score. Only a request can lower the minimum score to 0, which returns the closest intents whatever their scores. [Matching](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/concepts/#matching) describes the scoring in full.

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
| `--template`                            | A label that says what the Router is for: `custom`, `model`, `guardrails`, or `agent`. Every template matches the same way.          |
| `--min-score`                           | The Router's minimum score                                                                                                           |
| `--url`                                 | The Router's endpoint, which the CLI writes to `.env`                                                                                |
| `--wait`, `--wait-timeout`              | Returns only when the Router is ready to take intents, and gives up after this many seconds. The default is 120.                     |
| `--reuse`                               | Uses the Router that already has this name instead of failing. The command can also run again after a wait that timed out.           |
| `--write-env`                           | Creates the Router's key, and writes `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID`, and `IRIS_INTENT_ROUTER_API_KEY` to the file |

You can't change the database or the embedding model after you create the Router. A new Router can take a few minutes to become ready, so the script waits for it.

The embedding model also sets how much memory the Router uses: about 4 bytes for each dimension of each example, plus the graph of the search index. To list the embedding models you can choose from, use your Redis Cloud keys:

```bash
(set -a; source .env.cloud; source .env; set +a; iris intent-router service models --purpose embedding)
```

```text
PROVIDER  MODEL                   PURPOSE    DIMENSIONS
openai    text-embedding-3-small  EMBEDDING  1536
```

The Router's key can do everything on this one Router, because `--role` defaults to `full`. The kit's script needs to define intents, which takes `write`. For an app that only matches requests, create the key with `--role read`.

A key's role decides what the key can do on its Router:

| Role    | What the key can do                                                                                          |
| ------- | ------------------------------------------------------------------------------------------------------------ |
| `read`  | Match requests, read intents and examples, and check the Router's health                                     |
| `write` | Everything `read` can do. It can also create, change, and delete intents and examples, and clear the Router. |
| `full`  | Everything `write` can do. The documentation lists no operation that needs more than `write`.                |

We tested the first two roles on a test Router. With a `read` key, a match works, and adding an example fails with HTTP 403. With a `write` key, clearing the Router works.

To give an app its own key, run `iris intent-router service key <router-id> --role read --name <key-name> --write <file>` with your Redis Cloud keys loaded. The command saves the new key as `IRIS_INTENT_ROUTER_API_KEY` in the file you name, so name a file other than `.env`. A key expires after 90 days unless you set `--expires`. [Issue agent keys](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/#issue-agent-keys) describes the roles.

To create a Router in a browser, follow [Create an Intent Router](https://redis.io/docs/latest/operate/iris/intent-router/create-router/) for the Redis Cloud console. In the console, every template except **Custom** adds starter intents to a new Router. A Router that you create with the CLI starts with no intents: we created one with `--template agent`, and its list of intents was empty. The console doesn't set an intent's target or an intent's own minimum score, so set those with the CLI or the SDK. To run Intent Router on your own Kubernetes cluster, see the [self-managed guide](https://redis.io/docs/latest/operate/iris/intent-router/self-managed/). [Manage Routers](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/) covers every setting of a Router.

### Check the Router

Three commands show whether the Router can serve and how it's set up. `health` uses the Router's key. The other two use your Redis Cloud keys:

```bash
(set -a; source .env; set +a; iris intent-router health)
(set -a; source .env.cloud; source .env; set +a; iris intent-router service show "$IRIS_INTENT_ROUTER_ID")
(set -a; source .env.cloud; source .env; set +a; iris intent-router service check "$IRIS_INTENT_ROUTER_ID" | cut -d: -f1)
```

```text
ok
ok   router
ok   embedder
ok   store
ok   index
router: rtr_ffd337b68cc8453cafd9ac5fb654a90e
name: shop-router
state: READY
embedding: openai/text-embedding-3-small (1536d)
min score: 0.70
revision: 6e35ad3caf3d2294670c9ddceaacb827
PASS    token accepted (service)
PASS    router (service)
PASS    identity service (identity)
PASS    agent key (identity)
PASS    data read (data)
```

`health` checks four parts: the Router's state, the embedding provider, the store that holds the intents, and the search index. When a part fails, its line says why, and the command exits with an error. `service check` follows a request from your Redis Cloud keys to the Router's key, and it stops at the first step that fails. In Python, `router.health()` returns the same four checks, and its `ok` is `True` when all of them pass.

A Router is in one of five states, and the state decides what a request gets:

| State          | What it means                                                                                   | What a request gets |
| -------------- | ----------------------------------------------------------------------------------------------- | ------------------- |
| `PROVISIONING` | The Router is building its search index                                                         | HTTP 409            |
| `READY`        | The Router serves requests                                                                      | A result            |
| `SUSPENDED`    | You paused the Router. It keeps its intents.                                                    | HTTP 423            |
| `FAILED`       | The Router couldn't be set up, and its `failureReason` says why. Delete it and create it again. | HTTP 409            |
| `DELETING`     | The Router is being removed                                                                     | HTTP 404            |

To change a Router after you create it, run `iris intent-router service update` with your Redis Cloud keys:

| Command                                                                        | What it does                                         |
| ------------------------------------------------------------------------------ | ---------------------------------------------------- |
| `iris intent-router service update "$IRIS_INTENT_ROUTER_ID" --min-score 0.75`  | Changes the Router's minimum score                   |
| `iris intent-router service update "$IRIS_INTENT_ROUTER_ID" --state suspended` | Stops the Router from serving, and keeps its intents |
| `iris intent-router service update "$IRIS_INTENT_ROUTER_ID" --state ready`     | Lets a suspended Router serve again                  |

A change to a Router doesn't reach matching at once. In our tests, each change took between one and three minutes to reach matching, and until then the Router answered with its old setting. A change to an intent or to an example is different: the next match uses it. [Update a Router](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/#update-a-router) and [Suspend and resume a Router](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/#suspend-and-resume-a-router) describe these commands, and [View and manage an Intent Router](https://redis.io/docs/latest/operate/iris/intent-router/manage-router/) shows the same settings in the Redis Cloud console.

## Load the sample data

The Router's sample data is the shop's intents. The step has a CLI section and a Python section that do the same work, so run either one. The CLI section is open.

The `iris` commands and the Python snippets read the Router's values from your shell. Load `.env` once in the terminal you use for the rest of this tutorial, and save each Python snippet to a file in the kit's top folder before you run it:

```bash
set -a; source .env; set +a
```

### Load the intents

<details open>
<summary>CLI</summary>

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

`intents add` replaces an intent that has the same name, and it clears the fields you leave out. The Router checks every intent in the file before it writes one, so one invalid intent stops the whole file. While it replaces an intent, the Router writes the new examples before it removes the old ones, so a match at that moment never finds the intent empty. [Add several intents](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#add-several-intents) describes the file, which can hold up to 100 intents.

</details>

<details>
<summary>Python</summary>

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

`define` replaces the whole intent, as `intents add` does. To add several intents in one request, pass a list of dictionaries to `define_many`. Each dictionary takes the keys `name`, `description`, `target`, `examples`, `min_score`, and `metadata`, so rename the file's `minScore` first. [Create or replace an intent](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#create-or-replace-an-intent) lists every field of an intent.

</details>

### Inspect an intent and its examples

<details open>
<summary>CLI</summary>

Show one intent, and list the first three of its examples:

```bash
iris intent-router intents show order_status
iris intent-router examples list order_status --limit 3
```

```text
intent: order_status
examples: 9
target: tool:order_status
min score: -
revision: c45b28dfeb57ede73e35977173869aae
EXAMPLE ID                            TEXT
exm_d71d5cb3ac489cd80328bf4b3be59933  where is my order
exm_dccd8fd7bc628ac2ebdf1fc4a6679691  track my package
exm_a425b529bc48464d9d1d02cfe62ca2eb  has my parcel shipped yet
more: --cursor bzoz
```

A `-` under the minimum score means that the intent uses the Router's. The revision changes each time you write the intent, so yours differs. The last line says that more examples follow, and `--all` lists every one. An example's ID comes from its text, so adding the same phrasing twice keeps one example.

</details>

<details>
<summary>Python</summary>

`intent` reads one intent, and `examples` returns all of its examples:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

intent = router.intent("order_status")
print(intent.name, intent.example_count, intent.revision)

examples = router.examples("order_status")
for example in examples[:3]:
    print(example.example_id, example.text)
```

```text
order_status 9 c45b28dfeb57ede73e35977173869aae
exm_d71d5cb3ac489cd80328bf4b3be59933 where is my order
exm_dccd8fd7bc628ac2ebdf1fc4a6679691 track my package
exm_a425b529bc48464d9d1d02cfe62ca2eb has my parcel shipped yet
```

</details>

[Read and list intents](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#read-and-list-intents) and [Manage examples](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#manage-examples) describe both calls and how a long list is split into pages.

## Try the Router

`match` is the call your app makes on every turn. It returns the intents that match a request, best first.

### Match a request

<details open>
<summary>CLI</summary>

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

</details>

<details>
<summary>Python</summary>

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

</details>

[Send a query](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/match/#send-a-query) lists every field of a request and of a match.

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

### See every intent's score

<details open>
<summary>CLI</summary>

A minimum score on the request overrides the intent's and the Router's. Set it to 0 to see how close every intent is, which shows why a request matched or didn't:

```bash
iris intent-router match "where is my parcel" --min-score 0
iris intent-router match "can I send these back" --min-score 0 --limit 2
```

```text
SCORE  INTENT           TARGET                EXAMPLE
0.73   order_status     tool:order_status     where is my order
0.35   returns_policy   tool:shop_policy      can I cancel my order after placing it
0.22   off_topic        handler:off_topic     how do I fix my python code
0.20   search_products  tool:search_products  find women's handbags
SCORE  INTENT          TARGET             EXAMPLE
0.68   returns_policy  tool:shop_policy   can I return them if they don't fit
0.36   order_status    tool:order_status  did my shoes get delivered
```

The first request has one close intent and three distant ones, so the match is clear. The second request is the last one in the table above: `returns_policy` is the closest intent at 0.68, just under the Router's minimum score of 0.70. Use a minimum score of 0 to read scores while you tune, and leave it out when your app routes.

</details>

<details>
<summary>Python</summary>

`match` takes the same two options as `min_score` and `limit`:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

for match in router.match("where is my parcel", min_score=0, limit=3):
    print(round(match.score, 2), match.name, "|", match.matched_example.text)
```

```text
0.73 order_status | where is my order
0.35 returns_policy | can I cancel my order after placing it
0.22 off_topic | how do I fix my python code
```

</details>

### Add an example for a request that didn't match

<details open>
<summary>CLI</summary>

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

</details>

<details>
<summary>Python</summary>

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

</details>

The next match uses a new example, so you don't retrain or redeploy anything. To remove an example, delete it by its ID with `iris intent-router examples delete returns_policy <example-id>`, or with `router.remove_example("returns_policy", "<example-id>")` in Python. [Manage examples](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#manage-examples) covers both.

### Set a stricter minimum score on one intent

<details open>
<summary>CLI</summary>

An intent that matches too easily can have its own minimum score, as `off_topic` does. Raise the minimum score of `returns_policy`, match a request that scores under it, and then set the intent back to the Router's minimum score:

```bash
iris intent-router intents update returns_policy --min-score 0.75
iris intent-router match "how long do refunds take"
iris intent-router intents update returns_policy --min-score 0
iris intent-router match "how long do refunds take"
```

```text
intent: returns_policy
examples: 17
target: tool:shop_policy
min score: 0.75
revision: 722b87f5f32e3bd386a9fd892a5a839c
no match
intent: returns_policy
examples: 17
target: tool:shop_policy
min score: -
revision: 01373292a99f729397ddcd9064696b2e
SCORE  INTENT          TARGET            EXAMPLE
0.72   returns_policy  tool:shop_policy  how do refunds work
```

`intents update` changes only the options you pass, and it doesn't embed the examples again. A minimum score of 0 on an intent means "use the Router's".

</details>

<details>
<summary>Python</summary>

`update` sends only the fields you pass, and `None` clears a field:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

intent = router.update("returns_policy", min_score=0.75)
print(intent.name, intent.min_score)
print(router.match("how long do refunds take").best)

intent = router.update("returns_policy", min_score=None)
print(intent.name, intent.min_score)
best = router.match("how long do refunds take").best
print(best.name, round(best.score, 2))
```

```text
returns_policy 0.75
None
returns_policy None
returns_policy 0.72
```

</details>

To change an intent only if nobody else changed it first, send the revision you read: `--expected-revision <revision>` with the CLI, or `expected_revision` in Python. A revision that is out of date fails with HTTP 412. [Update an intent's configuration](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#update-an-intents-configuration) and [Avoid overwriting concurrent changes](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#avoid-overwriting-concurrent-changes) describe both.

### Choose what to change

| What you see                            | What to change                                                                                          |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| One intent matches too easily           | Raise that intent's minimum score                                                                       |
| One intent misses real requests         | Add examples that use the missed wording. Lower the intent's minimum score only if examples don't help. |
| Every intent is too strict or too loose | Change the Router's minimum score                                                                       |
| An intent matches requests it shouldn't | Read the closest example in the match, then reword or remove that example                               |
| Two intents match the same requests     | Add examples that tell them apart, or raise their minimum scores                                        |

[Control relevance and result count](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/match/#control-relevance-and-result-count) explains how the three minimum scores combine, and [Write good examples](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/#write-good-examples) has four rules for examples.

## Use the match in your app

Your app branches on the target of the best match. The kit's `scripts/ask.py` does this for the shop: it calls the order tool for `order_status`, reads the published policy for `shop_policy`, and answers `off_topic` with a redirect.

### Send each match to its target

<details open>
<summary>Python</summary>

A handler takes the best match, checks that one exists, and reads its target. This handler returns the target as text where your app would call a tool:

```python
from redis_intent_router.errors import IntentRouterError
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()

def route(request: str, limit: int = 2) -> str:
    try:
        matches = router.match(request, limit=limit)
    except IntentRouterError as error:
        return f"failed call: HTTP {error.status_code}"
    best = matches.best
    if best is None:
        return "no intent: hand the request to the model"
    return f"{best.target.type}:{best.target.ref}"

print(route("has my order shipped yet"))
print(route("how long do refunds take"))
print(route("tell me a joke"))
print(route("what's the weather in Paris"))
print(route("where is my parcel", limit=51))
```

```text
tool:order_status
tool:shop_policy
handler:off_topic
no intent: hand the request to the model
failed call: HTTP 400
```

The last call asks for 51 intents, which is over the limit, so the Router rejects it. The SDK raises an `IntentRouterError` for a call that the Router rejects. The error's `status_code` is the HTTP status, and its `data.type` names the problem, such as `/errors/invalid-data`. [Act on the result](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/match/#act-on-the-result) shows the same handler in TypeScript and with the CLI.

</details>

### What if a call fails?

| HTTP status | Problem type                       | What it means                                                                             | What to do                                                    |
| ----------- | ---------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 400         | `/errors/invalid-data`             | The request is empty or longer than 2,048 characters, or it asks for more than 50 intents | Fix the request                                               |
| 401         | `/errors/authentication-failed`    | The key is missing, wrong, expired, or revoked                                            | Check the key                                                 |
| 403         | `/errors/insufficient-permissions` | The key's role doesn't allow the call, such as a `read` key that adds an example          | Use a key with the right role                                 |
| 404         | `/errors/resource-not-found`       | The intent or the Router doesn't exist                                                    | Check the name                                                |
| 409         | `/errors/router-not-serving`       | The Router isn't ready to serve yet                                                       | Wait, then try again                                          |
| 412         | `/errors/revision-conflict`        | The intent changed after you read its revision                                            | Read the intent again, then repeat the change                 |
| 423         | `/errors/router-suspended`         | The Router is suspended                                                                   | Resume the Router                                             |
| 424         | `/errors/dependency-unavailable`   | The embedding provider didn't answer                                                      | Try again after a pause                                       |
| 503         | `/errors/service-unavailable`      | The search index is rebuilding, or the database didn't answer                             | Wait for the time in the `Retry-After` header, then try again |

We reproduced the first seven on a test Router. [Handle request errors](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/limits/#handle-request-errors) has the full list.

### Habits that keep routing reliable

A few habits keep routing reliable as your intents grow:

- **Treat the score as similarity.** A score says how close the request is to an example. It doesn't say how likely the intent is to be right, so test real requests before you change a minimum score.
- **Add an example before you lower a minimum score.** A lower minimum also lets unrelated requests match.
- **Test requests that should match nothing.** Unrelated requests and requests that sit between two intents show whether your examples overlap.
- **Handle a failed call apart from an empty list.** An empty list means the Router found no intent. A failed call means your app doesn't know the intent yet, so it shouldn't run an action that needs one.
- **Ask when two intents score close together.** A request that sits between two intents may mean either one, so ask the user instead of taking the first.
- **Give each app the smallest role it needs.** An app that only matches requests needs a `read` key.

## Limits to plan for

A Router has limits on its intents, its examples, and its matches. These are the ones that shape how you write intents:

| Limit                                                 | Value                                                                                 |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Intents in one Router                                 | 1,000                                                                                 |
| Examples in one intent                                | 256                                                                                   |
| Intents in one file or one `define_many` call         | 100                                                                                   |
| Examples in one `examples add` or `add_examples` call | 256                                                                                   |
| An intent's name                                      | 128 characters: letters, digits, `.`, `_`, and `-`, starting with a letter or a digit |
| An example, or the request of a match                 | 2,048 characters                                                                      |
| A description                                         | 1,024 characters                                                                      |
| Intents that one match returns                        | 5 unless you ask for more, and 50 at most                                             |
| The time a new Router has to become ready             | 10 minutes                                                                            |
| The time until a revoked key stops working            | Up to 5 minutes                                                                       |

We tested two of them: a match that asks for 51 intents fails with HTTP 400, and so does a request of 2,049 characters. [Service limits and errors](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/limits/) has the full list and the defaults that a self-managed deployment can change.

## Clean up

<details open>
<summary>CLI</summary>

To empty the Router and keep it, remove its intents and their examples. The command asks you to confirm, and `--yes` skips the question:

```bash
iris intent-router clear --scope intents
```

To remove one intent and its examples, run `iris intent-router intents delete <intent-name>`.

To delete the Router itself, use the two Redis Cloud keys in `.env.cloud`. A delete can't be undone:

```bash
(set -a; source .env.cloud; source .env; set +a; iris intent-router service delete "$IRIS_INTENT_ROUTER_ID")
```

The Router finishes deleting after about two minutes. Until then, its name is still taken. Deleting a Router keeps its key. List the Router's keys with `iris identity keys list --resource-id <router-id>`, and delete them with `iris identity keys revoke <key-id>`. Then remove the `IRIS_INTENT_ROUTER_*` lines from `.env`.

A revoked key can keep working for up to five minutes. To stop a Router and keep its intents, suspend it, as [Check the Router](#check-the-router) shows. In the Redis Cloud console, a Router's **Configuration** tab has the same delete under **Danger zone**. [Delete a Router](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/#delete-a-router) describes what a delete removes.

</details>

<details>
<summary>Python</summary>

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

`clear` keeps the Router, and `router.remove("<intent-name>")` removes one intent. Deleting the Router takes the CLI, because a delete needs your Redis Cloud keys, and your app holds only the Router's own key.

</details>

## Next steps

### Product documentation

The product documentation covers each part of Intent Router in more depth, with examples in Python, TypeScript, the CLI, and cURL:

| Page                                                                                                                | What it covers                                                                                        |
| ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| [Intent Router](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/)                              | What Intent Router is, why to use it, and where to start                                              |
| [Concepts](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/concepts/)                          | Routers, intents, examples, targets, revisions, matching, and access                                  |
| [Developer guide](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/developer-guide/)            | Choosing a client, connecting to a Router, and handling errors                                        |
| [Quickstart](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/quickstart/)                      | Defining two intents, matching requests, adding an example, and changing a minimum score              |
| [Manage Routers](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-routers/)              | Embedding models, creating, updating, suspending, and deleting a Router, and agent keys               |
| [Manage intents and examples](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/manage-intents/) | Creating, updating, and deleting intents and examples, conditional changes, and writing good examples |
| [Match queries](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/match/)                        | The fields of a match, acting on the result, and tuning minimum scores                                |
| [API reference](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/api-reference/)                | Every operation and schema of the HTTP API                                                            |
| [Service limits and errors](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/limits/)           | Limits, problem types, and which writes are safe to repeat                                            |
| [Create an Intent Router](https://redis.io/docs/latest/operate/iris/intent-router/create-router/)                   | Creating a Router, a key, and intents in the Redis Cloud console                                      |
| [View and manage an Intent Router](https://redis.io/docs/latest/operate/iris/intent-router/manage-router/)          | Changing, suspending, and deleting a Router, and managing intents, in the Redis Cloud console         |
| [Self-managed Intent Router](https://redis.io/docs/latest/operate/iris/intent-router/self-managed/)                 | Running Intent Router on your own Kubernetes cluster                                                  |

### More tutorials

- [Getting started with Redis Iris Agent Playbooks](https://redis.io/tutorials/getting-started-with-redis-iris-agent-playbooks/), the capability that holds the approved answers and procedures a target can point to
- [Getting started with Redis Iris Context Gateway](https://redis.io/tutorials/getting-started-with-redis-iris-context-gateway/), the capability that gives the shop's agent the tools a target can name
- [Getting started with Redis Iris Agent Memory](https://redis.io/tutorials/getting-started-with-redis-iris-agent-memory/), the capability that remembers each shopper across conversations
- [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
