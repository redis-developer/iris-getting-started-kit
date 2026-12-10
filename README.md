# Redis Iris getting-started kit

The sample files for the [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/) tutorial. They load a small online clothing shop into your Redis Cloud database and create the four Redis Iris services over it with the `iris` command-line interface (CLI): Agent Memory, Agent Playbooks, Context Gateway with a Context Surface, and Intent Router.

The tutorials explain every step, every command, and every option. This README lists only what the kit holds and the commands to run it, so the steps are documented in one place.

## Tutorials

The tutorials are written in this repository, next to the files they use, and published on [redis.io/tutorials](https://redis.io/tutorials/):

| Tutorial                                        | File                                                                   |
| ----------------------------------------------- | ---------------------------------------------------------------------- |
| Getting Started with Redis Iris                 | `tutorials/getting-started-with-redis-iris/content.md`                 |
| Getting Started with Redis Iris Intent Router   | `tutorials/getting-started-with-redis-iris-intent-router/content.md`   |
| Getting Started with Redis Iris Agent Playbooks | `tutorials/getting-started-with-redis-iris-agent-playbooks/content.md` |
| Getting Started with Redis Iris Context Gateway | `tutorials/getting-started-with-redis-iris-context-gateway/content.md` |
| Getting Started with Redis Iris Agent Memory    | `tutorials/getting-started-with-redis-iris-agent-memory/content.md`    |

## What's in the kit

| File                             | What it holds                                                                                                                    |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `data/shop-data.json`            | 209 JSON records: 120 products, 12 customers, 20 orders, 41 order lines, and 16 shipments, at keys such as `shop:order:ord-0003` |
| `data/iris/context-surface.json` | The data model of those records. The setup script passes it to the CLI to create a Context Surface.                              |
| `data/iris/intents.json`         | Four intents for the Intent Router, each with its example phrasings and its target                                               |
| `data/iris/faqs/`                | Six FAQs for Agent Playbooks, one JSON file each                                                                                 |
| `data/iris/skills/`              | One skill for Agent Playbooks: a folder with its instructions in `SKILL.md` and a supporting file                                |
| `data/iris/order-filter.json`    | The arguments of one Context Gateway tool call: a customer's three most recent orders                                            |
| `scripts/seed/setup.py`          | Loads the records, creates the four services, and loads the intents, the FAQs, and the skill                                     |
| `scripts/try_memory.py`          | Saves a short conversation to Agent Memory and recalls what the service extracted from it                                        |
| `scripts/ask.py`                 | Sends one shopper request through the Router, then Agent Playbooks or Context Gateway, then Agent Memory                         |
| `iris.toml`                      | The CLI profile for Redis Cloud. It holds no secret.                                                                             |
| `.env.cloud.example`             | Your two Redis Cloud keys, which let the CLI create services. Copy it to `.env.cloud`.                                           |
| `.env.example`                   | The values the scripts read. Copy it to `.env`. The CLI adds each service's values to it.                                        |
| `AGENTS.md`                      | The setup steps for a coding agent, such as Claude Code, Codex, or Cursor                                                        |

The `data` folder holds the shop's own records. The `data/iris` folder holds the files that the Redis Iris services are created from or called with.

## Before you start

You need Python 3.11 or later and a Redis Cloud database that Redis Iris can use. The "Create a database" section of the tutorial shows how to create one.

## Set it up yourself

1. Install the packages:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install redis-iris redis
   ```

   On a system that has no `python3` command, use `python -m venv .venv`.

2. Create your two private files:

   ```bash
   cp .env.example .env
   cp .env.cloud.example .env.cloud
   chmod 600 .env .env.cloud
   ```

3. In `.env.cloud`, add your API account key and an API user key from **Access Management > API Keys** in the Redis Cloud console. In `.env`, set `REDIS_URL` to your database's public endpoint and password.
4. Find your database's ID, and save it:

   ```bash
   python scripts/seed/setup.py databases
   python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>
   ```

5. Set up the sample shop. A new Intent Router takes about three minutes to be ready, and the script waits for it.

   ```bash
   python scripts/seed/setup.py             # every step
   python scripts/seed/setup.py data        # only the records
   python scripts/seed/setup.py services    # only the four services
   python scripts/seed/setup.py router      # only one service: memory, playbook, gateway, or router
   python scripts/seed/setup.py intents     # only the intents
   python scripts/seed/setup.py faqs        # only the FAQs
   python scripts/seed/setup.py skills      # only the skill
   ```

6. Try the services:

   ```bash
   python scripts/try_memory.py save
   python scripts/try_memory.py recall
   python scripts/ask.py "where is my order"
   ```

Every `scripts/seed/setup.py` step can run again safely. The `services` step prints each `iris` command before it runs, and it skips a service whose values are already in `.env`.

The services are named `shop-agent-memory`, `shop-playbook`, `shop-gateway`, and `shop-router`. When your account already has services with those names, choose another first word before you run the setup:

```bash
python scripts/seed/setup.py set SHOP_NAME_PREFIX <your-word>
```

## Let a coding agent set it up

Open this folder in a coding agent, and ask it to set up the sample shop:

```text
Set up the Redis Iris sample shop in this folder. Follow AGENTS.md.
```

The agent installs the packages, creates the two private files, and asks what to call the services. It waits while you type your two Redis Cloud keys and your database's URL into the files. It then lists your databases, asks which one to use, runs the setup, and checks the result. `AGENTS.md` tells the agent to work only through `scripts/seed/setup.py`, and never to open the files that hold your keys or to ask you to paste a key into the chat.

A coding agent that can run commands in this folder can also read the files in it. Give the Redis Cloud keys only to an agent that you trust with your Redis Cloud account, or run the `services` step yourself.

## How the two private files differ

`.env.cloud` holds the two Redis Cloud keys. Together they can manage your whole Redis Cloud account. Only the `services`, `databases`, and `check` commands of `scripts/seed/setup.py` read that file, and `check` reports only whether each key is present. `.env` holds your database's address and one key per service, which is all the scripts that play the agent receive.

Run `python scripts/seed/setup.py check` at any time to see which values are set and which are missing. It prints names only, never a value.

## Clean up

The "Clean up" section of the tutorial lists the command that deletes each service and the command that revokes its key.

## About the data

The customers are invented, and their email addresses use `example.com`. The brand names of the products are invented too.
