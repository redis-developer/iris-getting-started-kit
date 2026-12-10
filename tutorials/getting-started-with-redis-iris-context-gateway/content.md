# Getting Started with Redis Iris Context Gateway

> **TL;DR:** Context Gateway is the Redis Iris capability that gives your agent one endpoint and one key for all its tools. You connect sources of tools to a Gateway: Model Context Protocol (MCP) servers, and Context Surfaces, which generate read-only tools from records you already keep in Redis. This tutorial explains Gateways, Upstreams, Context Surfaces, and the two ways an agent finds tools, then creates a Gateway for a sample shop, generates 30 tools from the shop's records, and reads orders, shipments, and products through them. Every step is shown with the `iris` command-line interface (CLI) and with Python.

An agent is only as useful as the facts it can reach, and those facts sit in many places: a database, an internal service, a third-party server. [Context Gateway](https://redis.io/context-gateway/) puts them behind one MCP endpoint. Your agent connects once, with one key, and finds the tool it needs for the task in front of it.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the Gateway that lets the assistant read the shop's orders, shipments, and products. Context Gateway is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and it works on its own.

## What Context Gateway is

Context Gateway is an MCP gateway. A Gateway is one MCP endpoint for your agent, and each source of tools you connect to it is an Upstream. An Upstream is one of two kinds:

| Upstream        | What it provides                                                            | What you give the Gateway                         |
| --------------- | --------------------------------------------------------------------------- | ------------------------------------------------- |
| MCP server      | The tools of a third-party or in-house server                               | The server's URL and its credential               |
| Context Surface | Read-only tools that the Gateway generates from records in a Redis database | The database and a data model that describes them |

Your agent sends one agent key to the Gateway. The Gateway checks the key, finds the tool, and calls the Upstream that owns it with that Upstream's own credential.

```mermaid
graph LR
    A["Your agent"] -->|"one endpoint, one agent key"| B["Context Gateway"]
    B --> C["Context Surface"]
    C -->|"generated read-only tools"| D[("Records in Redis")]
    B -->|"the server's credential"| E["MCP server"]
```

In this tutorial, the Gateway has one Upstream: a Context Surface over the shop's records.

## The problem Context Gateway solves

A shopping assistant has to answer "where is my order" from the shop's order and shipment records. Teams usually give an agent that access in one of these ways:

| How the agent reaches the data today                          | What goes wrong                                                                                                 |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Each agent connects to every source and holds every secret    | Every new agent repeats the integration work, and each secret lives in one more place                           |
| A team writes an MCP server for the records in its database   | Someone has to write the queries, the tool schemas, and the input checks, and then host and maintain the server |
| The agent loads every tool definition before it has a task    | The definitions fill the prompt on every turn, including the tools the task never needs                         |
| The same read runs again, or a large result enters the prompt | Each repeat costs another call to the source, and the model receives rows it doesn't use                        |

A Gateway answers each of these. Your agent holds one key, a Context Surface generates the tools for your Redis records from a data model, search mode gives the agent a tool's definition only when it asks for one, and an optional cache and stored results handle repeated and large results.

## What the Gateway does and what your agent does

The Gateway serves tools. It never calls a model, and it doesn't decide which tool fits a task:

| Step      | Context Gateway                                                                           | Your agent or your team                                                         |
| --------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Connect   | Checks the agent key on every request                                                     | Your agent sends one key to one endpoint                                        |
| Register  | Stores each Upstream, its credential, and the catalog of its tools                        | Your team registers MCP servers and creates Context Surfaces                    |
| Discover  | Lists every tool, or searches the catalog for the tools that fit a query                  | Your agent, or the model, picks the tool and reads its input schema             |
| Call      | Checks the arguments against the tool's schema, runs the tool, and returns the result     | Your agent chooses the arguments                                                |
| Read data | Runs the query for a Context Surface tool against your database and returns whole records | Your team loads the records and keeps them current                              |
| Authorize | Lets a key with access to the Gateway call every tool on it                               | Your app decides what each user may see, and sets the arguments that enforce it |

The last row matters most when the tools read customer data. Every agent that can use a Gateway can read every record of every Context Surface on it. The Gateway doesn't know which shopper your agent is talking to, so your app puts the signed-in customer's ID into the tool's arguments. [Use the tools in your agent](#use-the-tools-in-your-agent) shows the pattern.

## Core concepts

| Concept            | What it means                                                                                                                                    |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Gateway            | One MCP endpoint for an agent or a team, with its own set of tools                                                                               |
| Upstream           | A source of tools registered with a Gateway: an MCP server or a Context Surface                                                                  |
| Context Surface    | An Upstream that generates read-only tools from a data model of records in a Redis database                                                      |
| Data model         | A JSON file that names your entities, their keys, their fields, the fields to index, and the relationships between entities                      |
| Namespace          | The prefix that an Upstream's tools carry. The tool `filter_order` of the Upstream with the namespace `shop` is `shop__filter_order`.            |
| Tool catalog       | The tool definitions the Gateway stored when you registered or refreshed an Upstream. Discovery reads the catalog and doesn't call the Upstream. |
| Tool exposure mode | How your agent finds tools: full mode lists every tool, and search mode lists two tools that find and run the rest                               |
| Agent key          | The key your agent sends. It carries the `use` grant on one Gateway.                                                                             |
| Tool policy        | A setting for one tool of one Upstream: how long its results are cached, and how its large results are stored                                    |
| Handle             | A reference to a large result that the Gateway stored, which your agent reads in pages, counts, or totals                                        |

## How a Context Surface turns records into tools

A Context Surface doesn't copy or import anything. Your records stay in your database, at the keys where your app writes them, and the Surface reads them where they are. You describe them in a data model, and the Gateway generates the tools from it.

For each entity in the model, the Gateway creates one search index in your database and a set of tools. What a tool can do with a field depends on how the model indexes that field:

| In the data model                     | What your agent can do with the field                             | Example in the sample data           |
| ------------------------------------- | ----------------------------------------------------------------- | ------------------------------------ |
| The key component of the entity's key | Look up one record by its ID                                      | `id` of an order                     |
| A `tag` index                         | Filter on an exact value, and group counts and totals by it       | `customerId`, `status`               |
| A `numeric` index                     | Filter on a range, sort, and total                                | `total`, `placedAt`                  |
| A `text` index                        | Search by the words in the field                                  | A product's `name` and `description` |
| No index                              | Nothing. The field is returned with the record.                   | `shippingAddress`                    |
| A relationship                        | Go from a set of records to the related records of another entity | A shipment's `order`                 |

The sample data model has five entities, and the Gateway generates 30 tools from it:

| Tools                                                  | Generated for                                                  | What the tool does                                                       |
| ------------------------------------------------------ | -------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `get_<entity>_by_id`                                   | Every entity                                                   | Returns one record by its ID                                             |
| `filter_<entity>`                                      | Every entity                                                   | Returns the records that match every tag and numeric condition you send  |
| `count_<entity>`                                       | Every entity                                                   | Counts the records, in total or by group                                 |
| `list_<entity>`                                        | Entities with a sortable numeric field: all but Customer       | Lists the records in order                                               |
| `summarize_<entity>`                                   | Entities with a numeric field: all but Customer                | Returns a sum, an average, a minimum, or a maximum, in total or by group |
| `search_<entity>_by_text`                              | Entities with a text field: Product, Customer, and order lines | Searches the text fields by word                                         |
| `expand_results`                                       | The whole Surface                                              | Follows a relationship from one set of records to another entity         |
| `intersect_results`, `union_results`, `except_results` | The whole Surface                                              | Combines sets of records from different entities                         |

Every generated tool is read-only. The tool descriptions come from your data model: the Gateway writes each entity's description, each field's description, and each field's allowed values into the tool's text, so a clear data model gives your agent tools it can find and use.

## How full mode and search mode differ

The tool exposure mode of a Gateway decides what your agent receives when it lists the tools:

| Mode   | What your agent receives                                                                | How it calls a tool                                            | Use it when                                            |
| ------ | --------------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------ |
| Full   | Every tool with its definition                                                          | By the tool's name, such as `shop__filter_order`               | The definitions fit comfortably in the agent's context |
| Search | Two tools: `search_tools`, which finds tools by a query, and `run_tool`, which runs one | Through `run_tool`, with the tool that `search_tools` returned | The Gateway serves many tools                          |

Search compares the words of the query with each tool's name, title, and description. It matches words, not meaning, so the names and descriptions in your data model decide what your agent finds.

The kit creates the Gateway in search mode. In our test, the 30 tool definitions of the sample Surface came to about 50 KB of JSON, and the two search-mode tools came to about 1 KB. [Compare search mode with full mode](#compare-search-mode-with-full-mode) switches the Gateway so you can see both.

## How caching and compression handle results

A Gateway can do two more things with a tool's result. Both are off on the Gateway you create in this tutorial, because both need a second database:

- **Caching** reuses a result. You set a tool policy with a time to live (TTL) for a tool, and for that long the Gateway answers a matching call from its stored result and doesn't call the Upstream. Every caller of the Gateway shares the cached results, so cache a tool only when its result is the same for every caller and can be a little old.
- **Compression** keeps a large result out of your agent's context. The Gateway stores the result and returns a handle, and your agent reads a page of it, selects part of it, or counts and totals it.

Both store their data in a Gateway database, which must be a different database from the one a Context Surface reads. You choose it with `--database-id` when you create or update a Gateway, and turn each feature on with `--cache enabled` and `--compression enabled`. [Manage Gateways and Upstreams](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/) has the steps, and [Context Gateway concepts](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/) explains what a handle holds.

## Install and set up

You need a Redis Cloud database for the shop's records, the sample kit, and the `iris` CLI connected to your Redis Cloud account. If you followed [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), you have all three, so continue at [Create a Gateway](#create-a-gateway).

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

1. Create a database in the [Redis Cloud console](https://cloud.redis.io/), as [Create a database](https://redis.io/tutorials/getting-started-with-redis-iris/#create-a-database) describes, and add its `REDIS_URL` to `.env`.
2. Add your two Redis Cloud API keys to `.env.cloud`, as [Connect the CLI to Redis Cloud](https://redis.io/tutorials/getting-started-with-redis-iris/#connect-the-cli-to-redis-cloud) describes.
3. List your databases, and save the ID of the one you created:

    ```bash
    python scripts/seed/setup.py databases
    python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>
    ```

## Create a Gateway

Create the shop's Gateway and its Context Surface with the kit's setup script, `scripts/seed/setup.py`. Run it from the kit's top folder:

```bash
python scripts/seed/setup.py gateway
```

The script runs two `iris` commands and prints each one before it runs. The first command creates the Gateway and the key your agent uses, and writes the Gateway's values to `.env`:

```bash
iris context-gateway service create \
    --name shop-gateway \
    --description "Tools over the sample shop's records" \
    --tool-exposure-mode search \
    --write-env .env
```

```text
created gateway shop-gateway: gw_6bcb21e60ce54fa7a78fa7f75da39a5f
note: IRIS_CONTEXT_GATEWAY_API_KEY written to .env; keys are shown once and never printed
```

| Option                 | What it sets                                                                                                                              |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `--name`               | The Gateway's name                                                                                                                        |
| `--description`        | A description for the people who manage the Gateway                                                                                       |
| `--tool-exposure-mode` | How your agent finds tools: `search` or `full`                                                                                            |
| `--write-env`          | Creates the agent's key, and writes `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID`, and `IRIS_CONTEXT_GATEWAY_API_KEY` to the file |

The agent's key carries the `use` grant on this Gateway, so it can list and call the Gateway's tools, and it can't change the Gateway. It expires after 90 days unless you set `--expires`. To create another key later, run `iris context-gateway service key <gateway-id>`.

### Add a Context Surface

A new Gateway has no tools. The script's second command adds the Context Surface as an Upstream:

```bash
iris context-gateway --gateway-id <gateway-id> upstream add \
    --kind context-surface \
    --name "Shop records" \
    --namespace shop \
    --surface-database-id <database-id> \
    --data-model data/iris/context-surface.json
```

The output starts with the number of tools the Gateway generated:

```text
activeCatalog: {"toolCount": 30}
contextSurface: dataModel "Shop records", 5 entities
```

| Option                  | What it sets                                                                |
| ----------------------- | --------------------------------------------------------------------------- |
| `--kind`                | The kind of Upstream. `context-surface` generates tools from a data model.  |
| `--name`                | The Upstream's name                                                         |
| `--namespace`           | The prefix of every tool of this Upstream, so the tools are named `shop__…` |
| `--surface-database-id` | The database that holds the records                                         |
| `--data-model`          | The file that describes the records                                         |

The data model is the kit's `data/iris/context-surface.json`. It describes five entities: Product, Customer, Order, OrderItem, and Shipment. This is the Order entity, shortened to four of its eight fields:

```json
{
    "name": "Order",
    "description": "A placed order.",
    "redis_key_template": "shop:order:{id}",
    "fields": [
        {
            "name": "id",
            "type": "str",
            "description": "Order id",
            "is_key_component": true,
            "redis_indices": []
        },
        {
            "name": "status",
            "type": "str",
            "description": "Order status",
            "allowed_values": [
                "processing",
                "shipped",
                "delivered",
                "cancelled"
            ],
            "redis_indices": [{ "type": "tag" }]
        },
        {
            "name": "total",
            "type": "float",
            "description": "Total charged in USD",
            "redis_indices": [{ "type": "numeric", "sortable": true }]
        },
        {
            "name": "shippingAddress",
            "type": "object",
            "description": "Delivery address",
            "redis_indices": []
        }
    ],
    "relationships": [
        {
            "name": "customer",
            "target": "Customer",
            "description": "The shopper who placed the order",
            "source_field": "customerId"
        }
    ]
}
```

| Part of the entity   | What the Gateway does with it                                                                 |
| -------------------- | --------------------------------------------------------------------------------------------- |
| `redis_key_template` | Finds the entity's records at the keys that match, here `shop:order:<id>`                     |
| `is_key_component`   | Uses the field to build the key for `get_order_by_id`                                         |
| `redis_indices`      | Indexes the field as `tag`, `numeric`, or `text`, which decides what the tools can do with it |
| `allowed_values`     | Writes the values into the tool's description, so your agent knows what to filter on          |
| `relationships`      | Lets `expand_results` go from a set of orders to their customers                              |

To change the tools later, edit the data model and send it again with `iris context-gateway upstream update shop --data-model data/iris/context-surface.json`. The Gateway generates the tools again and rebuilds the indexes.

## Load the sample data

The Gateway's sample data is the shop's records: 120 products, 12 customers, 20 orders, 41 order lines, and 16 shipments, each a JSON document at a key that starts with `shop:`. The Context Surface reads the records from your database, so loading them is a write to Redis, not a call to the Gateway. The step has a CLI variant and a Python variant that do the same work, so run either one.

The `iris` commands and the Python snippets read the Gateway's values and your database's URL from your shell. Load `.env` once in the terminal you use for the rest of this tutorial, and save each Python snippet to a file in the kit's top folder before you run it:

```bash
set -a; source .env; set +a
```

### Load the shop's records (CLI)

The kit's setup script writes the records in `data/shop-data.json` to your database:

```bash
python scripts/seed/setup.py data
```

```text
data: wrote 209 records (120 product, 12 customer, 20 order, 41 orderitem, 16 shipment)
```

### Load the shop's records (Python)

Each record is one `JSON.SET` command, and a pipeline sends them together:

```python
import json
import os
from pathlib import Path

import redis

records = json.loads(Path("data/shop-data.json").read_text(encoding="utf-8"))
client = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

pipeline = client.pipeline(transaction=False)
for key, record in records.items():
    pipeline.json().set(key, "$", record)
pipeline.execute()

print(len(records), "records")
```

```text
209 records
```

The Surface's indexes pick up the records in the background, which takes a moment for data of this size. In your own app, the records arrive the way they do today, from your app's own writes or from a data pipeline, and the tools read whatever is in the database at the time of the call.

## Try the Gateway

Each step has a CLI variant and a Python variant. The CLI's `tools` commands and the SDK's `ContextGateway` class both connect to the Gateway the way your agent does, with the agent's key from `.env`.

### See the tools your agent gets (CLI)

List the tools as an agent sees them:

```bash
iris context-gateway tools list
```

```text
TOOL          TITLE
search_tools
run_tool
```

The Gateway is in search mode, so your agent gets two tools, whatever the number of tools behind them. To see every tool your agent can find, search with `*`, which matches all of them:

```bash
iris context-gateway tools search "*" --limit 100
```

```text
TOOL                            UPSTREAM                             ORIGINAL NAME
shop__count_customer            up_9ea5ce67b25a4334a8252210744910a3  count_customer
shop__count_order               up_9ea5ce67b25a4334a8252210744910a3  count_order
shop__count_orderitem           up_9ea5ce67b25a4334a8252210744910a3  count_orderitem
shop__count_product             up_9ea5ce67b25a4334a8252210744910a3  count_product
shop__count_shipment            up_9ea5ce67b25a4334a8252210744910a3  count_shipment
shop__except_results            up_9ea5ce67b25a4334a8252210744910a3  except_results
shop__expand_results            up_9ea5ce67b25a4334a8252210744910a3  expand_results
shop__filter_customer           up_9ea5ce67b25a4334a8252210744910a3  filter_customer
shop__filter_order              up_9ea5ce67b25a4334a8252210744910a3  filter_order
shop__filter_orderitem          up_9ea5ce67b25a4334a8252210744910a3  filter_orderitem
shop__filter_product            up_9ea5ce67b25a4334a8252210744910a3  filter_product
shop__filter_shipment           up_9ea5ce67b25a4334a8252210744910a3  filter_shipment
shop__get_customer_by_id        up_9ea5ce67b25a4334a8252210744910a3  get_customer_by_id
shop__get_order_by_id           up_9ea5ce67b25a4334a8252210744910a3  get_order_by_id
shop__get_orderitem_by_id       up_9ea5ce67b25a4334a8252210744910a3  get_orderitem_by_id
shop__get_product_by_id         up_9ea5ce67b25a4334a8252210744910a3  get_product_by_id
shop__get_shipment_by_id        up_9ea5ce67b25a4334a8252210744910a3  get_shipment_by_id
shop__intersect_results         up_9ea5ce67b25a4334a8252210744910a3  intersect_results
shop__list_order                up_9ea5ce67b25a4334a8252210744910a3  list_order
shop__list_orderitem            up_9ea5ce67b25a4334a8252210744910a3  list_orderitem
shop__list_product              up_9ea5ce67b25a4334a8252210744910a3  list_product
shop__list_shipment             up_9ea5ce67b25a4334a8252210744910a3  list_shipment
shop__search_customer_by_text   up_9ea5ce67b25a4334a8252210744910a3  search_customer_by_text
shop__search_orderitem_by_text  up_9ea5ce67b25a4334a8252210744910a3  search_orderitem_by_text
shop__search_product_by_text    up_9ea5ce67b25a4334a8252210744910a3  search_product_by_text
shop__summarize_order           up_9ea5ce67b25a4334a8252210744910a3  summarize_order
shop__summarize_orderitem       up_9ea5ce67b25a4334a8252210744910a3  summarize_orderitem
shop__summarize_product         up_9ea5ce67b25a4334a8252210744910a3  summarize_product
shop__summarize_shipment        up_9ea5ce67b25a4334a8252210744910a3  summarize_shipment
shop__union_results             up_9ea5ce67b25a4334a8252210744910a3  union_results
```

These are the 30 tools the Surface generated. The first column is the name your agent uses. The other two columns identify the tool inside the Gateway: the ID of its Upstream, which differs in your account, and the tool's name in that Upstream's catalog.

### See the tools your agent gets (Python)

`tools` returns what your agent gets when it lists the tools, and `search` with `*` returns every tool your agent can find:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()
print([tool.name for tool in gateway.tools()])

every_tool = gateway.search("*", limit=100)
print(len(every_tool), "tools")
for tool in every_tool[:3]:
    print(tool.name)
```

```text
['search_tools', 'run_tool']
30 tools
shop__count_customer
shop__count_order
shop__count_orderitem
```

`from_env` reads `IRIS_CONTEXT_GATEWAY_URL` and `IRIS_CONTEXT_GATEWAY_API_KEY`. The SDK opens the MCP session for you.

### Find a tool for a task (CLI)

Your agent doesn't list 30 tools. It searches for the ones that fit its task:

```bash
iris context-gateway tools search "order status"
```

```text
TOOL                   UPSTREAM                             ORIGINAL NAME
shop__filter_order     up_9ea5ce67b25a4334a8252210744910a3  filter_order
shop__get_order_by_id  up_9ea5ce67b25a4334a8252210744910a3  get_order_by_id
shop__count_order      up_9ea5ce67b25a4334a8252210744910a3  count_order
shop__summarize_order  up_9ea5ce67b25a4334a8252210744910a3  summarize_order
shop__list_order       up_9ea5ce67b25a4334a8252210744910a3  list_order
```

The search returns the five best matches of 19, best first. `--limit` raises the number, up to 100. Each match is a whole tool definition, which `--json` prints. Look at one:

```bash
iris --json context-gateway tools search "get order by id" --limit 1 | python -m json.tool
```

```text
{
    "matched": 29,
    "query": "get order by id",
    "returned": 1,
    "tools": [
        {
            "_meta": {
                "com.redis.context-gateway/tool": {
                    "catalogRevision": "c3ff5d0aa1ce47bda83a4f6620de8a8c",
                    "originalName": "get_order_by_id",
                    "upstreamId": "up_9ea5ce67b25a4334a8252210744910a3"
                }
            },
            "annotations": {
                "openWorldHint": false,
                "readOnlyHint": true
            },
            "description": "Get Order by ID using a key lookup. A placed order. ID field id: Order id.",
            "inputSchema": {
                "properties": {
                    "id": {
                        "description": "The ID of the Order to retrieve. Pass only the key component, for example id=\"3\"; do not pass the full Redis key shop:order:3. Order id.",
                        "type": "string"
                    }
                },
                "required": [
                    "id"
                ],
                "type": "object"
            },
            "name": "shop__get_order_by_id"
        }
    ],
    "truncated": true
}
```

| Part of the definition | What it tells your agent                                                                                         |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `name`                 | The name to call                                                                                                 |
| `description`          | What the tool does. "A placed order" and "Order id" are the descriptions from the data model.                    |
| `inputSchema`          | The arguments the tool takes. The Gateway checks every call against it.                                          |
| `annotations`          | `readOnlyHint` is `true` for every tool of a Context Surface                                                     |
| `_meta`                | The tool's Upstream and its name there, which `run_tool` takes. The CLI and the Python SDK fill them in for you. |

`truncated` is `true` because the search found more tools than it returned.

### Find a tool for a task (Python)

`search` returns the tool definitions as objects. Print the names, then the description and the arguments of the best match:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

tools = gateway.search("order status")
for tool in tools:
    print(tool.name)

order_filter = tools[0]
print(order_filter.description)
print(sorted(order_filter.input_schema["properties"]))
```

```text
shop__filter_order
shop__get_order_by_id
shop__count_order
shop__summarize_order
shop__list_order
Filter Order by one or MORE field conditions in a single call; a record is returned only if it satisfies ALL conditions (AND) across tag_conditions and numeric_conditions. A placed order. Tag fields (tag_conditions, exact match): orderNumber: Human order number such as SHOP-100003; customerId: Owning customer id; status (values: processing, shipped, delivered, cancelled): Order status. Numeric fields (numeric_conditions, inclusive range): itemCount: Units ordered; total: Total charged in USD; placedAt: Epoch seconds when the order was placed.
['limit', 'numeric_conditions', 'offset', 'sort_by', 'sort_order', 'tag_conditions']
```

The description names every field your agent can filter on, with the field descriptions and the allowed values from the data model. A model that reads this definition knows that `status` takes `processing`, `shipped`, `delivered`, or `cancelled`.

### Read one record by its ID (CLI)

Call a tool by the name your agent sees. `--arg` passes one argument:

```bash
iris context-gateway tools call shop__get_order_by_id --arg id=ord-0003 | python -m json.tool
```

```text
{
    "currency": "USD",
    "customerId": "cust-001",
    "id": "ord-0003",
    "itemCount": 3,
    "orderNumber": "SHOP-100003",
    "placedAt": 1793275200,
    "shipping": 0,
    "shippingAddress": {
        "city": "Austin",
        "country": "US",
        "line1": "1200 Barton Springs Rd",
        "postalCode": "78704",
        "state": "TX"
    },
    "status": "shipped",
    "subtotal": 72.97,
    "total": 72.97
}
```

The tool returns the whole JSON document, including `currency`, `shipping`, and `subtotal`, which the data model doesn't declare. The ID is the last part of the key: `ord-0003` for the record at `shop:order:ord-0003`.

The CLI prints the result to standard output. It also prints a `source` line and a `meta` line to standard error, which name the Upstream and the tool that answered. The outputs in this tutorial show the result only.

An ID that doesn't exist is not an error. The tool returns `null`:

```bash
iris context-gateway tools call shop__get_order_by_id --arg id=ord-9999
```

```text
null
```

### Read one record by its ID (Python)

`call` takes the tool's name and its arguments. The result's `data` is the parsed JSON, and `is_error` tells you whether the tool failed:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

order = gateway.call("shop__get_order_by_id", id="ord-0003")
print(order.is_error, order.data["orderNumber"], order.data["status"], order.data["total"])

missing = gateway.call("shop__get_order_by_id", id="ord-9999")
print(missing.is_error, missing.data)
```

```text
False SHOP-100003 shipped 72.97
False None
```

The Gateway is in search mode, so the SDK finds the tool and calls it through `run_tool`. The same line works on a Gateway in full mode.

### Filter and sort records (CLI)

A `filter` tool takes tag conditions for exact values and numeric conditions for ranges, and returns the records that match all of them. Ask for the newest order of customer `cust-001` with a total of 50 USD or more. `--arg` sends every value as a string, so pass arguments that hold numbers or lists as JSON with `--input`:

```bash
iris context-gateway tools call shop__filter_order --input - <<'JSON' | python -m json.tool
{
    "tag_conditions": [{ "field": "customerId", "value": "cust-001" }],
    "numeric_conditions": [{ "field": "total", "min_value": 50 }],
    "sort_by": "placedAt",
    "limit": 1
}
JSON
```

```text
{
    "count": 1,
    "has_more": true,
    "limit": 1,
    "offset": 0,
    "results": [
        {
            "currency": "USD",
            "customerId": "cust-001",
            "id": "ord-0003",
            "itemCount": 3,
            "orderNumber": "SHOP-100003",
            "placedAt": 1793275200,
            "shipping": 0,
            "shippingAddress": {
                "city": "Austin",
                "country": "US",
                "line1": "1200 Barton Springs Rd",
                "postalCode": "78704",
                "state": "TX"
            },
            "status": "shipped",
            "subtotal": 72.97,
            "total": 72.97
        }
    ],
    "sort_by": "placedAt",
    "sort_order": "desc",
    "total_count": 2
}
```

| Field in the result | What it tells your agent                                              |
| ------------------- | --------------------------------------------------------------------- |
| `results`           | The records of this page                                              |
| `count`             | The number of records in this page                                    |
| `total_count`       | The number of records that match the conditions                       |
| `has_more`          | Whether more records match than this page holds                       |
| `limit`, `offset`   | The page you asked for. Send a higher `offset` to read the next page. |

Two of the customer's orders match, and the page holds the newest one. A page holds up to 100 records. `--input` also takes a file: the kit's `data/iris/order-filter.json` holds the arguments for a customer's three newest orders.

### Filter and sort records (Python)

Pass the same arguments as keyword arguments:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

orders = gateway.call(
    "shop__filter_order",
    tag_conditions=[{"field": "customerId", "value": "cust-001"}],
    numeric_conditions=[{"field": "total", "min_value": 50}],
    sort_by="placedAt",
    limit=1,
)
page = orders.data
print(page["count"], "of", page["total_count"], "matching orders, more:", page["has_more"])
for order in page["results"]:
    print(order["orderNumber"], order["status"], order["total"])
```

```text
1 of 2 matching orders, more: True
SHOP-100003 shipped 72.97
```

### Count and total records (CLI)

A `count` tool and a `summarize` tool answer a question about all the records of an entity without returning any of them. Count the shop's orders by status:

```bash
iris context-gateway tools call shop__count_order --arg function=count --arg group_by=status
```

```text
{"function":"count","group_by":"status","groups":[{"value":2,"group_value":"cancelled"},{"value":15,"group_value":"delivered"},{"value":2,"group_value":"processing"},{"value":1,"group_value":"shipped"}],"has_more":false}
```

Then total the orders' value by status:

```bash
iris context-gateway tools call shop__summarize_order --arg function=sum --arg field=total --arg group_by=status
```

```text
{"field":"total","function":"sum","group_by":"status","groups":[{"value":177.06,"group_value":"cancelled"},{"value":956.13,"group_value":"delivered"},{"value":119.92,"group_value":"processing"},{"value":72.97,"group_value":"shipped"}],"has_more":false}
```

Neither tool takes a filter. To count the records that match a condition, read `total_count` in the result of the entity's `filter` tool.

### Count and total records (Python)

Each group in the result has the group's value and the number for it:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

counts = gateway.call("shop__count_order", function="count", group_by="status")
print({group["group_value"]: group["value"] for group in counts.data["groups"]})

totals = gateway.call("shop__summarize_order", function="sum", field="total", group_by="status")
print({group["group_value"]: group["value"] for group in totals.data["groups"]})
```

```text
{'cancelled': 2, 'delivered': 15, 'processing': 2, 'shipped': 1}
{'cancelled': 177.06, 'delivered': 956.13, 'processing': 119.92, 'shipped': 72.97}
```

### Search products by text (CLI)

A `search` tool finds records by the words in their text fields. For a product, those are the name and the description. Search for products that contain both "running" and "shoes". A product's description is long, so `--max-bytes` cuts the output:

```bash
iris context-gateway tools call shop__search_product_by_text --arg query="running shoes" --arg match_mode=all --max-bytes 300
```

```text
{"count":1,"effective_match_mode":"all","effective_term_count":2,"has_more":false,"limit":10,"offset":0,"results":[{"brand":"Kestrion","colors":["White","Blue"],"description":"The Kestrion Premier ArcFly combines top performance running line with the patented Arc technology. These lightweight shoes
```

One product matches. `match_mode` decides how the words combine:

| `match_mode`    | A record matches when it contains |
| --------------- | --------------------------------- |
| `any` (default) | At least one of the words         |
| `all`           | Every word                        |
| `phrase`        | The words together, in order      |

The search matches words, not meaning: a product described as "trainers for jogging" doesn't match "running shoes".

### Search products by text (Python)

Print the fields your agent needs from each match:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

found = gateway.call("shop__search_product_by_text", query="running shoes", match_mode="all")
print(found.data["total_count"], "product")
for product in found.data["results"]:
    print(product["name"], product["price"], product["rating"])
```

```text
1 product
Kestrion Women Premier Arcfly White Sports Shoes 49.99 4.5
```

To find products by their attributes, use `shop__filter_product`. The kit's `scripts/ask.py` filters for sports shoes up to 80 USD, sorted by rating.

### Follow a relationship between records (CLI)

The data model declares that a shipment belongs to an order. `expand_results` starts from a set of records and returns the related records of the other entity. Find the orders of customer `cust-001` that have a delayed parcel:

```bash
iris context-gateway tools call shop__expand_results --input - <<'JSON'
{
    "set": {
        "entity": "Shipment",
        "tag_conditions": [
            { "field": "customerId", "value": "cust-001" },
            { "field": "status", "value": "delayed" }
        ]
    },
    "relationship": "order"
}
JSON
```

```text
{"complete":true,"count":1,"entity":"Order","has_more":false,"ids":["shop:order:ord-0003"],"limit":10,"offset":0}
```

The `set` describes the starting records, and `relationship` names the one to follow. The result holds the keys of the related orders, not the orders. Read each order with `shop__get_order_by_id`, as you did for `ord-0003`. The three `results` tools, `intersect_results`, `union_results`, and `except_results`, combine sets in the same way.

### Follow a relationship between records (Python)

Follow the relationship, then read each order by the last part of its key:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

related = gateway.call(
    "shop__expand_results",
    set={
        "entity": "Shipment",
        "tag_conditions": [
            {"field": "customerId", "value": "cust-001"},
            {"field": "status", "value": "delayed"},
        ],
    },
    relationship="order",
)
print(related.data["entity"], related.data["ids"])

for key in related.data["ids"]:
    order = gateway.call("shop__get_order_by_id", id=key.rsplit(":", 1)[1]).data
    print(order["orderNumber"], order["status"])
```

```text
Order ['shop:order:ord-0003']
SHOP-100003 shipped
```

### Read the metadata of a result (CLI)

Every result carries metadata about the call. `--json` prints the whole MCP response:

```bash
iris --json context-gateway tools call shop__count_order --arg function=count | python -m json.tool
```

```text
{
    "_meta": {
        "com.redis.context-gateway/invocation": {
            "catalogRevision": "c3ff5d0aa1ce47bda83a4f6620de8a8c",
            "schemaVersion": 1,
            "spanId": "c30468687fd6ebb6",
            "tool": {
                "originalName": "count_order",
                "upstreamId": "up_9ea5ce67b25a4334a8252210744910a3"
            },
            "traceId": "a3fce8a999179e12ed9455c54ae54333",
            "upstreamDurationMs": 47
        },
        "io.modelcontextprotocol/serverInfo": {
            "name": "redis-context-gateway",
            "version": "0.1.0"
        }
    },
    "content": [
        {
            "text": "{\"function\":\"count\",\"value\":20}",
            "type": "text"
        }
    ],
    "isError": false,
    "resultType": "complete"
}
```

| Field                | What it tells you                                                           |
| -------------------- | --------------------------------------------------------------------------- |
| `content`            | The result, as JSON in a text block                                         |
| `isError`            | Whether the tool reported a failure                                         |
| `tool`               | The Upstream that answered, and the tool's name there                       |
| `upstreamDurationMs` | The time the Upstream took, here the query in Redis                         |
| `traceId`, `spanId`  | The IDs of this call, which you give to support or match to your own traces |
| `catalogRevision`    | The version of the tool catalog the call used                               |

Your IDs and your duration differ.

### Read the metadata of a result (Python)

The result's `meta` holds the same metadata:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

result = gateway.call("shop__count_order", function="count")
invocation = result.meta["com.redis.context-gateway/invocation"]
print(result.data)
print(invocation["tool"]["originalName"], sorted(invocation))
```

```text
{'function': 'count', 'value': 20}
count_order ['catalogRevision', 'schemaVersion', 'spanId', 'tool', 'traceId', 'upstreamDurationMs']
```

### See a call that the Gateway refuses (CLI)

The Gateway checks the arguments of every call against the tool's input schema before it runs the tool. Sort the orders by a field that the tool doesn't sort on:

```bash
iris context-gateway tools call shop__list_order --arg sort_by=color
```

```text
Error: the Gateway didn't call the tool (invalid_arguments): Context Gateway: the arguments do not match the input schema of the tool. validating root: validating /properties/sort_by: enum: color does not equal any of: [itemCount total placedAt]. The tool was not called.
```

The message says what was wrong and that the tool didn't run. A model that receives it can correct the argument and call again.

### See a call that the Gateway refuses (Python)

The SDK raises a `ToolError` with the same message:

```python
from redis_iris import ContextGateway
from redis_iris.errors import ToolError

gateway = ContextGateway.from_env()

try:
    gateway.call("shop__list_order", sort_by="color")
except ToolError as error:
    print(error)
```

```text
Context Gateway didn't call the tool (invalid_arguments): Context Gateway: the arguments do not match the input schema of the tool. validating root: validating /properties/sort_by: enum: color does not equal any of: [itemCount total placedAt]. The tool was not called.
```

## Compare search mode with full mode

You can change a Gateway's tool exposure mode at any time, and your agent sees the change the next time it lists the tools. Changing a Gateway takes your Redis Cloud keys, so this command loads `.env.cloud` in a subshell. Switch the Gateway to full mode:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service update "$IRIS_CONTEXT_GATEWAY_ID" --tool-exposure-mode full)
```

The command prints the Gateway's settings, with `toolExposureMode: "FULL"`.

### List every tool in full mode (CLI)

List the tools as an agent sees them now:

```bash
iris context-gateway tools list
```

```text
TOOL                            TITLE
shop__count_customer
shop__count_order
shop__count_orderitem
shop__count_product
shop__count_shipment
shop__except_results
shop__expand_results
shop__filter_customer
shop__filter_order
shop__filter_orderitem
shop__filter_product
shop__filter_shipment
shop__get_customer_by_id
shop__get_order_by_id
shop__get_orderitem_by_id
shop__get_product_by_id
shop__get_shipment_by_id
shop__intersect_results
shop__list_order
shop__list_orderitem
shop__list_product
shop__list_shipment
shop__search_customer_by_text
shop__search_orderitem_by_text
shop__search_product_by_text
shop__summarize_order
shop__summarize_orderitem
shop__summarize_product
shop__summarize_shipment
shop__union_results
```

Your agent now receives all 30 definitions, and `search_tools` and `run_tool` are gone. A call looks the same in both modes:

```bash
iris context-gateway tools call shop__count_order --arg function=count
```

```text
{"function":"count","value":20}
```

### List every tool in full mode (Python)

`tools` returns every definition, and `call` works as before:

```python
from redis_iris import ContextGateway

gateway = ContextGateway.from_env()

tools = gateway.tools()
print(len(tools), "tools")
print(tools[0].name, tools[0].annotations)
print(gateway.call("shop__count_order", function="count").data)
```

```text
30 tools
shop__count_customer {'readOnlyHint': True, 'openWorldHint': False}
{'function': 'count', 'value': 20}
```

A Gateway in full mode has no search, so `gateway.search` raises an error there.

### Switch back to search mode

The rest of the series expects the Gateway in search mode, so switch it back:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service update "$IRIS_CONTEXT_GATEWAY_ID" --tool-exposure-mode search)
```

## Use the tools in your agent

A Gateway speaks MCP, so any agent framework or coding assistant that connects to an MCP server over Streamable HTTP can use it. The client needs the Gateway's endpoint and the agent's key as a bearer token. The CLI prints the configuration for a client:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway connect --client json)
```

```json
{
    "context-gateway": {
        "url": "<your-gateway-endpoint>",
        "transport": "streamable-http",
        "headers": {
            "Authorization": "Bearer <value of IRIS_CONTEXT_GATEWAY_API_KEY>"
        }
    }
}
```

Use `--client claude-code`, `--client cursor`, or `--client adk` for those clients. [Integrate with an agent](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/agent-integration/) has complete examples for the OpenAI Agents SDK, LangGraph, and Google ADK.

The kit's `scripts/ask.py` shows the other way to use the tools: your app calls them and gives the model the facts. For "where is my order", the script calls `shop__filter_order` and `shop__filter_shipment` with the customer's ID, and prints one sentence from the two results.

A few habits keep an agent that reads your data through a Gateway safe and cheap:

- **Set the user's ID in your app.** Every caller of the Gateway can read every record of the Surface. When a tool reads one customer's data, your app puts the signed-in customer's ID into the arguments, and checks the records that come back. Don't let the model choose it.
- **Organize Gateways around access.** A key can call every tool on its Gateway. Give agents with different needs different Gateways, and keep records that must stay apart in separate databases.
- **Keep the key on your server.** The agent's key belongs with your agent's runtime, not in a browser or in a prompt.
- **Write the data model for a reader.** The descriptions and the allowed values become the tool definitions, and search matches on their words.
- **Read the paging fields.** A page holds up to 100 records. `has_more` and `total_count` tell your agent whether it saw everything.
- **Give the model the fields it needs.** A tool returns whole records. When your app calls the tool, pass on the few fields the answer needs.
- **Treat `null` and an error differently.** `null` means no record has that ID. An error means your agent doesn't know yet, so it shouldn't answer as if the record doesn't exist.
- **Treat a tool's output as data.** A record can hold text that reads like an instruction. Your agent shouldn't follow it.

## Clean up (CLI)

Deleting the Gateway takes your Redis Cloud keys. Delete the Context Surface first, because Redis Cloud refuses to delete a Gateway that still has Upstreams. Each command asks you to confirm, and a delete can't be undone:

```bash
(
    set -a; source .env.cloud; source .env; set +a
    iris context-gateway upstream delete shop
    iris context-gateway service delete "$IRIS_CONTEXT_GATEWAY_ID"
)
```

Deleting the Surface drops the search indexes it created in your database, and keeps your records. Deleting the Gateway keeps its key. List the Gateway's keys with `iris identity keys list --resource-id <gateway-id>`, and delete them with `iris identity keys revoke <key-id>`. A revoked key can keep working for up to five minutes. Then remove the `IRIS_CONTEXT_GATEWAY_*` lines from `.env`.

## Clean up (Python)

Your code can delete the sample records, because they are keys in your own database:

```python
import os

import redis

client = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

keys = list(client.scan_iter(match="shop:*", count=500))
if keys:
    client.unlink(*keys)
print(len(keys), "records deleted")
```

```text
209 records deleted
```

The snippet keeps the Gateway and the Surface, whose tools now find no records. Deleting them takes the CLI, because a delete needs your Redis Cloud keys, and your code holds only the agent's key.

## Next steps

- [Context Gateway quickstart](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/quickstart/)
- [Context Gateway concepts](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/), for Upstreams, tool discovery, caching, and compression
- [Manage Context Surfaces](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/), for data models, updates, and refreshes
- [Manage Gateways and Upstreams](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/), for MCP servers, their credentials, and tool policies
- [Integrate with an agent](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/agent-integration/)
- [Getting started with Redis Iris Agent Playbooks](https://redis.io/tutorials/getting-started-with-redis-iris-agent-playbooks/), the capability that holds the shop's approved answers and procedures
- [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
