# Getting Started with Redis Iris

> **TL;DR:** Redis Iris is the real-time context engine for AI agents. It offers six capabilities you can use together or on their own: Intent Router, Agent Playbooks, Agent Memory, Context Gateway, Lens, and Agent Mesh. This tutorial explains what each capability is for and how one request uses them. It also installs and connects the `iris` CLI, creates the services for a sample online shop, loads the shop's data, and sends a request through them.

> **Sample kit:** This tutorial comes with a GitHub repository, the [Redis Iris getting-started kit](https://github.com/redis-developer/iris-getting-started-kit). It holds the sample shop's data, the script that creates the services, and instructions for coding agents.

You can run every step yourself, or let a coding agent run the steps with you. To use an agent, clone the kit and open its folder in an agent such as Claude Code, Codex, or Cursor:

```bash
git clone https://github.com/redis-developer/iris-getting-started-kit.git
```

Then ask the agent for what you need:

| You want to                             | Ask the agent                                          |
| --------------------------------------- | ------------------------------------------------------ |
| Set up Redis Iris                       | `Get started with Redis Iris. Follow AGENTS.md.`       |
| Understand a capability                 | `What does Agent Memory do, and when should I use it?` |
| See an example, once the services exist | `Show me an Intent Router example in Python.`          |

The agent asks one question at a time, shows each command before it runs, and answers from the tutorials in the kit. [Let a coding agent run the setup](#let-a-coding-agent-run-the-setup) describes each stage and which secrets you supply.

## What Redis Iris is

Agents in production often start without history, fill prompts with redundant context, and rebuild answers they have already produced. Redis Iris gives agents the right context at the right time: relevant memory, governed data access, and reusable answers and procedures.

This tutorial is the first of a series. You learn what Redis Iris is and which problem each capability solves. Then you set up what every capability starts from: a Redis Cloud database and the `iris` command-line interface (CLI) connected to your account. You can stop there and continue with one capability, or create all the services, load the sample data, and send a request through them.

The examples use one set of sample ecommerce data: a small online clothing shop with products, customers, orders, and shipments. The shop has a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. A sample kit holds the shop's data and the commands that create the services behind that assistant, so every command in the series returns real records.

## What's in Redis Iris

An agent without a context layer gets its context the expensive way. It asks a model to choose a route, generates answers that already exist, and replays whole conversations. Each Redis Iris capability takes one of those problems away. This table says what each capability does and which problem it solves. The problems follow [How Redis Iris works](https://redis.io/docs/latest/develop/ai/context-engine/concepts/):

| Capability                                           | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                           | The problem it solves                                                                                                                                                                           |
| ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Intent Router](https://redis.io/intent-router/)     | Matches the meaning of a request to an intent you define and returns that intent's target, such as an approved answer, a procedure, a tool, or a person. Your app reads the target and sends the request there.                                                                                                                                                                                                                                                        | Your agent asks a model which agent or tool should handle each message. With Intent Router, your agent matches the message to an intent you defined and gets the intent's target.               |
| [Agent Playbooks](https://redis.io/agent-playbooks/) | Holds the answers and procedures you approve, so agents reuse them instead of generating new ones. An FAQ is an approved answer to a question that users ask often. A skill is a procedure that an agent follows for a task. Agents receive only the versions you publish, and they can propose new entries for a person to review.                                                                                                                                    | The model generates an answer your business already wrote. With Agent Playbooks, your agent gets the published answer or procedure from a playbook.                                             |
| [Agent Memory](https://redis.io/agent-memory/)       | Learns about each user from their conversations. It keeps each conversation as short-term memory, and in the background it extracts lasting facts from the conversation as long-term memories. When a later conversation changes a fact, it updates the memory instead of adding a second one. It can also replace the older part of a long conversation with a summary, and write a Summary View, such as a profile of one user, from that user's long-term memories. | Your agent replays the full conversation history on every turn. With Agent Memory, your agent recalls only what's relevant, summarized or extracted once.                                       |
| [Context Gateway](https://redis.io/context-gateway/) | Gives your agent one endpoint and one key for all its tools. You connect each source of tools to a Gateway: your Model Context Protocol (MCP) servers, and Context Surfaces, which generate read-only tools from records you already keep in Redis. A Gateway can also cache a tool's results, keep a large result out of the prompt, and let your agent search for a tool instead of loading every tool's definition.                                                 | Your agent connects to every data source itself and holds a secret for each one. With Context Gateway, your agent sends one key to one endpoint and calls the tools your team registered there. |
| [Lens](https://redis.io/redis-lens/)                 | Records each agent turn, so you can trace an outcome back to the route, skill, FAQ, or memory that produced it, with its tokens and latency.                                                                                                                                                                                                                                                                                                                           | You guess why your agent gave a wrong answer. With Lens, you trace each turn to see what context was fetched and what entered the prompt.                                                       |
| [Agent Mesh](https://redis.io/agent-mesh/)           | Keeps agent updates in Redis streams, so a client whose connection drops can reconnect and receive the events it missed.                                                                                                                                                                                                                                                                                                                                               | A long agent response starts over when the client disconnects. With Agent Mesh, the client reconnects and receives the updates it missed.                                                       |

Intent Router, Agent Playbooks, Agent Memory, Context Gateway, and Lens are services you create in Redis Cloud. Agent Mesh is a library that runs in your app with your own Redis connections, so it has no service to create. It has its own [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-mesh/quickstart/).

### How one request uses the capabilities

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

To follow one request through the services in your browser before you create anything, try the [Redis Iris interactive demo](https://redis.io/docs/latest/develop/ai/context-engine/concepts/interactive-demo/). It needs no service.

## The sample ecommerce data

The series uses the data of a small online clothing shop. A shopping assistant needs the same four things from it that most customer-facing agents need: records to look up, questions to route, approved answers to reuse, and a customer to remember.

| Sample data                    | What it is                                                                 | Capability that uses it |
| ------------------------------ | -------------------------------------------------------------------------- | ----------------------- |
| The shop's records             | Products, customers, orders, order lines, and shipments, as JSON documents | Context Gateway         |
| Intents                        | The kinds of request a shopper sends, each with example phrasings          | Intent Router           |
| Frequently asked questions     | The shop's approved answers about returns, refunds, and shipping           | Agent Playbooks         |
| A skill                        | The shop's procedure for a late, stuck, or missing parcel                  | Agent Playbooks         |
| A conversation with a customer | A short chat in which the customer states her preferences                  | Agent Memory            |

The shop's records are stored at keys that start with `shop:`:

| Record     | Key                        | Count |
| ---------- | -------------------------- | ----- |
| Product    | `shop:product:<productId>` | 120   |
| Customer   | `shop:customer:<id>`       | 12    |
| Order      | `shop:order:<id>`          | 20    |
| Order line | `shop:orderitem:<id>`      | 41    |
| Shipment   | `shop:shipment:<id>`       | 16    |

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

### What the kit holds

The kit holds these files:

| File                             | What it holds                                                                                            |
| -------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `data/shop-data.json`            | The shop's records as JSON documents                                                                     |
| `data/iris/context-surface.json` | The data model of those records. The CLI reads it to generate tools for Context Gateway.                 |
| `data/iris/intents.json`         | Four intents for Intent Router, each with its example phrasings and its target                           |
| `data/iris/faqs/`                | Six FAQs for Agent Playbooks, one JSON file each                                                         |
| `data/iris/skills/`              | One skill for Agent Playbooks: a folder with its instructions and a supporting file                      |
| `data/iris/order-filter.json`    | The arguments of one Context Gateway tool call                                                           |
| `scripts/seed/setup.py`          | Loads the records, creates the four services, and loads the intents, the FAQs, and the skill             |
| `scripts/try_memory.py`          | Saves a short conversation to Agent Memory and recalls what the service extracted from it                |
| `scripts/ask.py`                 | Sends one shopper request through the Router, then Agent Playbooks or Context Gateway, then Agent Memory |
| `iris.toml`                      | The CLI's profile for Redis Cloud                                                                        |
| `.env.cloud.example`             | The two Redis Cloud keys the CLI signs in with                                                           |
| `.env.example`                   | The connection values the scripts read                                                                   |
| `AGENTS.md`                      | The guided setup that a coding agent follows                                                             |

The `data` folder holds the shop's own records. The `data/iris` folder holds the files that the Iris services are created from or called with. The `scripts` folder holds the Python scripts: `scripts/seed/setup.py` creates the services and loads the sample data, and the other two try the services. Run every command in this series from the kit's top folder, so the paths to the scripts and the data files resolve.

### What the setup script does

`scripts/seed/setup.py` creates the services and loads the sample data, one step at a time:

| Command                                 | What it does                                                                                                                                                                  | Needs                                                                  |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `python scripts/seed/setup.py data`     | Writes the records in `data/shop-data.json` to your database as JSON documents                                                                                                | Your database's connection URL in `.env`                               |
| `python scripts/seed/setup.py services` | Creates Agent Memory, a playbook, a Gateway with a Context Surface, and a Router with the `iris` CLI. The CLI creates each service's API key and writes its values to `.env`. | Your database's ID in `.env`, and two Redis Cloud keys in `.env.cloud` |
| `python scripts/seed/setup.py intents`  | Defines the intents in `data/iris/intents.json` on the Router with the `iris` CLI                                                                                             | The Router from the `services` step                                    |
| `python scripts/seed/setup.py faqs`     | Creates the FAQs in `data/iris/faqs/` on the playbook and publishes them with the `iris` CLI                                                                                  | The playbook from the `services` step                                  |
| `python scripts/seed/setup.py skills`   | Creates the skill in `data/iris/skills/` on the playbook and publishes it with the `iris` CLI                                                                                 | The playbook from the `services` step                                  |

The script prints every `iris` command before it runs it, so you can run the same commands for your own project. To read the commands before anything is created, run `python scripts/seed/setup.py plan`. It prints each step with its `iris` commands, and it runs nothing.

Run without a step, `python scripts/seed/setup.py` runs all five in order. Every step can run again safely: it replaces the records and the intents, it leaves an FAQ or a skill that didn't change as it is, and it skips a service whose values are already in `.env`.

## Prerequisites

- A [Redis Cloud](https://redis.io/try-free/) account. Every Iris service lives under **Redis Iris** in the console menu.
- Access to the **API Keys** tab of **Access Management** in the Redis Cloud console. The CLI signs in with two keys from that tab: the **API account key** and an **API user key**.
- Python 3.11 or later, for the `redis-iris` SDK and the `iris` CLI. JavaScript and TypeScript use per-service `@redis-iris/*` npm packages.
- Git, to download the sample kit.

## Install and set up

Iris services store their data in a Redis Cloud database. This series uses one database for the shop's records and for every service, so create it first. Then you download the kit, install the SDK and the CLI, set up the kit's two environment files, and connect the CLI to your account.

> **Tip:** A coding agent can do the steps from here to [Load the sample data](#load-the-sample-data) for you. See [Let a coding agent run the setup](#let-a-coding-agent-run-the-setup).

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
5. On the database's page, select **Connect**. The panel shows a `redis-cli -u redis://default:...` command. Select the eye icon to show the password, and copy the URL that starts with `redis://`. You add it to `.env` in [Set up the environment files](#set-up-the-environment-files).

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

The table lists each variable and the step that sets it:

| File         | Variables                                       | What they hold                                                                                                      | Who sets them, and where                                                                            |
| ------------ | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `.env.cloud` | `REDIS_CLOUD_API_KEY`, `REDIS_CLOUD_API_SECRET` | The API account key and an API user key, which the CLI signs in with                                                | You, in [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud)                           |
| `.env.cloud` | `IRIS_CONFIG`, `IRIS_PROFILE`                   | The path of the kit's `iris.toml` and the name of its profile, which tell the CLI to manage services in Redis Cloud | The example file, which already sets both                                                           |
| `.env`       | `SHOP_DATABASE_ID`                              | The ID of the database that the setup script creates the services in                                                | You, in [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud)                           |
| `.env`       | `REDIS_URL`                                     | Your database's URL, which the setup script uses to load the shop's records                                         | You, in this step, below the table                                                                  |
| `.env`       | The `IRIS_*` variables of each service          | Each service's endpoint, ID, and API key                                                                            | The CLI, in [Create the services with the setup script](#create-the-services-with-the-setup-script) |

Set the first value now. In `.env`, set `REDIS_URL` to the URL you copied from the database's **Connect** panel:

```bash
REDIS_URL='redis://default:<password>@<public-endpoint>:<port>'
```

### Connect the CLI to Redis Cloud

The CLI signs in to Redis Cloud with a pair of API keys from the console:

1. In the [Redis Cloud console](https://cloud.redis.io/), select **API Keys & Team** in the menu. The **Access Management** page opens on its **API Keys** tab.
2. Copy the **API account key**, which identifies your account. If the tab shows **Enable API**, select it first.
3. Under **API user keys**, add a key. Name it, and select the user it acts as. Copy the key before you close the dialog, because the console shows it only once.
4. Add both keys to `.env.cloud`:

    ```bash
    IRIS_CONFIG=./iris.toml
    IRIS_PROFILE=cloud
    REDIS_CLOUD_API_KEY='<api-account-key>'
    REDIS_CLOUD_API_SECRET='<api-user-key>'
    ```

`IRIS_CONFIG` points at the kit's `iris.toml`. Its `cloud` profile tells the CLI to manage services in Redis Cloud, and it holds no secret:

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

The parentheses run the command in a subshell, so the two keys don't stay in your terminal session. `python scripts/seed/setup.py databases` runs the same command for you. The table has one row for each database, with its `DATABASE ID`, whether it is `ELIGIBLE` and `READY` for Agent Memory, and under `UNMET` any requirement it doesn't meet. A playbook also needs JSON and Search in the database, and a Router needs Search. A database you create with the steps above has both.

Copy the `DATABASE ID` of the database you created to `.env`:

```bash
SHOP_DATABASE_ID='<database-id>'
```

If the command fails, [Set up the CLI for Redis Cloud](https://redis.io/docs/latest/operate/iris/cloud-cli/) lists each error with its cause and its fix.

## Create the services

Your setup is now ready for any capability. You can create the four services that the CLI manages in three ways. All three run the same `iris` commands and end with the same values in `.env`:

| Way                      | What you do                                                                                                                                   | Choose it when                                             |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| One capability at a time | Run one step of the setup script, such as `python scripts/seed/setup.py router`                                                               | You need only some of the services                         |
| The setup script         | Run `python scripts/seed/setup.py services`, as [Create the services with the setup script](#create-the-services-with-the-setup-script) shows | You want all four services running in a few minutes        |
| A coding agent           | Ask your agent to follow the kit's `AGENTS.md`, as [Let a coding agent run the setup](#let-a-coding-agent-run-the-setup) shows                | You work in an agent such as Claude Code, Codex, or Cursor |

This tutorial creates the services with the settings the sample shop needs, and it doesn't walk through each command's options. To see a command's options, run it with `--help`. Each capability's documentation explains the concepts behind them.

You can mix the ways. `python scripts/seed/setup.py services` skips a service whose values are already in `.env`, so you can create one service yourself and let the script create the rest. You create Lens in the Redis Cloud console, so the script leaves it out.

### Which capabilities need a database

| Capability      | Database needed?           | How you choose the database                                                                                                      |
| --------------- | -------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Agent Memory    | Yes                        | A database ID with `--database-id`. `--database-id free` creates your account's free database first.                             |
| Agent Playbooks | Yes                        | A database ID with `--database-id`                                                                                               |
| Intent Router   | Yes                        | A database ID with `--database-id`                                                                                               |
| Context Gateway | Only for a Context Surface | The ID of the database that holds your records, with `--surface-database-id`. A Gateway that serves only MCP servers needs none. |
| Lens            | Yes                        | A Records database and a Content database, which you select in the console. You can select the same database for both.           |

### Create the services with the setup script

Create the four services with one command:

```bash
python scripts/seed/setup.py services
```

The script runs the `iris` commands in this order and prints each one before it runs:

| Order | Command                               | What it creates                                                                |
| ----- | ------------------------------------- | ------------------------------------------------------------------------------ |
| 1     | `iris agent-memory service create`    | The Agent Memory service `shop-agent-memory` and its key                       |
| 2     | `iris agent-playbooks service create` | The playbook `shop-playbook` and its agent key                                 |
| 3     | `iris agent-playbooks service key`    | A second playbook key, which can write and publish FAQs and skills             |
| 4     | `iris context-gateway service create` | The Gateway `shop-gateway` and its key                                         |
| 5     | `iris context-gateway upstream add`   | The Context Surface `Shop records`, which generates tools from the shop's data |
| 6     | `iris intent-router service create`   | The Router `shop-router` and its key                                           |

If your account already has services with these names, set `SHOP_NAME_PREFIX` in `.env` to another first word than `shop` before you run the step.

For each service, the CLI prints the new ID and confirms that it wrote the key to `.env`. It never prints the key itself:

```text
$ iris agent-memory service create --name shop-agent-memory --database-id 14826749 --summarize --summarize-after 6 --keep-recent 2 --write-env .env
created store shop-agent-memory: st_5a7e711066e64b1abefc8fbf425a4737
note: IRIS_AGENT_MEMORY_API_KEY written to .env; keys are shown once and never printed
```

The first five commands finish in a few seconds. The Router takes a few minutes to become ready, and the script waits for it. The step ends with this line:

```text
services: the four services are ready, and their values are in .env
```

When the step finishes, `.env` holds the values your agent needs for each service:

| Service         | Variables the CLI wrote to `.env`                                                                                                      |
| --------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Agent Memory    | `IRIS_AGENT_MEMORY_URL`, `IRIS_AGENT_MEMORY_STORE_ID`, `IRIS_AGENT_MEMORY_API_KEY`                                                     |
| Agent Playbooks | `IRIS_AGENT_PLAYBOOKS_URL`, `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID`, `IRIS_AGENT_PLAYBOOKS_API_KEY`, `IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY` |
| Context Gateway | `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID`, `IRIS_CONTEXT_GATEWAY_API_KEY`                                                  |
| Intent Router   | `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID`, `IRIS_INTENT_ROUTER_API_KEY`                                                        |

The services also appear under **Redis Iris** in the console, where you can open each one to see its configuration and its data.

### Let a coding agent run the setup

The kit is written mainly for coding agents. Its `AGENTS.md` file holds a guided setup that the agent follows as a conversation, from installing the CLI to showing you examples. Open the kit's folder in your agent, and ask:

```text
Get started with Redis Iris. Follow AGENTS.md.
```

The agent asks one question at a time, and you make every choice:

| Stage            | What the agent does                                                                                                            | What you do                                         |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------- |
| Welcome          | Installs `redis-iris` in a virtual environment, creates `.env` and `.env.cloud` from the examples, and reports what is missing | Nothing                                             |
| Redis Cloud keys | Checks for your two Redis Cloud keys, and shows the steps to get them when you have none                                       | Type the two keys into `.env.cloud`                 |
| Database         | Lists your databases with `python scripts/seed/setup.py databases`, or shows the steps to create one                           | Choose one, and type its URL into `.env`            |
| Names            | Proposes the names of the four services                                                                                        | Keep `shop`, or choose another first word           |
| What to create   | Shows each step's `iris` commands with `python scripts/seed/setup.py plan`, before anything is created                         | Choose everything or some capabilities, and confirm |
| Create           | Runs one step at a time, and shows the `iris` command, what it created, and the names of the values it wrote to `.env`         | Nothing                                             |
| Check            | Sends one request to each service, and shows the answers                                                                       | Nothing                                             |
| Explain and show | Explains a capability from its tutorial, runs an example in the CLI or in Python, or cleans up                                 | Choose what to see next                             |

`AGENTS.md` has the agent create services only through the kit's `scripts/seed/setup.py`, and you supply the secrets. You still create the database yourself, and you get the two keys from the console as [Connect the CLI to Redis Cloud](#connect-the-cli-to-redis-cloud) describes. `python scripts/seed/setup.py check` tells the agent which values are set, and it never prints a value. When the agent has finished, you can continue at [Test the services](#test-the-services), or ask the agent to show you each service.

An agent that runs in a sandbox needs network access to `pypi.org` and `files.pythonhosted.org` for the install, to `cloud.redis.io` to create the services, and to your database and your Iris endpoints.

> **Warning:** `AGENTS.md` tells the agent never to open `.env` or `.env.cloud` and never to ask you to paste a key into the chat. That is an instruction, not a restriction, because an agent that can run commands in a folder can also read the files in it. Use this path only with an agent that you trust with your Redis Cloud account.

### How API keys work

This series uses two kinds of key, and they do different jobs:

| Key                                   | What it can do                                                    | Where it lives | Who uses it                     |
| ------------------------------------- | ----------------------------------------------------------------- | -------------- | ------------------------------- |
| Redis Cloud API account and user keys | Create, change, and delete services and their keys in the account | `.env.cloud`   | You, or your deployment scripts |
| A service's API key                   | Call one service, with only the actions the key was granted       | `.env`         | Your agent                      |

When a `service create` command has `--write-env .env`, the CLI creates the service, creates one API key for it, and writes the endpoint, the ID, and the key to `.env`. The CLI never prints a key. These are the keys the setup script created:

| Service         | Key name                  | Actions                    | Variable                               |
| --------------- | ------------------------- | -------------------------- | -------------------------------------- |
| Agent Memory    | `shop-agent-memory-agent` | `read`, `write`            | `IRIS_AGENT_MEMORY_API_KEY`            |
| Agent Playbooks | `shop-playbook-agent`     | `read`, `propose`          | `IRIS_AGENT_PLAYBOOKS_API_KEY`         |
| Agent Playbooks | `shop-playbook-content`   | `read`, `write`, `publish` | `IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY` |
| Context Gateway | `shop-gateway-agent`      | `use`                      | `IRIS_CONTEXT_GATEWAY_API_KEY`         |
| Intent Router   | `<router-id>-full`        | `full`                     | `IRIS_INTENT_ROUTER_API_KEY`           |

A key works on one service only, so an agent that uses four services holds four keys. A key expires after 90 days unless you set another period with `--expires`. To create another key for a service, use its `service key` command, such as `iris agent-memory service key <store-id> --write .env`.

You manage all keys in one place, **Access & Identity** under **Redis Iris** in the console. There you can change a key's actions without changing the key itself, and rotate or delete a key.

> **Warning:** A key is written once and can't be read back from Redis Cloud. Keep your `.env` file out of source control. If you lose a key, create a new one and delete the old one.

## Load the sample data

The services exist, but they hold nothing yet. Each one needs its part of the sample data before it can answer. This section only loads the data. Each capability's documentation explains how to write your own.

### Load the shop's records

Context Gateway reads the shop's records from your database. The setup script writes them there with the `REDIS_URL` you set in `.env`:

```bash
python scripts/seed/setup.py data
```

```text
data: wrote 209 records (120 product, 12 customer, 20 order, 41 orderitem, 16 shipment)
```

The count confirms that your database holds the records that Context Gateway's tools read.

### Load the intents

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

### Load the FAQs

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

### Load the skill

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

### Save a sample conversation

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

You've created the services and loaded their data. The checks in this section confirm two things for each service: your app can reach it with the key in `.env`, and it returns the sample data. They are connection tests, not a tour of the capability. To learn what a capability can do and how to use it in your app, follow its page in the [product documentation](#product-documentation).

Each check has a CLI variant and a Python variant that test the same thing, so run either one. Load `.env` into your shell, so the `iris` CLI and the Python snippets read each service's endpoint, ID, and key. Save each Python snippet to a file in the kit's top folder before you run it:

```bash
set -a; source .env; set +a
```

### Test Intent Router (CLI)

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

### Test Intent Router (Python)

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

### Test Agent Playbooks (CLI)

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

### Test Agent Playbooks (Python)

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

### Test Context Gateway (CLI)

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

### Test Context Gateway (Python)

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

### Test Agent Memory (CLI)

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

Then ask what the shop knows about Maya. After you save a conversation, the service extracts its memories in the background, which takes about a minute, so run the command again if it returns no rows:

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

The memories come from the saved conversation, so the service stores sessions and extracts long-term memories. A model writes the memories, so your wording can differ.

### Test Agent Memory (Python)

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

### Send a request through the services

Each service answers, so send one request through all four. The kit's `scripts/ask.py` plays the part of your app for one request. It asks the Router for the intent, reads the target, calls Agent Playbooks or Context Gateway, and recalls what Agent Memory knows about Maya. It uses no model, so you see each service's answer as it is:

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

A request about an order takes the other branch, to Context Gateway:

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

Try the other routes too:

| Request                                | What happens                                                                    |
| -------------------------------------- | ------------------------------------------------------------------------------- |
| show me running shoes under 80 dollars | `search_products`. The script filters the products with `shop__filter_product`. |
| tell me a joke                         | `off_topic`. The script answers with a redirect and calls no other service.     |
| what's the weather in Paris            | No match. A real app hands the request to the model.                            |

The script shows the pattern your agent follows. Read the target in your app, call the service that owns the answer, and then give the model the approved answer or the records together with the recalled memories. In a real agent, the model writes the reply and chooses the tool's arguments.

> **Tip:** Using a coding agent? Run `npx skills add redis/agent-skills`, and then ask the agent, for example, "Add Redis Agent Memory to this app." The agent can create the service with the same `iris` commands, because the CLI needs only the two keys in `.env.cloud`.

## Clean up

Delete Maya's sessions and memories from Agent Memory:

```bash
python scripts/try_memory.py forget
```

Delete the services with the CLI. Each command asks you to confirm, and a delete can't be undone:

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

- **Context Gateway:** delete the Upstream before the Gateway, because Redis Cloud refuses to delete a Gateway that still has Upstreams. Deleting a Context Surface also removes the search indexes it built.
- **Intent Router:** the Router finishes deleting after about two minutes. Until then, its name is still taken.
- **API keys:** deleting a service keeps its keys. List a service's keys with `iris identity keys list --resource-id <service-id>`, and delete them with `iris identity keys revoke <key-id>`. You can also delete them in **Access & Identity** under **Redis Iris**.
- **Lens:** if you created Lens, open the Lens actions menu in the console and select **Delete lens instance**. This removes the Lens data from both databases and can't be undone.
- **The setup script:** it skips a service whose values are in `.env`. Before you run `python scripts/seed/setup.py services` again, remove the values of the services you deleted with `python scripts/seed/setup.py unset memory playbook gateway router`.

Then delete the API user key on the **API Keys** tab of **Access Management**, and delete the database if you created it for this tutorial.

## Next steps

### Product documentation

- [Intent Router documentation](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/), with its [concepts](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/concepts/), its [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/quickstart/), and its guide to [matching queries](https://redis.io/docs/latest/develop/ai/context-engine/intent-router/match/)
- [Agent Playbooks documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/), with its [concepts](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/), its [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/quickstart/), and its [retrieval guide](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/)
- [Context Gateway documentation](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/), with its [concepts](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/concepts/), its [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/quickstart/), and its guide to [connecting with MCP](https://redis.io/docs/latest/develop/ai/context-engine/context-gateway/mcp/)
- [Agent Memory documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/), with its [quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/quickstart/), its [developer guide](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/developer-guide/), and its [interactive demo](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/interactive-demo/)
- [Lens quickstart](https://redis.io/docs/latest/develop/ai/context-engine/lens/quickstart/)
- [Agent Mesh quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-mesh/quickstart/)

### More tutorials

- [Build a smarter real-time AI agent with Redis Iris](https://redis.io/tutorials/redis-iris-call-agent/)
- [Build agent memory with Redis Agent Memory and LangGraph](https://redis.io/tutorials/redis-agent-memory-with-langgraph/)

### References

- [How Redis Iris works](https://redis.io/docs/latest/develop/ai/context-engine/concepts/)
- [Deploy and operate Redis Iris](https://redis.io/docs/latest/operate/iris/), including self-managed deployment
- [SDK and CLI setup](https://redis.io/docs/latest/develop/ai/context-engine/sdk-and-cli/)
- [Set up the CLI for Redis Cloud](https://redis.io/docs/latest/operate/iris/cloud-cli/)
- [Redis Iris product page](https://redis.io/iris/)
