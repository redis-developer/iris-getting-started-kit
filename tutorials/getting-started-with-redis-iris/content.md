# Getting Started with Redis Iris

> **TL;DR:** Redis Iris is the real-time context engine for AI agents. Redis Iris offers six capabilities you can use together or on their own: Intent Router, Agent Playbooks, Agent Memory, Context Gateway, Lens, and Agent Mesh. This tutorial explains what each capability is for and how one request uses them. The tutorial also shows you how to install and connect the `iris` CLI, create the services for a sample online shop, load the shop's data, and send a request through them.

> **Sample kit:** This tutorial comes with a GitHub repository, the [Redis Iris getting-started kit](https://github.com/redis-developer/iris-getting-started-kit). The kit holds the sample shop's data, the script that creates the services, and instructions for coding agents.

You can run every step yourself, or let a coding agent run the steps with you. To use an agent, clone the kit and open its folder in an agent such as Claude Code, Codex, or Cursor:

```bash
git clone https://github.com/redis-developer/iris-getting-started-kit.git
```

Then ask the agent for what you need:

<!-- prettier-ignore -->
| You want to | Ask the agent |
| --- | --- |
| Set up Redis Iris | Get started with Redis Iris. Follow AGENTS.md. |
| Understand a capability | What does Agent Memory do, and when should I use it? |
| See an example, once the services exist | Show me an Intent Router example in Python. |

The agent asks one question at a time, shows each command before it runs, and answers from the summaries and tutorials in the kit. [Use a coding agent](#use-a-coding-agent) describes each stage and which secrets you supply.

## Overview

Agents in production often start without history, fill prompts with redundant context, and rebuild answers they've already produced. Redis Iris gives agents the right context at the right time: relevant memory, governed data access, and reusable answers and procedures.

This tutorial is the first of a series. You learn what Redis Iris is and which problem each capability solves. Then you set up what every capability starts from: a Redis Cloud database and the `iris` command-line interface (CLI) connected to your account. You can stop there and continue with one capability, or create all the services, load the sample data, and send a request through them.

The examples use one set of sample ecommerce data: a small online clothing shop with products, customers, orders, and shipments. The shop has a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. A sample kit holds the shop's data and the commands that create the services behind that assistant, so every command in the series returns real records.

## Capabilities

An agent without a context layer gets its context the expensive way. That agent asks a model to choose a route, generates answers that already exist, and replays whole conversations. Each Redis Iris capability takes one of those problems away. This table says what each capability does and which problem it solves. The problems follow [How Redis Iris works](https://redis.io/docs/latest/develop/ai/context-engine/concepts/):

<!-- prettier-ignore -->
| Capability | What it does | The problem it solves |
| --- | --- | --- |
| [<u>Intent Router</u>](https://redis.io/intent-router/) | Intent Router matches the meaning of a request to an intent you define and returns that intent's target, such as an approved answer, a procedure, a tool, or a person. Your app reads the target and sends the request there. | Your agent asks a model which agent or tool should handle each message. With Intent Router, your agent matches the message to an intent you defined and gets the intent's target. |
| [<u>Agent Playbooks</u>](https://redis.io/agent-playbooks/) | Agent Playbooks holds the answers and procedures you approve, so agents reuse them instead of generating new ones. An FAQ is an approved answer to a question that users ask often. A skill is a procedure that an agent follows for a task. Agents receive only the versions you publish, and they can propose new entries for a person to review. | The model generates an answer your business already wrote. With Agent Playbooks, your agent gets the published answer or procedure from a playbook. |
| [<u>Agent Memory</u>](https://redis.io/agent-memory/) | Agent Memory learns about each user from their conversations. Agent Memory keeps each conversation as short-term memory, and in the background it extracts lasting facts from the conversation as long-term memories. When a later conversation changes a fact, Agent Memory updates the memory instead of adding a second one. Agent Memory can also replace the older part of a long conversation with a summary, and write a Summary View, such as a profile of one user, from that user's long-term memories. | Your agent replays the full conversation history on every turn. With Agent Memory, your agent recalls only what's relevant, summarized or extracted once. |
| [<u>Context Gateway</u>](https://redis.io/context-gateway/) | Context Gateway gives your agent one endpoint and one key for all its tools. You connect each source of tools to a Gateway: your Model Context Protocol (MCP) servers, and Context Surfaces, which generate read-only tools from records you already keep in Redis. A Gateway can also cache a tool's results, keep a large result out of the prompt, and let your agent search for a tool instead of loading every tool's definition. | Your agent connects to every data source itself and holds a secret for each one. With Context Gateway, your agent sends one key to one endpoint and calls the tools your team registered there. |
| [<u>Lens</u>](https://redis.io/redis-lens/) | Lens records each agent turn, so you can trace an outcome back to the route, skill, FAQ, or memory that produced it, with its tokens and latency. | You guess why your agent gave a wrong answer. With Lens, you trace each turn to see what context was fetched and what entered the prompt. |
| [<u>Agent Mesh</u>](https://redis.io/agent-mesh/) | Agent Mesh keeps agent updates in Redis streams, so a client whose connection drops can reconnect and receive the events it missed. | A long agent response starts over when the client disconnects. With Agent Mesh, the client reconnects and receives the updates it missed. |

Intent Router, Agent Playbooks, Agent Memory, Context Gateway, and Lens are services you create in Redis Cloud. Agent Mesh is a library that runs in your app with your own Redis connections, so it has no service to create. Agent Mesh has its own [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-mesh/quickstart/).

### Example request

When a shopper sends a request to the shop's assistant, the request flows through Redis Iris like this:

```mermaid
graph TD
    A["Shopper request"] --> B["Intent Router: which intent is this?"]
    B -->|returns_policy| C["Agent Playbooks: a published answer"]
    B -->|order_status, search_products| D["Context Gateway: a tool over the shop's records"]
    B -->|off_topic| E["Your app: a polite redirect"]
    F["Agent Memory: what the shop knows about the shopper"] --> G["Agent reply"]
    C --> G
    D --> G
    E --> G
    G --> H["Lens records the turn"]
```

Intent Router classifies the request. Your app reads the match and sends the request to a published answer, to a tool over the shop's records, or to its own code. Agent Memory adds what the shop already knows about the shopper, and Lens records the turn.

To follow one request through the services in your browser before you create anything, try the [Redis Iris interactive demo](https://redis.io/docs/latest/develop/ai/context-engine/concepts/interactive-demo/). The demo runs without any services of your own.

## Sample data

The series uses the data of a small online clothing shop. A shopping assistant needs the same four things from it that most customer-facing agents need: records to look up, questions to route, approved answers to reuse, and a customer to remember.

The sample data is in the kit, the GitHub repository that comes with this series. You download it in [Download the sample kit](#download-the-sample-kit).

### Kit contents

The kit keeps the sample data in the `data` folder and the Python scripts in the `scripts` folder:

```text
iris-getting-started-kit/
├── data/
│   ├── shop-data.json
│   └── iris/
│       ├── context-surface.json
│       ├── order-filter.json
│       ├── intents.json
│       ├── faqs/
│       └── skills/
├── scripts/
│   ├── seed/
│   │   └── setup.py
│   ├── try_memory.py
│   └── ask.py
├── agent/
├── tutorials/
├── iris.toml
├── .env.example
├── .env.cloud.example
└── AGENTS.md
```

Each file of sample data belongs to one capability:

<!-- prettier-ignore -->
| File | What it holds | Capability that uses it |
| --- | --- | --- |
| data/shop-data.json | The shop's records: products, customers, orders, order lines, and shipments, as JSON documents | Context Gateway |
| data/iris/context-surface.json | The data model of those records. The CLI reads it to generate tools for Context Gateway. | Context Gateway |
| data/iris/order-filter.json | The arguments of one Context Gateway tool call | Context Gateway |
| data/iris/intents.json | Four intents: the kinds of request a shopper sends, each with its example phrasings and its target | Intent Router |
| data/iris/faqs/ | Six FAQs: the shop's approved answers about returns, refunds, and shipping, one JSON file each | Agent Playbooks |
| data/iris/skills/ | One skill: the shop's procedure for a late, stuck, or missing parcel, as a folder with its instructions and a supporting file | Agent Playbooks |
| scripts/try_memory.py | A short conversation in which the customer states her preferences. The script saves it to Agent Memory and recalls what the service extracted from it. | Agent Memory |

The other files create the services and call them:

<!-- prettier-ignore -->
| File | What it is |
| --- | --- |
| scripts/seed/setup.py | The script that loads the records, creates the four services, and loads the intents, the FAQs, and the skill |
| scripts/ask.py | A script that sends one shopper request through the Router, then Agent Playbooks or Context Gateway, then Agent Memory |
| agent/ | A short summary of each capability, which a coding agent explains the capability from |
| tutorials/ | A copy of this series, which a coding agent reads when you ask for more detail or an example |
| iris.toml | The CLI's profile for Redis Cloud |
| .env.cloud.example | The example for .env.cloud, the file with the two Redis Cloud keys the CLI signs in with |
| .env.example | The example for .env, the file with the connection values the scripts read |
| AGENTS.md | The guided setup that a coding agent follows |

Run every command in this series from the kit's top folder, so the paths to the scripts and the data files resolve.

### Record format

`data/shop-data.json` holds the shop's records. The setup script writes each one to your database as a JSON document, at a key that starts with `shop:`:

<!-- prettier-ignore -->
| Record | Key | Count |
| --- | --- | --- |
| Product | shop:product:&lt;productId&gt; | 120 |
| Customer | shop:customer:&lt;id&gt; | 12 |
| Order | shop:order:&lt;id&gt; | 20 |
| Order line | shop:orderitem:&lt;id&gt; | 41 |
| Shipment | shop:shipment:&lt;id&gt; | 16 |

An order looks like this:

```json
{
    "id": "ord-0003",
    "orderNumber": "SHOP-100003",
    "customerId": "cust-001",
    "status": "shipped",
    "itemCount": 3,
    "subtotal": 72.97,
    "shipping": 0,
    "total": 72.97,
    "currency": "USD",
    "shippingAddress": {
        "line1": "1200 Barton Springs Rd",
        "city": "Austin",
        "state": "TX",
        "postalCode": "78704",
        "country": "US"
    },
    "placedAt": 1793275200
}
```

The customers and the products' brand names are invented. The examples follow the first customer, Maya Patel, whose ID is `cust-001`.

### Setup script

`scripts/seed/setup.py` creates the four services and loads the sample data. After you finish [Install and set up](#install-and-set-up), one command runs the whole setup:

```bash
python scripts/seed/setup.py
```

The command loads the shop's records, creates the four services, and loads the intents, the FAQs, and the skill. The script prints every `iris` command before it runs it, so you can run the same commands for your own project. You can run the script again safely: it replaces the records and the intents, it leaves an FAQ or a skill that didn't change as it is, and it skips a service whose values are already in `.env`.

In the rest of this tutorial, you run the same setup in two parts, [Create the services](#create-the-services) and [Load the sample data](#load-the-sample-data). Each part gives one command for everything and one step for each piece, and shows each step's output. If you ran the one command, you can still run those steps, because each one can run again safely.

<details>
<summary>The steps of the setup script</summary>

Each step is one command, for when you want only part of the setup. Run without a step, the script runs all five in this order:

<!-- prettier-ignore -->
| Command | What it does | Needs |
| --- | --- | --- |
| python scripts/seed/setup.py data | Writes the records in data/shop-data.json to your database as JSON documents | Your database's connection URL in .env |
| python scripts/seed/setup.py services | Creates Agent Memory, a playbook, a Gateway with a Context Surface, and a Router with the iris CLI. The CLI creates each service's API key and writes its values to .env. | Your database's ID in .env, and two Redis Cloud keys in .env.cloud |
| python scripts/seed/setup.py intents | Defines the intents in data/iris/intents.json on the Router with the iris CLI | The Router from the services step |
| python scripts/seed/setup.py faqs | Creates the FAQs in data/iris/faqs/ on the playbook and publishes them with the iris CLI | The playbook from the services step |
| python scripts/seed/setup.py skills | Creates the skill in data/iris/skills/ on the playbook and publishes it with the iris CLI | The playbook from the services step |

To create only one service, name it in place of `services`: `memory`, `playbook`, `gateway`, or `router`.

To read the commands before anything is created, run `python scripts/seed/setup.py plan`. The `plan` command only prints each step with its `iris` commands.

</details>

## Prerequisites

- A [Redis Cloud](https://redis.io/try-free/) account. Every Iris service lives under **Redis Iris** in the console menu.
- Two Redis Cloud API keys, which the CLI signs in with: the **API account key** and an **API user key**. Both are on the [**API Keys** tab](https://cloud.redis.io/#/access-management/api-keys) of **Access Management** in the Redis Cloud console. Only an account owner can see and create these keys, so if you're a member without the owner role, ask an owner for them. The steps to copy them come later in this tutorial, in the section [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud).
- Python 3.11 or later, for the `redis-iris` SDK and the `iris` CLI. JavaScript and TypeScript use per-service `@redis-iris/*` npm packages.
- Git, to download the sample kit.

## Install and set up

Iris services store their data in a Redis Cloud database. This series uses one database for the shop's records and for every service, so create it first. Then you download the kit, install the SDK and the CLI, set up the kit's two environment files, and connect the CLI to your account.

> **Tip:** A coding agent can do the steps from here to [Load the sample data](#load-the-sample-data) for you. See [Use a coding agent](#use-a-coding-agent).

### Create a database

1. In the [Redis Cloud console](https://cloud.redis.io/), select **New database**.
2. Select **Try 30 MB for free** to create a free Redis database in the cloud. If your account already has a free database, use it, or create an Essentials database.
3. Enter the settings:

    | Setting              | Description                                       |
    | -------------------- | ------------------------------------------------- |
    | **Name**             | Name of your database.                            |
    | **Database version** | Version of your cloud database. Keep the default. |
    | **Cloud vendor**     | The cloud infrastructure provider.                |
    | **Region**           | The region that hosts your database.              |

4. Select **Create database**.
5. On the database's page, select **Connect**. The panel shows a `redis-cli -u redis://default:...` command. Select the eye icon to show the password, and copy the URL that starts with `redis://`. You add the URL to `.env` in [Set up the environment files](#set-up-the-environment-files).

### Download the sample kit

Clone the kit, and open its folder. Every command in this tutorial runs from that folder:

```bash
git clone https://github.com/redis-developer/iris-getting-started-kit.git
cd iris-getting-started-kit
```

### Install the SDK and CLI

The `redis-iris` package contains the Python SDK for every Iris service and the `iris` CLI. The kit also uses the `redis` package to write the shop's records:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install redis-iris redis
iris --version
```

On a system that has no `python3` command, use `python -m venv .venv`.

> **Tip:** If an `iris` command fails with `CERTIFICATE_VERIFY_FAILED`, your Python installation has no certificate bundle. Run `export SSL_CERT_FILE=$(python -m certifi)`, and run the command again.

Your app's code reads only `IRIS_*` environment variables, so the same code runs on Redis Cloud or a self-managed deployment. See [SDK and CLI setup](https://redis.io/docs/latest/develop/ai/context-engine/sdk-and-cli/) for profiles and other options.

### Set up the environment files

The kit reads its settings from two environment files. Create them from the kit's examples, and make them readable only by you:

```bash
cp .env.example .env
cp .env.cloud.example .env.cloud
chmod 600 .env .env.cloud
```

The two files keep two kinds of secret apart. `.env.cloud` holds the keys that can create and manage services in your whole account, and only the `iris` commands that create services read it. `.env` holds what your agent needs to call the services, and the kit's scripts and your own app read it.

The setup needs four values from you. The rest is already in the example files, or the CLI writes it for you. Each example file marks the two parts with a comment line.

#### Your values

- `REDIS_URL`, in `.env`: your database's URL, from the database's **Connect** panel. The setup script uses it to load the shop's records.
- `REDIS_CLOUD_API_KEY`, in `.env.cloud`: the API account key, from the **API Keys** tab of the console.
- `REDIS_CLOUD_API_SECRET`, in `.env.cloud`: an API user key, from the same tab. The CLI signs in with these two keys.
- `SHOP_DATABASE_ID`, in `.env`: your database's ID, from the CLI's list of databases. The setup script creates the services in that database.

Set the first value now. In `.env`, set `REDIS_URL` to the URL you copied from the database's **Connect** panel:

```bash
REDIS_URL='redis://default:<password>@<public-endpoint>:<port>'
```

You set the two keys and the database ID in the next step, [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud).

#### Generated values

You don't type any of these values:

- `IRIS_CONFIG` and `IRIS_PROFILE`, in `.env.cloud`: the example file already sets both. These two values tell the CLI to manage services in Redis Cloud.
- The `IRIS_*` variables of each service, in `.env`: the service's endpoint, its ID, and its API key. The CLI writes them when it creates the service, whether you run the setup script or a coding agent runs it for you. [Create the services](#create-the-services) lists them.

In your own project, without the kit, add `--write-env .env` to a `service create` command, and the CLI writes that service's values to the file in the same way.

### Connect the CLI to Redis Cloud

The CLI signs in to Redis Cloud with a pair of API keys from the console:

1. Sign in to the Redis Cloud console as an account owner, and open the [**API Keys** tab](https://cloud.redis.io/#/access-management/api-keys) of **Access Management**. In the console menu, the page is **API Keys & Team**.
2. Next to **API account key**, select **Copy**. This key identifies your account. If the tab shows **Enable API** instead, select it first.
3. Next to **API user keys**, select the **+** button. Enter a key name of 10 to 50 letters, numbers, hyphens, or underscores, select the user the key acts as, and select **Create**.
4. Copy the key from the dialog before you close it, because the console shows it only once.
5. In `.env.cloud`, replace the two placeholders with your keys:

    ```bash
    REDIS_CLOUD_API_KEY='<api-account-key>'
    REDIS_CLOUD_API_SECRET='<api-user-key>'
    ```

[Manage API keys](https://redis.io/docs/latest/operate/rc/api/get-started/manage-api-keys/) describes the tab in full.

The other two lines of `.env.cloud` are already set. `IRIS_CONFIG` points at the kit's `iris.toml`, and `IRIS_PROFILE` names its `cloud` profile. The profile tells the CLI to manage services in Redis Cloud, and it holds no secret:

```toml
[profiles.cloud]
kind = "cloud"
```

> **Warning:** An API user key works for your whole Redis Cloud account, including through the [Redis Cloud API](https://redis.io/docs/latest/operate/rc/api/), and it doesn't expire. Create it for a user with the least-privileged role that can manage Iris services, keep `.env.cloud` out of source control, and delete the key on the **API Keys** tab when you no longer need it.

Check the connection by listing your account's databases:

```bash
(set -a; source .env.cloud; set +a; iris agent-memory databases list)
```

```text
DATABASE ID  NAME                  ELIGIBLE  READY  PLAN  UNMET
14826749     iris-getting-started  yes       yes    paid
```

The parentheses run the command in a subshell, so the two keys don't stay in your terminal session. `python scripts/seed/setup.py databases` runs the same command for you. The table has one row for each database, with its `DATABASE ID`, whether it's `ELIGIBLE` and `READY` for Agent Memory, and under `UNMET` any requirement it doesn't meet. A playbook also needs JSON and Search in the database, and a Router needs Search. A database you create with the steps above has both.

If the command fails, [Set up the CLI for Redis Cloud](https://redis.io/docs/latest/operate/iris/cloud-cli/) lists each error with its cause and its fix.

Copy the `DATABASE ID` of the database you created to `.env`:

```bash
SHOP_DATABASE_ID='<database-id>'
```

All four of your values are now set. To confirm, run the kit's check. The check prints the name of each value and keeps the value itself hidden:

```bash
python scripts/seed/setup.py check
```

```text
check: the iris CLI is on your PATH
check: values you set
  .env.cloud  REDIS_CLOUD_API_KEY      set
  .env.cloud  REDIS_CLOUD_API_SECRET   set
  .env        REDIS_URL                set
  .env        SHOP_DATABASE_ID         set
check: services, named shop-agent-memory, shop-playbook, shop-gateway, shop-router
  Agent Memory     not created yet (missing IRIS_AGENT_MEMORY_URL, IRIS_AGENT_MEMORY_STORE_ID, IRIS_AGENT_MEMORY_API_KEY)
  Agent Playbooks  not created yet (missing IRIS_AGENT_PLAYBOOKS_URL, IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID, IRIS_AGENT_PLAYBOOKS_API_KEY, IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY)
  Context Gateway  not created yet (missing IRIS_CONTEXT_GATEWAY_URL, IRIS_CONTEXT_GATEWAY_ID, IRIS_CONTEXT_GATEWAY_API_KEY)
  Intent Router    not created yet (missing IRIS_INTENT_ROUTER_URL, IRIS_INTENT_ROUTER_ID, IRIS_INTENT_ROUTER_API_KEY)
check: ready for `python scripts/seed/setup.py`.
```

The four values you set show `set`. Each service shows `not created yet`, because you create the services in the next section.

## Create the services

Your setup is now ready for any capability. You create the four services that the CLI manages in one of two ways:

- **A coding agent.** Your agent follows the kit's `AGENTS.md` and runs the setup with you, one question at a time. See [Use a coding agent](#use-a-coding-agent).
- **The setup script.** You run the kit's script yourself, with one command for all four services or one command for each service. See [Use the setup script](#use-the-setup-script).

Both ways run the same `iris` commands, and both end with the same values in `.env`. Your app reads these values to call each service:

- Agent Memory: `IRIS_AGENT_MEMORY_URL`, `IRIS_AGENT_MEMORY_STORE_ID`, `IRIS_AGENT_MEMORY_API_KEY`
- Agent Playbooks: `IRIS_AGENT_PLAYBOOKS_URL`, `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID`, `IRIS_AGENT_PLAYBOOKS_API_KEY`, `IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY`
- Context Gateway: `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID`, `IRIS_CONTEXT_GATEWAY_API_KEY`
- Intent Router: `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID`, `IRIS_INTENT_ROUTER_API_KEY`

In this tutorial, you create the services with the settings the sample shop needs and skip the details of each command's options. To see a command's options, run it with `--help`. Each capability's documentation explains the concepts behind them.

Lens is the exception: you create it in the Redis Cloud console.

### Use a coding agent

The kit is written mainly for coding agents. Its `AGENTS.md` file holds a guided setup that the agent follows as a conversation, from installing the CLI to showing you examples. Open the kit's folder in your agent, such as Claude Code, Codex, or Cursor, and ask:

```text
Get started with Redis Iris. Follow AGENTS.md.
```

The agent asks one question at a time, and it shows every `iris` command before anything is created. The agent gets one service answering first: Agent Playbooks needs only your Redis Cloud keys and a database, so you see Redis Iris answer a shopper's question about five minutes in. Then you choose whether to add the other three. You type the two Redis Cloud keys into `.env.cloud`, and your database's URL into `.env` when you add the other services. You confirm each plan once, and the agent does the rest. If you already did part of the setup yourself, the agent checks what's set and continues from the first thing that's missing.

<details>
<summary>The stages of the guided setup</summary>

<!-- prettier-ignore -->
| Stage | What the agent does | What you do |
| --- | --- | --- |
| Welcome | Asks what you want, installs redis-iris in a virtual environment, creates .env and .env.cloud from the examples, and reports what's missing | Choose the sample shop, your own app, or reading first |
| Redis Cloud keys | Checks for your two Redis Cloud keys, and shows the steps to get them when you have none | Type the two keys into .env.cloud |
| Database | Lists your databases with python scripts/seed/setup.py databases, or shows the steps to create one | Choose one |
| First result | Shows the plan for Agent Playbooks and its six FAQs, creates them, and asks the playbook a shopper's question | Confirm once |
| Add the other services | Asks for the database URL, shows the plan for the other three services with python scripts/seed/setup.py plan, and runs it with a one-line report per step | Type the URL into .env, and confirm once |
| Check | Sends one request to each service, and one through all of them | Nothing |
| Explain and show | Explains a capability from its summary in the agent folder, runs an example in the CLI or in Python, or cleans up | Choose what to see next |

</details>

`AGENTS.md` has the agent create services only through the kit's `scripts/seed/setup.py`, and you supply the secrets. You still create the database yourself, and you get the two keys from the console as [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud) describes. `python scripts/seed/setup.py check` tells the agent which values are set, and the command keeps every value hidden. When the agent has finished, you can continue at [Test the services](#test-the-services), or ask the agent to show you each service.

An agent that runs in a sandbox needs network access to `pypi.org` and `files.pythonhosted.org` for the install, to `cloud.redis.io` to create the services, and to your database and your Iris endpoints.

> **Warning:** `AGENTS.md` tells the agent never to open `.env` or `.env.cloud` and never to ask you to paste a key into the chat. That rule is an instruction rather than a restriction, because an agent that can run commands in a folder can also read the files in it. Use this path only with an agent that you trust with your Redis Cloud account.

### Use the setup script

`scripts/seed/setup.py` creates the services with the `iris` CLI, and it prints each `iris` command before it runs it. You can create all four services with one command, or one service at a time.

The services are named `shop-agent-memory`, `shop-playbook`, `shop-gateway`, and `shop-router`. If your account already has services with these names, set `SHOP_NAME_PREFIX` in `.env` to another first word than `shop` before you create them.

#### Create all the services

One command creates the four services:

```bash
python scripts/seed/setup.py services
```

For each service, the CLI prints the new ID and confirms that it wrote the key to `.env`. The CLI never prints the key itself:

```text
$ iris agent-memory service create --name shop-agent-memory --database-id 14826749 --summarize --summarize-after 6 --keep-recent 2 --extraction-cadence 60s --write-env .env
created store shop-agent-memory: st_5a7e711066e64b1abefc8fbf425a4737
note: IRIS_AGENT_MEMORY_API_KEY written to .env; keys are shown once and never printed
```

Agent Memory, the playbook, and the Gateway are ready in a few seconds. The Router takes a few minutes to become ready, and the script waits for it. The step ends with this line:

```text
services: the four services are ready, and their values are in .env
```

The services also appear under **Redis Iris** in the console, where you can open each one to see its configuration and its data.

#### Create one service at a time

Each service also has its own step, for when you need only some of the services. The `services` step runs these four steps in this order:

1. `python scripts/seed/setup.py memory` runs `iris agent-memory service create`. The step creates the Agent Memory service `shop-agent-memory` and its key.
2. `python scripts/seed/setup.py playbook` runs `iris agent-playbooks service create` and `iris agent-playbooks service key`. The step creates the playbook `shop-playbook` with its agent key, and a second key that can write and publish FAQs and skills.
3. `python scripts/seed/setup.py gateway` runs `iris context-gateway service create` and `iris context-gateway upstream add`. The step creates the Gateway `shop-gateway` with its key, and the Context Surface `Shop records`, which generates tools from the shop's data.
4. `python scripts/seed/setup.py router` runs `iris intent-router service create`. The step creates the Router `shop-router` with its key, and it waits until the Router is ready.

You can mix the two. The `services` step skips a service whose values are already in `.env`, so you can create one service yourself and let the step create the rest.

To read a step's full `iris` commands before anything is created, put `plan` in front of the step, such as `python scripts/seed/setup.py plan router`.

### Database requirements

The setup script creates every service in the database that `SHOP_DATABASE_ID` names. In your own project, each capability takes its database in its own way:

- **Agent Memory, Agent Playbooks, and Intent Router** each need a database. Pass its ID with `--database-id`. For Agent Memory, `--database-id free` creates your account's free database first.
- **Context Gateway** needs a database only for a Context Surface. Pass the ID of the database that holds your records with `--surface-database-id`. A Gateway that serves only MCP servers works without a database.
- **Lens** needs a Records database and a Content database, which you select in the console. You can select the same database for both.

### API keys

This series uses two kinds of key, and they do different jobs:

- **The Redis Cloud API account key and user key**, in `.env.cloud`, create, change, and delete services and their keys in the account. You or your deployment scripts use them.
- **A service's API key**, in `.env`, calls one service, with only the actions the key was granted. Your agent uses it.

When a `service create` command has `--write-env .env`, the CLI creates the service, creates one API key for it, and writes the endpoint, the ID, and the key to `.env`. The CLI never prints a key. These are the keys the setup script created:

<!-- prettier-ignore -->
| Service | Key name | Actions | Variable |
| --- | --- | --- | --- |
| Agent Memory | shop-agent-memory-agent | read, write | IRIS_AGENT_MEMORY_API_KEY |
| Agent Playbooks | shop-playbook-agent | read, propose | IRIS_AGENT_PLAYBOOKS_API_KEY |
| Agent Playbooks | shop-playbook-content | read, write, publish | IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY |
| Context Gateway | shop-gateway-agent | use | IRIS_CONTEXT_GATEWAY_API_KEY |
| Intent Router | &lt;router-id&gt;-full | full | IRIS_INTENT_ROUTER_API_KEY |

A key works on one service only, so an agent that uses four services holds four keys. Each key expires after a set period, and you choose a different period with `--expires`. To see when a service's keys expire, run `iris identity keys list --resource-id <service-id>` with your Redis Cloud keys loaded. To create another key for a service, use its `service key` command, such as `iris agent-memory service key <store-id> --write .env`.

You manage all keys in one place, **Access & Identity** under **Redis Iris** in the console. There you can change a key's actions without changing the key itself, and rotate or delete a key.

> **Warning:** The CLI writes a key once, and Redis Cloud can't show the key again. Keep your `.env` file out of source control. If you lose a key, create a new one and delete the old one.

## Load the sample data

The services exist, but they hold nothing yet. Each one needs its part of the sample data before it can answer. In this section, you only load the data. Each capability's documentation explains how to write your own.

You can load all the sample data with two commands, or one part at a time.

### Load all the sample data

Two commands load every part:

```bash
python scripts/seed/setup.py data intents faqs skills
python scripts/try_memory.py save
```

The first command runs four steps of the setup script in this order. The command writes the shop's records to your database, defines the intents on the Router, and creates and publishes the FAQs and the skill on the playbook. You can run the command again safely. The second command saves a sample conversation in Agent Memory.

Each step prints what it loaded. [Load one part at a time](#load-one-part-at-a-time) shows each step's output and explains what it loaded.

### Load one part at a time

Each part belongs to one service. If you created only some of the services, load only their parts.

#### Load the shop's records

Context Gateway reads the shop's records from your database. The setup script writes them there with the `REDIS_URL` you set in `.env`:

```bash
python scripts/seed/setup.py data
```

```text
data: wrote 209 records (120 product, 12 customer, 20 order, 41 orderitem, 16 shipment)
```

The count confirms that your database holds the records that Context Gateway's tools read.

#### Load the intents

Define the shop's intents on the Router:

```bash
python scripts/seed/setup.py intents
```

```text
$ iris intent-router intents add --file data/iris/intents.json
added 4 intents
search_products
order_status
returns_policy
off_topic
intents: defined the intents in data/iris/intents.json
```

Each intent is one kind of request a shopper sends, with example phrasings and a target that says where the request should go.

#### Load the FAQs

Create the shop's FAQs on the playbook, and publish them:

```bash
python scripts/seed/setup.py faqs
```

```text
$ iris agent-playbooks faqs sync data/iris/faqs --publish all
STATUS   ACTION   ENTRY KEY        VERSION  DETAIL
-------  -------  ---------------  -------  ------
APPLIED  CREATE   cancel-order     1
APPLIED  PUBLISH  cancel-order     1
APPLIED  CREATE   delivery-times   1
APPLIED  PUBLISH  delivery-times   1
APPLIED  CREATE   exchanges        1
APPLIED  PUBLISH  exchanges        1
APPLIED  CREATE   payment-methods  1
APPLIED  PUBLISH  payment-methods  1
APPLIED  CREATE   refund-timing    1
APPLIED  PUBLISH  refund-timing    1
APPLIED  CREATE   returns-policy   1
APPLIED  PUBLISH  returns-policy   1
faqs: created and published the FAQs in data/iris/faqs/
```

The step creates each FAQ at version 1 and then publishes that version. An agent receives only published versions. When you run the step again, the rows show `NOOP`, because nothing changed.

#### Load the skill

An FAQ is an approved answer. A skill is an approved procedure: a folder with instructions and supporting files that an agent loads for a task. Create the shop's skill for a late, stuck, or missing parcel, and publish it:

```bash
python scripts/seed/setup.py skills
```

```text
$ iris agent-playbooks skills sync data/iris/skills --publish all
STATUS   ACTION   ENTRY KEY                VERSION  DETAIL
-------  -------  -----------------------  -------  ------
APPLIED  CREATE   delivery-issue-handling  1
APPLIED  PUBLISH  delivery-issue-handling  1
skills: created and published the Skills in data/iris/skills/
```

The playbook now serves six FAQs and one skill. This step only loads them.

#### Save a sample conversation

Agent Memory starts empty, so save a short conversation with the shop's first customer, Maya Patel:

```bash
python scripts/try_memory.py save
```

```text
saved session shop-chat-001 for cust-001:
  user: I am looking for running shoes. I wear a size 8 and I prefer neutral colors such as gray and navy.
  assistant: Noted. I will show running shoes in size 8, in gray and navy first.
  user: Please always ship to my Austin address, and never suggest leather products.
```

Agent Memory keeps the conversation as a session, and extracts long-term memories from it in the background. The [Agent Memory interactive demo](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/interactive-demo/) shows both kinds of memory change during a conversation.

## Test the services

You've created the services and loaded their data. The checks in this section confirm two things for each service: your app can reach it with the key in `.env`, and it returns the sample data. These checks are connection tests. To learn what a capability can do and how to use it in your app, follow its page in the [product documentation](#product-documentation).

You can test all the services with one script, or one service at a time.

### Test all the services

The kit's `scripts/ask.py` plays the part of your app for one request. The script asks the Router for the intent, reads the target, calls Agent Playbooks or Context Gateway, and recalls what Agent Memory knows about Maya. The script calls no model, so you see each service's answer as it is. Two requests reach all four services.

The first request goes to the Router, Agent Playbooks, and Agent Memory:

```bash
python scripts/ask.py "how long do refunds take"
```

```text
request: how long do refunds take

1. Intent Router: returns_policy, score 0.72, closest example "how do refunds work"
   target: tool shop_policy

2. Agent Playbooks:
  Refunds are issued within 5 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including "received" and "refunded", in your Orders tab.
  (FAQ refund-timing, version 1, score 0.81)

3. Agent Memory:
  What we know:
  - (cust-001) Assistant noted on December 10, 2026 that running shoes in size 8 and in gray or navy would be shown first.
  - (cust-001) User wants all orders shipped to User's Austin address.
  - (cust-001) User does not want leather products suggested.
  - (cust-001) User wears size 8 running shoes.
  - (cust-001) User prefers neutral-colored running shoes, especially gray and navy.
```

If step 3 shows no memories, Agent Memory is still extracting them from the conversation you saved. Wait a moment, and run the command again.

The second request is about an order, so it takes the other branch, to Context Gateway:

```bash
python scripts/ask.py "where is my order"
```

```text
request: where is my order

1. Intent Router: order_status, score 1.00, closest example "where is my order"
   target: tool order_status

2. Context Gateway:
  Order SHOP-100004 is processing (1 item(s), 9.98 USD). No parcel has been created for it yet.
```

The script then prints the same memories as before.

When both requests print an answer at each step, all four services work. If a step fails, [Test one service at a time](#test-one-service-at-a-time) checks that service by itself.

Try the other routes too:

- `show me running shoes under 80 dollars` matches `search_products`. The script filters the products with `shop__filter_product`.
- `tell me a joke` matches `off_topic`. The script answers with a redirect and calls no other service.
- `what's the weather in Paris` matches no intent. A real app hands the request to the model.

The script shows the pattern your agent follows. Read the target in your app, call the service that owns the answer, and then give the model the approved answer or the records together with the recalled memories. In a real agent, the model writes the reply and chooses the tool's arguments.

> **Tip:** Using a coding agent? Run `npx skills add redis/agent-skills`, and then ask the agent, for example, "Add Redis Agent Memory to this app." The agent can create the service with the same `iris` commands, because the CLI needs only the two keys in `.env.cloud`.

### Test one service at a time

Each check tests one service by itself. Use these checks when you created only some of the services, or when a step of `scripts/ask.py` fails.

Each check has a CLI section and a Python section that test the same thing, so run either one. The CLI section is open. Load `.env` into your shell, so the `iris` CLI and the Python snippets read each service's endpoint, ID, and key:

```bash
set -a; source .env; set +a
```

To run a Python snippet from this tutorial, copy it into a new file in the kit's top folder, such as `snippet.py`, and run the file in the same terminal with `python snippet.py`.

#### Test Intent Router

<details open>
<summary>CLI</summary>

Check that the Router is ready:

```bash
iris intent-router health
```

```text
ok
ok   router
ok   embedder
ok   store
ok   index
```

Every line is `ok`, so the Router is ready, its embedding model answers, and its store and search index exist. Now match a request:

```bash
iris intent-router match "where is my order"
```

```text
SCORE  INTENT        TARGET             EXAMPLE
1.00   order_status  tool:order_status  where is my order
```

The Router matched the request to the `order_status` intent and returned its target, so the intents are loaded. The score is 1.00 because the request is one of the intent's examples.

</details>

<details>
<summary>Python</summary>

The SDK makes the same two calls. `health().ok` is `True` when every check passes, and `match` returns the best intent with its target:

```python
from redis_iris.intent_router import IntentRouter

router = IntentRouter.from_env()
print(router.health().ok)

best = router.match("where is my order").best
print(best.name, round(best.score, 2), best.target.type, best.target.ref)
```

```text
True
order_status 1.0 tool order_status
```

</details>

#### Test Agent Playbooks

<details open>
<summary>CLI</summary>

Check that the playbook is ready:

```bash
iris agent-playbooks health
```

```text
status: READY
metadataRedis: READY
contentRedis: READY
inference: READY
license: READY
```

Then ask the playbook a question in words the FAQ doesn't use:

```bash
iris agent-playbooks discover "how long until I get my money back"
```

```text
ENTRY KEY      TYPE  VERSION  SCORE   PREVIEW                     CLASS
-------------  ----  -------  ------  --------------------------  ----------
refund-timing  FAQ   1        0.8255  When will I get my refund?  discovered
```

The playbook found the published FAQ about refunds by the meaning of the question, so the FAQs are loaded and published.

</details>

<details>
<summary>Python</summary>

The SDK reads the playbook's status and asks the same question. `best_faq` is the best published FAQ for the request:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()
print(playbooks.client.get_playbook_health().status.value)

faq = playbooks.discover("how long until I get my money back").best_faq
print(faq.entry_key, faq.version, round(faq.score, 2))
```

```text
READY
refund-timing 1 0.83
```

</details>

#### Test Context Gateway

<details open>
<summary>CLI</summary>

List the tools that the Gateway shows an agent:

```bash
iris context-gateway tools list
```

```text
TOOL          TITLE
search_tools
run_tool
```

The Gateway answers, and it shows the agent two tools: `search_tools` finds the tool for a task, and `run_tool` runs it. Behind them are the tools that the Context Surface generated from the shop's records. Call one of those tools to read a shipment by its ID:

```bash
iris context-gateway tools call shop__get_shipment_by_id --arg id=shp-0001
```

The result is the shipment's record as JSON, with its carrier, its tracking number, and every carrier scan from the label to the delivery. The record came from your database, so the Gateway reads the shop's records.

</details>

<details>
<summary>Python</summary>

The SDK lists the same two tools and calls the same generated tool. The result's `text` is the shipment's record as JSON:

```python
import json

from redis_iris.context_gateway import ContextGateway

gateway = ContextGateway.from_env()
print([tool.name for tool in gateway.tools()])

shipment = json.loads(gateway.call("shop__get_shipment_by_id", {"id": "shp-0001"}).text)
print(shipment["id"], shipment["status"], len(shipment["events"]), "scans")
```

```text
['search_tools', 'run_tool']
shp-0001 delivered 5 scans
```

</details>

#### Test Agent Memory

<details open>
<summary>CLI</summary>

Check that the service is healthy:

```bash
iris agent-memory health
```

```text
status: HEALTHY
background_jobs: HEALTHY
long_term_memory: HEALTHY
session_memory: HEALTHY
source_link: HEALTHY
store_db: HEALTHY
```

Then ask what the shop knows about Maya. After you save a conversation, the service extracts its memories in the background, so run the command again if it returns no rows:

```bash
iris agent-memory memories search "What shoe size and colors does the shopper prefer?" --owner cust-001
```

```text
ID                                SCOPE     TOPICS  TEXT
4dfb7f6c89074f05bc15f8341897f86d  cust-001          User prefers neutral-colored running shoes, especially gray and navy.
328125d0dd3948818456d14b8e1eaab9  cust-001          Assistant noted on December 10, 2026 that running shoes in size 8 and in gray or navy would be shown first.
906318af3f194faf9c84cf9f0e5e101e  cust-001          User wears size 8 running shoes.
05d424004cbd4d22ac4020466cff913e  cust-001          User does not want leather products suggested.
09f3a90633e84b4eb44759916f3d89fc  cust-001          User wants all orders shipped to User's Austin address.
```

The memories come from the saved conversation, so the service stores sessions and extracts long-term memories. Iris writes the memories with a model, so the wording you see can differ.

</details>

<details>
<summary>Python</summary>

The SDK reads the service's status, and `recall` returns the memories that fit a question for one customer:

```python
from redis_iris.agent_memory import AgentMemory

memory = AgentMemory.from_env()
print(memory.health().status)

known = memory.recall("What shoe size and colors does the shopper prefer?", owner="cust-001")
print(known.as_prompt())
```

```text
HEALTHY
What we know:
- (cust-001) User prefers neutral-colored running shoes, especially gray and navy.
- (cust-001) Assistant noted on December 10, 2026 that running shoes in size 8 and in gray or navy would be shown first.
- (cust-001) User wears size 8 running shoes.
- (cust-001) User does not want leather products suggested.
- (cust-001) User wants all orders shipped to User's Austin address.
```

`as_prompt` formats the memories as a block your app can put in the model's prompt. The kit's `python scripts/try_memory.py recall` makes the same call and repeats it every 10 seconds until the service has extracted the memories.

</details>

## Clean up

You can delete what this tutorial created with one command, or one thing at a time. Both ways delete only the sample conversation, the four services, their keys, and the shop's records. Both ways read the services' IDs from `.env`, so they leave every other service and key in your account as it is. You can't undo a delete.

### Delete all the services and data

One command deletes what the setup created:

```bash
python scripts/seed/setup.py delete
```

The command lists what it will delete, and it deletes nothing until you type `yes`:

```text
delete: this deletes what the setup created:
  Intent Router <router-id>, with its keys and its values in .env
  Context Gateway <gateway-id>, with its keys and its values in .env
  Agent Playbooks <playbook-id>, with its keys and its values in .env
  Agent Memory <store-id>, with its keys and its values in .env
  the records of data/shop-data.json in your database
delete: a delete can't be undone. Type yes to continue:
```

For each service, the command revokes the service's keys, deletes the service, and removes its values from `.env`. The command prints every `iris` command before it runs it. Before it deletes the Agent Memory service, it deletes Maya's sessions and memories. Then it deletes the shop's records, which are exactly the keys in `data/shop-data.json`. The command ends with these lines:

```text
delete: removed 209 of the 209 records in data/shop-data.json from your database
delete: done. Your database, your Redis Cloud keys, and Lens are left as they are.
delete: the Router finishes deleting after about two minutes. Wait for that before you delete the database.
```

To delete only some parts, name them: `router`, `gateway`, `playbook`, `memory`, or `data`. For example, `python scripts/seed/setup.py delete router` deletes only the Router and its key.

Then continue at [Delete console resources](#delete-console-resources).

### Delete one thing at a time

In these steps, you do the same clean-up with one command for each thing, so you can see each `iris` command or use it in your own project. Do the steps in this order.

#### Delete the sample conversation

Delete Maya's sessions and memories from Agent Memory:

```bash
python scripts/try_memory.py forget
```

#### Delete the services

Delete the four services with the CLI. Each command asks you to confirm:

```bash
(
    set -a; source .env.cloud; source .env; set +a
    iris intent-router service delete "$IRIS_INTENT_ROUTER_ID"
    iris context-gateway upstream delete shop
    iris context-gateway service delete "$IRIS_CONTEXT_GATEWAY_ID"
    iris agent-playbooks service delete "$IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"
    iris agent-memory service delete "$IRIS_AGENT_MEMORY_STORE_ID"
)
```

The block deletes the Upstream before the Gateway, because Redis Cloud refuses to delete a Gateway that still has Upstreams. When you delete the Context Surface, Iris removes the search indexes it built and keeps the shop's records.

The Router takes a short while to finish deleting, and its name stays taken until it's gone.

#### Delete the keys

When you delete a service, Iris keeps its API keys. List the keys of the four services:

```bash
(
    set -a; source .env.cloud; source .env; set +a
    iris identity keys list --resource-id "$IRIS_INTENT_ROUTER_ID"
    iris identity keys list --resource-id "$IRIS_CONTEXT_GATEWAY_ID"
    iris identity keys list --resource-id "$IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID"
    iris identity keys list --resource-id "$IRIS_AGENT_MEMORY_STORE_ID"
)
```

Each command lists only the keys of that one service. Delete the listed keys by their `KEY ID`:

```bash
(set -a; source .env.cloud; set +a; iris identity keys revoke <key-id> <key-id>)
```

You can also delete the keys in **Access & Identity** under **Redis Iris** in the console.

#### Clean the environment file

The setup script skips a service whose values are in `.env`. Remove the values of the services you deleted, so a later setup creates the services again:

```bash
python scripts/seed/setup.py unset memory playbook gateway router
```

#### Delete the shop's records

Skip this step if you delete the database. If you keep the database, delete the 209 records that the setup wrote to it. The command deletes exactly the keys in `data/shop-data.json` and leaves every other key in your database:

```bash
python scripts/seed/setup.py delete data
```

The command asks you to type `yes`, and then prints this line:

```text
delete: removed 209 of the 209 records in data/shop-data.json from your database
```

### Delete console resources

The last items are in the Redis Cloud console. Delete each one only if you created it for this tutorial:

- **Lens:** open the Lens actions menu, and select **Delete lens instance**. The console then removes the Lens data from both databases, and you can't undo the delete.
- **The database:** first wait until the Router has finished deleting. The Router has finished when `(set -a; source .env.cloud; set +a; iris intent-router service list)` no longer lists it. Then delete the database. Redis Cloud deletes everything stored in the database, so keep a database that holds other data.
- **The API user key:** delete it on the [**API Keys** tab](https://cloud.redis.io/#/access-management/api-keys) of **Access Management**. Keep the key if another tool signs in with it.

The kit's folder on your computer still holds `.env.cloud` with your two Redis Cloud keys and `.env` with your database's URL. Delete the folder, or these two files, when you no longer need them.

## Next steps

### Product documentation

Each capability's documentation starts at one page, with its concepts, its quickstart, and its guides in the side navigation:

- [Intent Router documentation](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/)
- [Agent Playbooks documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/)
- [Context Gateway documentation](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/)
- [Agent Memory documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/)
- [Lens documentation](https://redis.io/docs/latest/develop/ai/context-engine/lens/)
- [Agent Mesh documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-mesh/)

### References

- [How Redis Iris works](https://redis.io/docs/latest/develop/ai/context-engine/concepts/)
- [Deploy and operate Redis Iris](https://redis.io/docs/latest/operate/iris/), including self-managed deployment
- [SDK and CLI setup](https://redis.io/docs/latest/develop/ai/context-engine/sdk-and-cli/)
- [Set up the CLI for Redis Cloud](https://redis.io/docs/latest/operate/iris/cloud-cli/)
- [Redis Iris product page](https://redis.io/iris/)

### More tutorials

- [Build a smarter real-time AI agent with Redis Iris](https://redis.io/tutorials/redis-iris-call-agent/)
- [Build agent memory with Redis Agent Memory and LangGraph](https://redis.io/tutorials/redis-agent-memory-with-langgraph/)
