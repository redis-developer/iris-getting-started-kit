# Getting Started with Redis Iris Context Gateway

> **TL;DR:** Context Gateway is the Redis Iris capability that gives your agent one endpoint and one key for all its tools. You connect sources of tools to a Gateway: Model Context Protocol (MCP) servers, and Context Surfaces, which generate read-only tools from records you already keep in Redis. A Gateway in search mode gives your agent a tool's definition only when your agent asks for it, and a Gateway can also cache results and keep large results out of the prompt. In this tutorial, you create a Gateway for a sample online shop, generate 30 tools from the shop's records, and read orders, shipments, and products through them. You also inspect the Gateway, handle a failed call, and call the Gateway over a plain MCP session. The steps use the `iris` command-line interface (CLI) and Python.

> **Sample kit:** This tutorial uses a GitHub repository, the [Redis Iris getting-started kit](https://github.com/redis-developer/iris-getting-started-kit). The kit holds the script that creates the Gateway, the shop's records, the data model that describes them, and instructions for coding agents.

An agent is only as useful as the facts it can reach, and those facts sit in many places: a database, an internal service, a third-party server. [Context Gateway](https://redis.io/context-gateway/) puts them behind one MCP endpoint, which is called a Gateway. Your agent connects once, with one key, and finds the tool it needs for the task in front of it.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the Gateway that lets the assistant read the shop's orders, shipments, and products. Context Gateway is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/). You can use it on its own, as this tutorial does, or together with the others.

This tutorial uses the CLI and Python. Context Gateway also has a TypeScript SDK and works with any MCP client, and you can manage a Gateway in the Redis Cloud console. The [Context Gateway documentation](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/) covers each of them. Each section below links to the documentation page that goes deeper, and [Next steps](#next-steps) lists every page.

You can run every step yourself, or let a coding agent run the steps with you. To use an agent, clone the [kit](https://github.com/redis-developer/iris-getting-started-kit), and open its folder in an agent such as Claude Code, Codex, or Cursor. Then ask the agent for what you need:

<!-- prettier-ignore -->
| You want to | Ask the agent |
| --- | --- |
| Create only Context Gateway | Set up only Context Gateway for the sample shop. Follow AGENTS.md. |
| Understand Context Gateway | What does Context Gateway do, and when should I use it? |
| See an example, once the Gateway exists | Show me a Context Gateway example in Python. |

The agent asks one question at a time, and it shows each command before it runs. You type your two Redis Cloud keys into the kit's `.env.cloud` file and your database's URL into `.env` yourself, so the keys and the database's password stay out of the chat.

## Overview

Context Gateway is an MCP gateway: a service that stands between your agent and the sources of its tools. You create it as a Gateway, which is one MCP endpoint for your agent. Each source of tools that you connect to a Gateway is an Upstream, and an Upstream is one of two kinds:

<!-- prettier-ignore -->
| Upstream | What it provides | What you give the Gateway |
| --- | --- | --- |
| MCP server | The tools of a third-party or in-house server | The server's URL and its credential |
| Context Surface | Read-only tools that the Gateway generates from records in a Redis database | The database and a data model that describes them |

Your agent sends one agent key to the Gateway. The Gateway checks the key, finds the tool, and calls the Upstream that owns it with that Upstream's own credential. Your agent's key goes no further than the Gateway, and each Upstream sees only the credential you set up for it. An MCP server that you connect has to support the Streamable HTTP transport, and the Gateway has to be able to reach it.

```mermaid
graph LR
    A["Your agent"] -->|"one endpoint, one agent key"| B["Context Gateway"]
    B --> C["Context Surface"]
    C -->|"generated read-only tools"| D[("Records in Redis")]
    B -->|"the server's credential"| E["MCP server"]
```

In this tutorial, the Gateway has one Upstream: a Context Surface over the shop's records.

You and your agent reach a Gateway in several ways:

<!-- prettier-ignore -->
| Way to reach a Gateway | Who uses it | What it's for |
| --- | --- | --- |
| The `iris` CLI | You and your team | Creating and changing Gateways and Upstreams, and trying the tools as an agent does |
| The Python SDK, `redis-iris` | Your agent and your own tools | Finding and calling tools, and opening an MCP session |
| The TypeScript SDK, `@redis-iris/context-gateway` | An agent that runs on Node.js | Opening an MCP session to the Gateway |
| Any MCP client | Agent frameworks and coding assistants | Connecting with the Gateway's endpoint and the agent's key, without a Redis SDK |
| The Redis Cloud console | Your team | Creating Gateways, adding Upstreams, and setting tool policies in a browser |

[Gateways and Upstreams](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/#gateways) describes the two kinds of Upstream, and [Choose a client](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#choose-a-client) compares the clients.

You inspect a Gateway with the `iris` CLI, or on the Gateway's page in the Redis Cloud console. The page's **Upstreams** tab lists the Gateway's Upstreams, and each Upstream has a **Tools** tab that lists its tools, as [View and manage a Context Gateway](https://redis.io/docs/latest/operate/iris/context-gateway/manage-gateway/) describes. A Context Surface's records stay in your own database, and the search indexes that the Gateway builds over them are in the same database, with names that start with `idx:`. A tool such as [Redis Insight](https://redis.io/insight/) shows both.

## Why use Context Gateway

A shopping assistant has to answer "where is my order" from the shop's order and shipment records. Teams usually give an agent that access in one of these ways:

<!-- prettier-ignore -->
| How the agent reaches the data today | What goes wrong |
| --- | --- |
| Each agent connects to every source and holds every secret | Every new agent repeats the integration work, and each secret lives in one more place |
| A team writes an MCP server for the records in its database | Someone has to write the queries, the tool schemas, and the input checks, and then host and maintain the server |
| The agent loads every tool definition before it has a task | The definitions fill the prompt on every turn, including the tools the task never needs |
| The same read runs again, or a large result enters the prompt | Each repeat costs another call to the source, and the model receives rows it doesn't use |

Context Gateway answers each of these problems. Your agent holds one key for one endpoint, and the Gateway holds the credential of each source. A Context Surface generates the tools for your Redis records from a data model, so your team writes and hosts no server for them. In search mode, the Gateway gives your agent a tool's definition only when your agent asks for one. An optional cache answers a repeated read without another call to the source. Optional compression stores a large result outside the prompt, and your agent reads only the part it needs.

## Gateway and agent roles

Context Gateway serves tools, and it runs the calls your agent sends. Your agent, or the model behind it, still decides which tool fits a task and which arguments to send. A Gateway makes neither choice, because it calls no model. This table shows what each side does at every step:

<!-- prettier-ignore -->
| Step | What Context Gateway does | What your agent or your team does |
| --- | --- | --- |
| Connect | Checks the agent key on every request | Your agent sends one key to one endpoint |
| Register | Stores each Upstream, its credential, and the catalog of its tools | Your team registers MCP servers and creates Context Surfaces, with the `iris` CLI or in the Redis Cloud console |
| Discover | Lists every tool, or searches the catalog for the tools that fit a query | Your agent, or the model, picks the tool and reads its input schema |
| Call | Checks the arguments against the tool's schema, runs the tool, and returns the result | Your agent chooses the arguments |
| Read data | Runs the query for a Context Surface tool against your database and returns whole records | Your team loads the records and keeps them current |
| Authorize | Lets a key with access to the Gateway call every tool on it | Your app decides what each user may see, and sets the arguments that enforce it |

The last row matters most when the tools read customer data. Every agent that can use a Gateway can read every record of every Context Surface on it. The Gateway doesn't know which shopper your agent is talking to, so your app puts the signed-in customer's ID into the tool's arguments. [Use the tools in your agent](#use-the-tools-in-your-agent) shows the pattern.

A tool's annotations, such as read-only or destructive, describe the tool, and access to the Gateway alone decides who can call it. [Access and credentials](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/#access-and-credentials) explains how access to a Gateway is granted.

## Core concepts

<!-- prettier-ignore -->
| Concept | What it means |
| --- | --- |
| Gateway | One MCP endpoint for an agent or a team, with its own set of tools |
| Upstream | A source of tools registered with a Gateway: an MCP server or a Context Surface |
| Context Surface | An Upstream that generates read-only tools from a data model of records in a Redis database |
| Data model | A JSON file that names your entities, their keys, their fields, the fields to index, and the relationships between entities |
| Namespace | The prefix that an Upstream's tools carry. The tool `filter_order` of the Upstream with the namespace `shop` is `shop__filter_order`. |
| Tool catalog | The tool definitions the Gateway stored when you registered or refreshed an Upstream. When your agent discovers tools, the Gateway reads the catalog instead of calling the Upstream. |
| Tool exposure mode | How your agent finds tools: full mode lists every tool, and search mode lists two tools that find and run the rest |
| Agent key | The key your agent sends. It carries the `use` grant on one Gateway, which lets the key list and call that Gateway's tools. |
| Tool policy | A setting for one tool of one Upstream: how long its results are cached, and how its large results are stored |
| Handle | A reference to a large result that the Gateway stored, which your agent reads in pages, counts, or totals |
| Gateway database | A second Redis database where a Gateway keeps cached results and stored results. A Gateway needs one for either feature. |
| Refresh | A command that your team runs to make the Gateway discover an Upstream's tools again and store a new catalog |
| Disabled Upstream | An Upstream whose tools agents don't see. Its registration stays, so you can enable it again. |

The concepts above use several names and IDs. Iris generates two IDs: the Gateway's ID, which starts with `gw_` and which the setup writes to `.env`, and each Upstream's ID, which starts with `up_`. You choose an Upstream's name and its namespace. The commands in this tutorial refer to the sample Upstream by its namespace, `shop`. A record's ID is the last part of its key in your database, so the order at the key `shop:order:ord-0003` has the ID `ord-0003`.

[Context Gateway concepts](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/) describes each of these in more detail.

## Context Surfaces

A Context Surface copies and imports nothing. Your records stay in your database, at the keys where your app writes them, and the Surface's tools read them there. You describe the records in a data model, and the Gateway generates the tools from that model.

For each entity in the model, the Gateway creates one search index in your database and a set of tools. What a tool can do with a field depends on how the model indexes that field:

<!-- prettier-ignore -->
| In the data model | What your agent can do with the field | Example in the sample data |
| --- | --- | --- |
| The key component of the entity's key | Look up one record by its ID | `id` of an order |
| A `tag` index | Filter on an exact value, and group counts and totals by it | `customerId`, `status` |
| A `numeric` index | Filter on a range, sort, and total | `total`, `placedAt` |
| A `text` index | Search by the words in the field | A product's `name` and `description` |
| No index | Read it in the record that the tool returns | `shippingAddress` |
| A relationship | Go from a set of records to the related records of another entity | A shipment's `order` |

The sample data model has five entities, and the Gateway generates 30 tools from it:

<!-- prettier-ignore -->
| Tools | Generated for | What the tool does |
| --- | --- | --- |
| `get_<entity>_by_id` | Every entity | Returns one record by its ID |
| `filter_<entity>` | Every entity | Returns the records that match every tag and numeric condition you send |
| `count_<entity>` | Every entity | Counts the records, in total or by group |
| `list_<entity>` | Entities with a sortable numeric field: all but Customer | Lists the records in order |
| `summarize_<entity>` | Entities with a numeric field: all but Customer | Returns a sum, an average, a minimum, or a maximum, in total or by group |
| `search_<entity>_by_text` | Entities with a text field: Product, Customer, and order lines | Searches the text fields by word |
| `expand_results` | The whole Surface | Follows a relationship from one set of records to another entity |
| `intersect_results`, `union_results`, `except_results` | The whole Surface | Combines sets of records from different entities |

Every generated tool is read-only. The tool descriptions come from your data model: the Gateway writes each entity's description, each field's description, and each field's allowed values into the tool's text, so a clear data model gives your agent tools it can find and use.

A few rules shape a data model and the records behind it:

- **A field takes one index.** To filter on a value and also search it by its words, store the value in two fields and index each one.
- **Text fields need clean text.** Replace the line breaks in a text-indexed value with spaces before you load the record, because a line break doesn't always separate two words for the search.
- **Redis builds the indexes in the background.** The tools exist as soon as the Gateway generates them, and a search can miss records until the indexes catch up.
- **A Surface shows every record to every caller.** Every agent with access to the Gateway can read every record of the Surface, and Gateways whose Surfaces share a database can read each other's records. Keep records that must stay apart in separate databases.

[Describe your records](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#describe-your-records) covers the data model, and [Choose a source database](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#choose-a-source-database) covers these access boundaries.

## Full mode and search mode

The tool exposure mode of a Gateway decides what your agent receives when it lists the tools:

<!-- prettier-ignore -->
| Mode | What your agent receives | How it calls a tool | Use it when |
| --- | --- | --- | --- |
| Full | Every tool with its definition | By the tool's name, such as `shop__filter_order` | The definitions fit comfortably in the agent's context |
| Search | Two tools: `search_tools`, which finds tools by a query, and `run_tool`, which runs one | Through `run_tool`, with the tool that `search_tools` returned | The Gateway serves many tools |

In search mode, your agent sends a query to `search_tools`, and the Gateway compares the words of that query with each tool's name, title, and description. The Gateway matches words rather than meaning, so the names and descriptions in your data model decide what your agent finds.

A search returns the five best matches, and your agent sets `limit` to change how many. The Gateway ranks a match in a tool's name ahead of a match in its title or description. [Tool discovery](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/#tool-exposure-modes) explains the two modes, and [Discover and call tools](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#use-the-tools) shows the steps an agent follows in each.

The kit creates the Gateway in search mode, with the option `--tool-exposure-mode search`. The 30 tool definitions of the sample Surface come to about 50 KB of JSON, and the two search-mode tools come to about 1 KB. [Try full mode](#try-full-mode) switches the Gateway so you can see both.

## Caching and compression

A Gateway can do two more things with a tool's result. This tutorial describes both features and has no hands-on steps for them. Both are off on the Gateway you create, because both need a second database:

- **Caching** lets the Gateway reuse a result. You set a tool policy with a time to live (TTL) for a tool, and for that long the Gateway answers a matching call from its stored result instead of calling the Upstream. Every caller of the Gateway shares the cached results, so cache a tool only when its result is the same for every caller and can be a little old.
- **Compression** lets the Gateway keep a large result out of your agent's context. The Gateway stores the result and returns a handle, and your agent reads a page of it, selects part of it, or counts and totals it.

With compression on, your agent gets seven more tools, in full mode and in search mode:

<!-- prettier-ignore -->
| Tool | What it does |
| --- | --- |
| `run_tool_as_handle` | Calls a tool and stores its result, whatever its size |
| `describe_result` | Shows a stored result's shape, size, fields, and expiry |
| `page_results` | Reads a stored result in order, one page at a time |
| `query_results` | Selects part of a stored JSON result with a JSONPath expression |
| `count_results` | Counts the items, in total or grouped by a field |
| `aggregate_results` | Returns the count, sum, minimum, maximum, and average of selected numbers |
| `release_results` | Deletes a stored result before it expires |

A few facts help you plan for both features:

- **A cache policy belongs to one tool.** When you turn the cache on for a Gateway, the Gateway still caches nothing until you set a TTL for each tool you want cached, with `iris context-gateway policy set` or on the Upstream's **Tools** tab in the console. The Gateway refuses a cache policy for a tool that declares that it changes or destroys data.
- **Compression stores large results.** With compression on, the Gateway stores each large result and keeps it until it expires. A tool policy can change the lifetime or turn storing off for one tool.
- **A handle belongs to the caller that created it.** Only that caller can read it.
- **A stored result can be partial.** The Gateway can stop before it has the whole result when the result is too large or takes too long, so your agent reads the result's `completeness` and `warning` fields before it treats a count as a total.

Both features store their data in a Gateway database, which must be a different database from the one a Context Surface reads. You choose it with `--database-id` when you create or update a Gateway, and turn each feature on with `--cache enabled` and `--compression enabled`. [Configure caching and compression](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#turn-the-cache-and-compression-on-or-off) has the steps and the requirements for the database, [Set tool policies](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#set-tool-policies) covers the policies, and [Work with stored results](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#read-handles) shows an agent reading a handle. In the console, both features are on the Gateway's [Cache and compression](https://redis.io/docs/latest/operate/iris/context-gateway/manage-gateway/#cache-and-compression) settings.

## Prerequisites

- A [Redis Cloud](https://redis.io/try-free/) account.
- Two Redis Cloud API keys, which the CLI signs in with: the **API account key** and an **API user key**. Only an account owner can see and create these keys, so if you're a member without the owner role, ask an owner for them. [Connect the CLI to Redis Cloud](https://redis.io/tutorials/getting-started-with-redis-iris/#connect-the-cli-to-redis-cloud) shows where to copy them.
- Python 3.11 or later, for the `redis-iris` SDK and the `iris` CLI.
- Git, to download the sample kit.

## Install and set up

You need a Redis Cloud database for the shop's records, the sample kit, and the `iris` CLI connected to your Redis Cloud account. If you followed [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), you have all three, so continue at [Create a Gateway](#create-a-gateway).

> **Tip:** A coding agent can do the steps from here to [Load the sample data](#load-the-sample-data) for you. Open the kit's folder in your agent, and ask: "Set up only Context Gateway for the sample shop. Follow AGENTS.md." You still create the database, and you type your two Redis Cloud keys into `.env.cloud` and your database's URL into `.env` yourself. [Use a coding agent](https://redis.io/tutorials/getting-started-with-redis-iris/#use-a-coding-agent) describes how the agent works.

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

> **Tip:** If an `iris` command fails with `CERTIFICATE_VERIFY_FAILED`, your Python installation has no certificate bundle. Run `export SSL_CERT_FILE=$(python -m certifi)`, and run the command again.

Then connect the CLI to your account:

1. Create a database in the [Redis Cloud console](https://cloud.redis.io/), as [Create a database](https://redis.io/tutorials/getting-started-with-redis-iris/#create-a-database) describes. The last step of that section copies the database's URL. In `.env`, set `REDIS_URL` to that URL. The setup script loads the shop's records into your database through that URL.
2. Add your two Redis Cloud API keys to `.env.cloud`, as [Connect the CLI to Redis Cloud](https://redis.io/tutorials/getting-started-with-redis-iris/#connect-the-cli-to-redis-cloud) describes.
3. List your databases, and find the one you created. Then run the second command to write that database's ID to `.env`, with the value from the list's `DATABASE ID` column in place of `<database-id>`:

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

If `.env` already holds a Gateway's values, the script creates no second Gateway. It adds the Context Surface to that Gateway when the Gateway has none.

<!-- prettier-ignore -->
| Option | What it sets |
| --- | --- |
| `--name` | The Gateway's name |
| `--description` | A description for the people who manage the Gateway |
| `--tool-exposure-mode` | How your agent finds tools: `search` or `full` |
| `--write-env` | Creates the agent's key, and writes `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID`, and `IRIS_CONTEXT_GATEWAY_API_KEY` to the file |

The agent's key carries the `use` grant on this Gateway, so it can list and call the Gateway's tools. Only your Redis Cloud keys can change or delete the Gateway. The agent's key expires, and you choose when with `--expires`. To create another key later, run `iris context-gateway service key <gateway-id>`.

To create a Gateway in a browser, follow [Create a Context Gateway](https://redis.io/docs/latest/operate/iris/context-gateway/create-gateway/) for the Redis Cloud console. To run Context Gateway on your own Kubernetes cluster, see the [self-managed guide](https://redis.io/docs/latest/operate/iris/context-gateway/self-managed/).

### Add a Context Surface

A new Gateway starts empty, so the script's second command adds the Context Surface as an Upstream:

```bash
iris context-gateway --gateway-id <gateway-id> upstream add \
    --kind context-surface \
    --name "Shop records" \
    --namespace shop \
    --surface-database-id <database-id> \
    --data-model data/iris/context-surface.json
```

The script fills in the two placeholders. `<gateway-id>` is the ID of the Gateway that the first command created, which the script reads from `.env`, and `<database-id>` is the value of `SHOP_DATABASE_ID`.

The output starts with the number of tools the Gateway generated:

```text
activeCatalog: {"toolCount": 30}
contextSurface: dataModel "Shop records", 5 entities
```

<!-- prettier-ignore -->
| Option | What it sets |
| --- | --- |
| `--kind` | The kind of Upstream. `context-surface` generates tools from a data model. |
| `--name` | The Upstream's name |
| `--namespace` | The prefix of every tool of this Upstream, so the tools are named `shop__…` |
| `--surface-database-id` | The database that holds the records |
| `--data-model` | The file that describes the records |

A namespace uses lowercase letters and digits, with single hyphens between them. You can't change an Upstream's namespace or a Surface's database after you create it.

The data model is the kit's `data/iris/context-surface.json`. It describes five entities: Product, Customer, Order, OrderItem, and Shipment. The Order entity looks like this, shortened to four of its eight fields:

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

<!-- prettier-ignore -->
| Part of the entity | What the Gateway does with it |
| --- | --- |
| `redis_key_template` | Finds the entity's records at the keys that match, here `shop:order:<id>` |
| `is_key_component` | Uses the field to build the key for `get_order_by_id` |
| `redis_indices` | Indexes the field as `tag`, `numeric`, or `text`, which decides what the tools can do with it |
| `allowed_values` | Writes the values into the tool's description, so your agent knows what to filter on |
| `relationships` | Lets `expand_results` go from a set of orders to their customers |

To change the tools later, edit the data model and send it again with `iris context-gateway upstream update shop --data-model data/iris/context-surface.json`. The Gateway generates the tools again and rebuilds the indexes.

If the Gateway can't generate the tools, for example because it can't reach the database, it still registers the Upstream, and the output holds an `initialCatalogFailure` that says why. Fix the cause, then refresh the Upstream as [Check the Gateway](#check-the-gateway) shows. Don't add the Upstream a second time.

[Write the data model](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#write-a-data-model) explains each part of a model, [Check the creation result](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#check-the-creation-result) lists the causes of a failure, and [Create a Context Surface](https://redis.io/docs/latest/operate/iris/context-gateway/create-gateway/#create-a-context-surface) builds the same model in a form in the console.

### Check the Gateway

The commands that manage a Gateway sign in with your Redis Cloud keys, which are in `.env.cloud`. Each command in this section is wrapped in parentheses, which load `.env.cloud` and `.env` for that one command. Your Redis Cloud keys are gone from the terminal as soon as the command ends. List the Gateway's Upstreams:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway upstream list)
```

```text
UPSTREAM ID                          NAMESPACE  NAME          ENABLED
up_9ea5ce67b25a4334a8252210744910a3  shop       Shop records  yes
```

Then list the first tools of the Surface's catalog:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway upstream tools shop | head -4)
```

```text
TOOL                      CACHEABLE  CACHE  COMPRESSION
count_customer            yes        -      -
count_order               yes        -      -
count_orderitem           yes        -      -
```

The catalog lists each tool by its name in the Upstream, without the namespace. `CACHEABLE` says whether the tool can take a cache policy, and the last two columns show the tool's policies, which are empty on this Gateway.

One command checks every step between your terminal and a tool call:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service check "$IRIS_CONTEXT_GATEWAY_ID" | cut -d: -f1)
```

```text
PASS    token accepted (service)
PASS    gateway (service)
PASS    identity service (identity)
PASS    agent key (identity)
PASS    data read (data)
```

The check tests your Redis Cloud keys, the Gateway, the service that issues keys, the agent's key, and one request to list the tools with that key. The check stops at the first step that fails. Without `cut`, each line adds a detail, such as the date the agent's key expires.

A few more commands manage an Upstream. Run each one inside the same parentheses, in place of the `iris` command above:

<!-- prettier-ignore -->
| Task | Command |
| --- | --- |
| Show an Upstream's settings | `iris context-gateway upstream show shop` |
| Hide an Upstream's tools from agents | `iris context-gateway upstream disable shop` |
| Show its tools to agents again | `iris context-gateway upstream enable shop` |
| Generate the tools again, and recreate a missing index | `iris context-gateway upstream refresh shop` |

While an Upstream is disabled, a search finds none of its tools, and a call to one of them fails with the reason `unknown_tool`. A refresh stores a new catalog, so the `catalogRevision` in a tool's metadata changes.

[Verify the available tools](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#inspect-the-tool-catalog) and [Refresh or disable an Upstream](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#refresh-or-disable-an-upstream) describe these commands, and [Refresh the tools](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#refresh-the-tools) says when a Surface needs a refresh and when it needs a new data model.

## Load the sample data

The Gateway's sample data is the shop's records: 120 products, 12 customers, 20 orders, 41 order lines, and 16 shipments, each a JSON document at a key that starts with `shop:`. The Context Surface reads the records from your database, so you load them by writing them to Redis directly. The step has a CLI section and a Python section that do the same work, so run either one. The CLI section is open. If you already loaded the records in [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), skip the step. Running it again does no harm, because it writes the same records to the same keys.

The `iris` commands and the Python snippets read the Gateway's values and your database's URL from your shell, so load `.env` once in the terminal you use for the rest of this tutorial:

```bash
set -a; source .env; set +a
```

To run a Python snippet from this tutorial, copy it into a new file in the kit's top folder, such as `snippet.py`, and run the file in the same terminal with `python snippet.py`.

### Load the shop's records

<details open>
<summary>CLI</summary>

The kit's setup script writes the records in `data/shop-data.json` to your database:

```bash
python scripts/seed/setup.py data
```

```text
data: wrote 209 records (120 product, 12 customer, 20 order, 41 orderitem, 16 shipment)
```

</details>

<details>
<summary>Python</summary>

The snippet writes each record with one `JSON.SET` command and sends them together in a pipeline:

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

</details>

Redis indexes the records in the background, which takes a moment for data of this size. In your own app, the records arrive the way they do today, from your app's own writes or from a data pipeline, and the tools read whatever is in the database at the time of the call.

[Allow indexing to finish](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#allow-indexing-to-finish) explains what to check when a search returns fewer records than you loaded.

## Try the Gateway

Each step has a CLI section and a Python section, except [Handle failures](#handle-failures), which is Python only. The CLI's `tools` commands and the SDK's `ContextGateway` class both connect to the Gateway the way your agent does, with the agent's key from `.env`.

### View the tools

<details open>
<summary>CLI</summary>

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

</details>

<details>
<summary>Python</summary>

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

</details>

The [Context Gateway quickstart](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/quickstart/) runs the same two steps against a sample clinic directory, in Python, TypeScript, and the CLI.

### Find a tool

<details open>
<summary>CLI</summary>

Your agent searches for the tools that fit its task instead of listing all 30:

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

The search matched 19 tools and returned the five best, in order. The table shows only those five. The count of 19 is in the command's `--json` output, as `matched`. Set `--limit` to change how many tools the search returns. Each match is a whole tool definition, which `--json` also prints. Look at one:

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
                    "catalogRevision": "10d5ec23a7ba49d2aa935bc3c2437793",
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

<!-- prettier-ignore -->
| Part of the definition | What it tells your agent |
| --- | --- |
| `name` | The name to call |
| `description` | What the tool does. "A placed order" and "Order id" are the descriptions from the data model. |
| `inputSchema` | The arguments the tool takes. The Gateway checks every call against it. |
| `annotations` | `readOnlyHint` is `true` for every tool of a Context Surface |
| `_meta` | The tool's Upstream and its name there, which `run_tool` takes. The CLI and the Python SDK fill them in for you. |

`matched` is 29 and `returned` is 1, so `truncated` is `true`: the search found more tools than it returned.

</details>

<details>
<summary>Python</summary>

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

</details>

A truncated search has one of two causes, and the number of tools it returned tells you which. When the search returned as many tools as its limit, more tools matched than the limit allows, so narrow the query or raise the limit, up to 100. When the search returned fewer tools than its limit, the Gateway's cap on the size of a response stopped the results. Narrow the query then, because a higher limit returns no more tools. [Handle truncated discovery results](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#handle-truncated-discovery-results) describes both cases, and the [MCP API Reference](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/api-reference/) lists the arguments and the result of `search_tools`.

### Read a record

<details open>
<summary>CLI</summary>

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

The tool returns the whole JSON document, including `currency`, `shipping`, and `subtotal`, three fields that the data model leaves out. The ID is the last part of the key: `ord-0003` for the record at `shop:order:ord-0003`.

The CLI prints the result to standard output. It also prints a `source` line and a `meta` line to standard error, which name the Upstream and the tool that answered. The outputs in this tutorial show the result only.

For an ID that doesn't exist, the tool returns `null` instead of an error:

```bash
iris context-gateway tools call shop__get_order_by_id --arg id=ord-9999
```

```text
null
```

</details>

<details>
<summary>Python</summary>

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

`as_text()` returns the result as text, for a prompt or a log. [Read tool results](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#read-client-results) compares the fields of the SDK's result with the fields of a plain MCP result.

</details>

### Filter and sort records

<details open>
<summary>CLI</summary>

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

<!-- prettier-ignore -->
| Field in the result | What it tells your agent |
| --- | --- |
| `results` | The records of this page |
| `count` | The number of records in this page |
| `total_count` | The number of records that match the conditions |
| `has_more` | Whether more records match than this page holds |
| `limit`, `offset` | The page you asked for. A call that leaves `limit` out gets up to 10 records, and a page holds 100 at most. Send a higher `offset` to read the next page. |

Two of the customer's orders match, and the page holds the newest one. The call sorts by `placedAt` and names no `sort_order`, so the tool sorts from the highest value to the lowest, and the result reports that order as `"sort_order": "desc"`. Send `"sort_order": "asc"` to get the oldest order first.

`--input` also takes a file: the kit's `data/iris/order-filter.json` holds the arguments for a customer's three newest orders.

</details>

<details>
<summary>Python</summary>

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

</details>

[Verify the generated tools](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#verify-the-generated-tools) shows which part of a data model supports each kind of query.

### Count and total records

<details open>
<summary>CLI</summary>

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

Both tools work on every record of the entity. To count the records that match a condition, read `total_count` in the result of the entity's `filter` tool.

</details>

<details>
<summary>Python</summary>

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

</details>

### Search products by text

<details open>
<summary>CLI</summary>

A `search` tool finds records by the words in their text fields. For a product, those are the name and the description. Search for products that contain both "running" and "shoes". A product's description is long, so `--max-bytes` cuts the output:

```bash
iris context-gateway tools call shop__search_product_by_text --arg query="running shoes" --arg match_mode=all --max-bytes 300
```

```text
{"count":1,"effective_match_mode":"all","effective_term_count":2,"has_more":false,"limit":10,"offset":0,"results":[{"brand":"Kestrion","colors":["White","Blue"],"description":"The Kestrion Premier ArcFly combines top performance running line with the patented Arc technology. These lightweight shoes
```

One product matches. `match_mode` decides how the words combine:

<!-- prettier-ignore -->
| `match_mode` | A record matches when it contains |
| --- | --- |
| `any` | At least one of the words |
| `all` | Every word |
| `phrase` | The words together, in order |

A call that leaves `match_mode` out matches any of the words, and the result's `effective_match_mode` names the mode the tool used.

The tool matches words rather than meaning, so a search for "running shoes" misses a product described as "trainers for jogging".

</details>

<details>
<summary>Python</summary>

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

</details>

To find products by their attributes, use `shop__filter_product`. The kit's `scripts/ask.py` filters for sports shoes up to 80 USD, sorted by rating.

### Follow a relationship

<details open>
<summary>CLI</summary>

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

The `set` describes the starting records, and `relationship` names the one to follow. The result holds the keys of the related orders rather than the orders themselves, so read each order with `shop__get_order_by_id`, as you did for `ord-0003`. The three `results` tools, `intersect_results`, `union_results`, and `except_results`, combine sets in the same way.

</details>

<details>
<summary>Python</summary>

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

</details>

### Read result metadata

<details open>
<summary>CLI</summary>

Every result carries metadata about the call. `--json` prints the whole MCP response:

```bash
iris --json context-gateway tools call shop__count_order --arg function=count | python -m json.tool
```

```text
{
    "_meta": {
        "com.redis.context-gateway/invocation": {
            "catalogRevision": "10d5ec23a7ba49d2aa935bc3c2437793",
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

<!-- prettier-ignore -->
| Field | What it tells you |
| --- | --- |
| `content` | The result, as JSON in a text block |
| `isError` | Whether the tool reported a failure |
| `tool` | The Upstream that answered, and the tool's name there |
| `upstreamDurationMs` | The time the Upstream took, here the query in Redis |
| `traceId`, `spanId` | The IDs of this call, which you give to support or match to your own traces |
| `catalogRevision` | The version of the tool catalog the call used |

Your IDs and your duration differ.

</details>

<details>
<summary>Python</summary>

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

</details>

[Metadata keys](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/api-reference/#metadata-keys) lists every entry the Gateway adds to a tool definition and to a result.

### Refused calls

<details open>
<summary>CLI</summary>

The Gateway checks the arguments of every call against the tool's input schema before it runs the tool. Sort the orders by a field that the tool doesn't sort on:

```bash
iris context-gateway tools call shop__list_order --arg sort_by=color
```

```text
Error: the Gateway didn't call the tool (invalid_arguments): Context Gateway: the arguments do not match the input schema of the tool. validating root: validating /properties/sort_by: enum: color does not equal any of: [itemCount total placedAt]. The tool was not called.
```

The message says what was wrong and that the Gateway stopped before it called the tool. A model that receives it can correct the argument and call again.

</details>

<details>
<summary>Python</summary>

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

</details>

### Handle failures

<details open>
<summary>Python</summary>

A call can fail in three ways, and your code sees each one differently:

<!-- prettier-ignore -->
| What happens | What your code sees | What to do |
| --- | --- | --- |
| The endpoint or the key is wrong | A `ConfigurationError` | Check `IRIS_CONTEXT_GATEWAY_URL` and the agent's key |
| The Gateway refuses the call before it reaches the Upstream | A `ToolError` with a `reason`, such as `invalid_arguments` or `unknown_tool` | Correct the arguments, or search for the tool again |
| The tool or its Upstream fails | A result with `is_error` set, and a `reason` and a `completion` in its metadata | Read `completion` before you call the tool again |

This snippet makes one call that works and two that the Gateway refuses:

```python
from redis_iris import ContextGateway
from redis_iris.errors import ConfigurationError, ToolError

gateway = ContextGateway.from_env()

calls = [
    ("shop__count_order", {"function": "count"}),
    ("shop__list_order", {"sort_by": "color"}),
    ("shop__no_such_tool", {}),
]
for name, arguments in calls:
    try:
        result = gateway.call(name, arguments)
    except ConfigurationError as error:
        print(name, "-> check the endpoint and the key:", error)
    except ToolError as error:
        print(name, "-> not called:", error.reason)
    else:
        if result.is_error:
            failure = result.meta.get("com.redis.context-gateway/failure", {})
            print(name, "-> failed:", failure.get("reason"), failure.get("completion"))
        else:
            print(name, "->", result.data)
```

```text
shop__count_order -> {'function': 'count', 'value': 20}
shop__list_order -> not called: invalid_arguments
shop__no_such_tool -> not called: unknown_tool
```

`call` takes the arguments as keyword arguments or as one dictionary. Act on `reason`, which is a fixed value, rather than on the message, which can change between releases.

When a tool fails, `completion` tells your agent whether the call reached the Upstream: `not_dispatched` means it didn't, `dispatched` means the tool ran, and `unknown` means it might have. A tool of a Context Surface only reads, so your agent can repeat it. For a tool of an MCP server that changes data, read the state at the source before you call again. [MCP failures and safe retries](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/limits/#tool-call-failures) lists every reason, and [Python client error handling](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/limits/#python-client-errors) describes the exceptions.

</details>

## Try full mode

This section switches the Gateway to full mode, so you can compare what your agent receives in each mode. In full mode, your agent gets the definition of every tool when it lists the tools. You can change a Gateway's tool exposure mode at any time, and your agent sees the change the next time it lists the tools. The command that changes a Gateway signs in with your Redis Cloud keys, so it's wrapped in parentheses, like the commands in [Check the Gateway](#check-the-gateway). Switch the Gateway to full mode:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service update "$IRIS_CONTEXT_GATEWAY_ID" --tool-exposure-mode full)
```

The command prints the Gateway's settings, with `toolExposureMode: "FULL"`.

### List every tool

<details open>
<summary>CLI</summary>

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

</details>

<details>
<summary>Python</summary>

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

</details>

### Switch back to search mode

The other tutorials of this series expect the Gateway in search mode, so switch it back:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service update "$IRIS_CONTEXT_GATEWAY_ID" --tool-exposure-mode search)
```

An agent gets the new mode the next time it lists the tools. A client that keeps the tool definitions it loaded may need to load them again. [Change a Gateway](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#change-a-gateway) covers the other settings you can update.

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

Use `--client claude-code`, `--client cursor`, or `--client adk` for those clients. For Claude Code and Cursor, `--write .mcp.json` or `--write .cursor/mcp.json` merges the entry into the client's project file. The entry reads the key from `IRIS_CONTEXT_GATEWAY_API_KEY` when the client starts, so the file holds no secret.

A client that you configure by hand needs these settings:

<!-- prettier-ignore -->
| Setting | Value |
| --- | --- |
| Transport | Streamable HTTP |
| Endpoint | The value of `IRIS_CONTEXT_GATEWAY_URL` |
| Credential | The header `Authorization: Bearer <agent-key>`, or `X-Api-Key: <agent-key>` |

[Connect a coding assistant](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#connect-a-coding-assistant) has the steps for Claude Code, Cursor, and Codex, and [Integrate with an agent](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/agent-integration/) has complete examples for the OpenAI Agents SDK, LangChain with LangGraph, and Google ADK. A deployment can also let people sign in through an identity provider in place of an agent key, as [Sign in with your identity provider](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#sign-in-with-your-identity-provider) describes.

The kit's `scripts/ask.py` shows the other way to use the tools: your app calls them and gives the model the facts. For "where is my order", the script calls `shop__filter_order` and `shop__filter_shipment` with the customer's ID, and prints one sentence from the two results.

### Call over MCP

<details open>
<summary>Python</summary>

An agent framework opens an MCP session instead of using the Redis SDK, and it calls the Gateway's own tools. This snippet does the same, so you can see the steps that `gateway.call` runs for you in search mode:

```python
import asyncio

from redis_iris import ContextGateway

TOOL_META = "com.redis.context-gateway/tool"

async def main():
    gateway = ContextGateway.from_env()
    async with gateway.client.connect() as session:
        listed = await session.list_tools()
        print([tool.name for tool in listed.tools])

        found = await session.call_tool("search_tools", {"query": "count order", "limit": 1})
        tool = found.structured_content["tools"][0]
        identity = tool["_meta"][TOOL_META]
        print(tool["name"], sorted(identity))

        result = await session.call_tool(
            "run_tool",
            {
                "tool": {"upstreamId": identity["upstreamId"], "originalName": identity["originalName"]},
                "toolArgs": {"function": "count"},
            },
        )
        print(result.is_error, result.content[0].text)

asyncio.run(main())
```

```text
['search_tools', 'run_tool']
shop__count_order ['catalogRevision', 'originalName', 'upstreamId']
False {"function":"count","value":20}
```

The session lists the two search-mode tools. `search_tools` returns the definition of the tool that fits, and the definition's metadata holds the tool's identity. `run_tool` takes two fields of that identity, `upstreamId` and `originalName`, and the tool's arguments in `toolArgs`. Copy only those two fields: `run_tool` refuses any other field, including `catalogRevision`. On a Gateway in full mode, the session calls `shop__count_order` by its name.

[Open a Python MCP session](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#connect-a-client) and [Discover and call tools](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#use-the-tools) describe the session and the sequence.

</details>

### Connection failures

The Gateway answers a request that it can't accept with an HTTP status, before any tool runs:

<!-- prettier-ignore -->
| Status | What it means | What to do |
| --- | --- | --- |
| `401` | The key is missing, wrong, or expired | Check the header and the key's expiry |
| `403` | The key has no `use` grant on this Gateway, or the Gateway is suspended | Check the key's grant |
| `404` | No Gateway is at this URL for your account | Check the whole endpoint, including the Gateway ID |
| `503` | The Gateway couldn't read its own records | Try again after a short wait |

With the SDK, a wrong key raises a `ConfigurationError`. To find out which step fails, run the `service check` command from [Check the Gateway](#check-the-gateway). [Troubleshoot the connection](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/#troubleshoot-the-connection) covers each response, and it explains how the `traceId` of a failed call helps your platform team find the request.

### Best practices

A few habits keep an agent that reads your data through a Gateway safe and cheap:

- **Set the user's ID in your app.** Every caller of the Gateway can read every record of the Surface. When a tool reads one customer's data, your app puts the signed-in customer's ID into the arguments, and checks the records that come back. Don't let the model choose it.
- **Organize Gateways around access.** A key can call every tool on its Gateway. Give agents with different needs different Gateways, and keep records that must stay apart in separate databases.
- **Keep the key on your server.** The agent's key belongs with your agent's runtime, out of browsers and prompts.
- **Write the data model for a reader.** The descriptions and the allowed values become the tool definitions, and search matches on their words.
- **Read the paging fields.** A page can hold only part of the matching records. `has_more` and `total_count` tell your agent whether it saw everything.
- **Give the model the fields it needs.** A tool returns whole records. When your app calls the tool, pass on the few fields the answer needs.
- **Treat `null` and an error differently.** `null` means no record has that ID. An error means your agent doesn't know yet, so your agent avoids answering as if the record were missing.
- **Treat a tool's output as data.** A record can hold text that reads like an instruction. Your agent reads that text as data and never follows it.
- **Read the state before you repeat a change.** When a command that changes a Gateway times out, show the Gateway or the Upstream before you run the command again, because the change may have gone through. [Retry uncertain operations](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/limits/#retry-uncertain-operations) has the steps.

## Clean up

You can delete what this tutorial created with one command, or one step at a time. Both ways delete only the Gateway, its Context Surface, its key, and the shop's records, and they leave every other service and key in your account as it is. You can't undo a delete.

### Delete the Gateway and its data

One command deletes what the setup created for Context Gateway:

```bash
python scripts/seed/setup.py delete gateway data
```

The command lists what it will delete, and it deletes nothing until you type `yes`:

```text
delete: this deletes what the setup created:
  Context Gateway <gateway-id>, with its keys and its values in .env
  the records of data/shop-data.json in your database
delete: a delete can't be undone. Type yes to continue:
```

The command revokes the Gateway's key, deletes the Context Surface, deletes the Gateway, and removes the Gateway's values from `.env`. Then it deletes the shop's records from your database: exactly the keys that are in `data/shop-data.json`. To keep the records, leave `data` out of the command. The command prints every `iris` command before it runs it, and it ends with this line:

```text
delete: done. Your database, your Redis Cloud keys, and Lens are left as they are.
```

Then continue at [Delete console resources](#delete-console-resources).

### Delete one step at a time

In these steps, you do the same clean-up with one command for each thing, so you can see each `iris` command or use it in your own project. Do the steps in this order. The steps that delete the Surface, the Gateway, and the key use the CLI, because those deletes need your Redis Cloud keys, and your code holds only the agent's key.

#### Delete the Context Surface

Delete the Context Surface before the Gateway, because Redis Cloud refuses to delete a Gateway that still has Upstreams. The command asks you to confirm:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway upstream delete shop)
```

When you delete the Surface, Iris drops the search indexes that the Surface created in your database, and it keeps your records.

If the delete stops partway, run the same command again with the Upstream's ID in place of `shop`. If the delete fails because the indexes can't be dropped, [If index cleanup fails](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/#if-index-cleanup-fails) explains the option that removes the Surface and leaves the indexes.

#### Delete the Gateway

The command asks you to confirm:

```bash
(set -a; source .env.cloud; source .env; set +a; iris context-gateway service delete "$IRIS_CONTEXT_GATEWAY_ID")
```

To see what the delete would do before you run it, add `--dry-run` to the command. The dry run warns you when the Gateway still has an Upstream. [Delete an Upstream or Gateway](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/#delete-an-upstream-or-a-gateway) covers both deletes, and the console has the same actions under each resource's [Danger zone](https://redis.io/docs/latest/operate/iris/context-gateway/manage-gateway/#delete-a-gateway).

#### Delete the key

When you delete a Gateway, Iris keeps its API key. List the Gateway's keys:

```bash
(set -a; source .env.cloud; source .env; set +a; iris identity keys list --resource-id "$IRIS_CONTEXT_GATEWAY_ID")
```

Delete each listed key by its `KEY ID`:

```bash
(set -a; source .env.cloud; set +a; iris identity keys revoke <key-id>)
```

A revoked key can keep working for a few minutes. You can also delete the key in **Access & Identity** under **Redis Iris** in the console.

#### Delete the sample records

The shop's records are keys in your own database, so this step needs only the database's URL. Run either section.

<details open>
<summary>CLI</summary>

The kit's setup script deletes exactly the keys that are in `data/shop-data.json`. It lists what it will delete, and it deletes nothing until you type `yes`:

```bash
python scripts/seed/setup.py delete data
```

</details>

<details>
<summary>Python</summary>

The snippet deletes every key whose name starts with `shop:`. Use it only when no other data in your database has that prefix:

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

</details>

#### Clean the environment file

The setup script skips a service whose values are in `.env`. Remove the Gateway's values, so a later setup creates a Gateway again:

```bash
python scripts/seed/setup.py unset gateway
```

### Delete console resources

The last items are in the Redis Cloud console. Delete each one only if you created it for this tutorial, and keep both if you continue with another tutorial of this series:

- **The database:** delete it in the console. Redis Cloud deletes everything stored in the database, so keep a database that holds other data.
- **The API user key:** delete it on the [**API Keys** tab](https://cloud.redis.io/#/access-management/api-keys) of **Access Management**. Keep the key if another tool signs in with it.

The kit's folder on your computer still holds `.env.cloud` with your two Redis Cloud keys, and `.env` with your database's URL and its password. Delete the folder, or those two files, when you no longer need them.

## Next steps

### Product documentation

Each page of the [Context Gateway documentation](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/) goes deeper into one part of this tutorial, with examples in Python, TypeScript, the CLI, and cURL:

<!-- prettier-ignore -->
| Page | What it covers |
| --- | --- |
| [<u>Context Gateway</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/) | What Context Gateway is, and where to start |
| [<u>Concepts</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/) | Gateways, Upstreams, tool names and catalogs, access, tool discovery, caching, and compression |
| [<u>Quickstart</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/quickstart/) | Finding and calling a first tool in search mode and in full mode |
| [<u>Manage Gateways and Upstreams</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-gateways/) | MCP servers and their credentials, caching, compression, tool policies, refreshes, and deletes |
| [<u>Manage Context Surfaces</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/manage-context-surfaces/) | Source databases, data models, generated tools, indexing, updates, and refreshes |
| [<u>Connect with MCP</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/) | Connection settings, coding assistants, sign-in, stored results, and troubleshooting |
| [<u>Integrate with an agent</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/agent-integration/) | Complete agents with the OpenAI Agents SDK, LangChain with LangGraph, and Google ADK |
| [<u>MCP API Reference</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/api-reference/) | `search_tools`, `run_tool`, the handle tools, and the metadata keys |
| [<u>Limits and errors</u>](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/limits/) | Limits, failure reasons, and which calls are safe to repeat |
| [<u>Create a Context Gateway</u>](https://redis.io/docs/latest/operate/iris/context-gateway/create-gateway/) | Creating a Gateway, an MCP server Upstream, and a Context Surface in the Redis Cloud console |
| [<u>View and manage a Context Gateway</u>](https://redis.io/docs/latest/operate/iris/context-gateway/manage-gateway/) | Changing a Gateway, its Upstreams, and its tool policies in the Redis Cloud console |
| [<u>Self-managed Context Gateway</u>](https://redis.io/docs/latest/operate/iris/context-gateway/self-managed/) | Running Context Gateway on your own Kubernetes cluster |

### More tutorials

- [Getting Started with Redis Iris Agent Playbooks](https://redis.io/tutorials/getting-started-with-redis-iris-agent-playbooks/), the capability that holds the shop's approved answers and procedures
- [Getting Started with Redis Iris Agent Memory](https://redis.io/tutorials/getting-started-with-redis-iris-agent-memory/), the capability that remembers each shopper across conversations
- [Getting Started with Redis Iris Intent Router](https://redis.io/tutorials/getting-started-with-redis-iris-intent-router/), the capability that decides what a shopper's message is about
- [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
