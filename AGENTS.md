# Instructions for coding agents

This repository is the sample kit of the [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/) tutorial. When a person asks you to set up the sample shop or to create the Redis Iris services, follow the steps below in order. The tutorial is the reference for what each command and option does.

The result of a setup is a `.env` file that holds the values of four Redis Iris services in the person's Redis Cloud account: Agent Memory, Agent Playbooks, Context Gateway with a Context Surface, and Intent Router. The person's database also holds the shop's 209 records.

## Rules

- Do every step that creates or changes something in Redis Cloud or in the database through `scripts/seed/setup.py`. It holds the `iris` options that were tested on Redis Cloud, such as the Router's endpoint and its wait time. Don't write your own `iris ... service create` commands.
- Never open, print, or copy `.env` or `.env.cloud`. They hold the person's Redis Cloud keys, their database password, and the service keys. `python scripts/seed/setup.py check` tells you which values are set without printing any value.
- Never ask the person to paste a key or a password into the chat, and never put one on a command line. The person types secrets into the two files in their own editor.
- Write to `.env` only with `python scripts/seed/setup.py set`, which writes `SHOP_DATABASE_ID` and `SHOP_NAME_PREFIX`.
- Never commit `.env` or `.env.cloud`. Both are in `.gitignore`.
- Create nothing except what `scripts/seed/setup.py` creates, and delete nothing unless the person asks.

## Steps

### Prepare the folder

Python 3.11 or later is required. Check the version with `python3 --version`, or with `python --version` on a system that has no `python3` command. Create the virtual environment, install the packages, and create the two private files. Skip a file that already exists.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install redis-iris redis
[ -f .env ] || cp .env.example .env
[ -f .env.cloud ] || cp .env.cloud.example .env.cloud
chmod 600 .env .env.cloud
```

Activate the virtual environment in every later command, so `python` and `iris` come from it.

The setup contacts these hosts. When you run in a sandbox that limits the network, ask the person to allow them before you start:

| Step                                                    | Hosts                                                        |
| ------------------------------------------------------- | ------------------------------------------------------------ |
| Installing the packages                                 | `pypi.org` and `files.pythonhosted.org`                      |
| `python scripts/seed/setup.py databases` and `services` | `cloud.redis.io`                                             |
| `python scripts/seed/setup.py data`                     | The database's public endpoint, which is in `REDIS_URL`      |
| Every other command                                     | The Iris endpoints that the `services` step writes to `.env` |

### Ask the person for the secrets

Ask the person to do the following in their own editor, and wait until they say they have finished:

1. In `.env.cloud`, set `REDIS_CLOUD_API_KEY` to their API account key and `REDIS_CLOUD_API_SECRET` to an API user key. Both are on the **API Keys** tab of the **Access Management** page in the Redis Cloud console. The person adds a new API user key there for this setup. The "Connect the CLI to Redis Cloud" section of the tutorial shows the steps.
2. In `.env`, set `REDIS_URL` to their database's URL, in the form `redis://default:<password>@<public-endpoint>:<port>`. The database's **Connect** panel shows it in its `redis-cli -u` command.

In the same message, ask whether the names `shop-agent-memory`, `shop-playbook`, `shop-gateway`, and `shop-router` are free in their account, or whether they want another first word than `shop`.

When the person has no database yet, point them to the "Create a database" section of the tutorial. You can't create the database for them.

Then run the check:

```bash
python scripts/seed/setup.py check
```

Read the rows, not the exit code. The command exits with 1 until `SHOP_DATABASE_ID` is also set, and you set it in the next step. Continue when the two Redis Cloud keys and `REDIS_URL` show `set`.

### Ask which database

List the databases of the account:

```bash
python scripts/seed/setup.py databases
```

Show the person the rows that have `yes` in both the `ELIGIBLE` and the `READY` columns, and ask which database holds the sample shop. It must be the database that `REDIS_URL` points to.

Save the answers:

```bash
python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>
python scripts/seed/setup.py set SHOP_NAME_PREFIX <first-word>    # only when the person chose another word
```

### Run the setup

```bash
python scripts/seed/setup.py
```

The command loads the records, creates the four services, defines the intents, and publishes the FAQs and the skill. It prints every `iris` command before it runs. A new Intent Router takes about three minutes to be ready, and the script waits up to ten minutes for it, so give the command a long timeout and don't interrupt it.

When a step fails, read the message that `iris` printed, fix the cause, and run `python scripts/seed/setup.py` again. Every step can run again safely, and a service whose values are already in `.env` is not created again. Two causes are common:

- A name is already taken. Ask the person for another first word, save it with `python scripts/seed/setup.py set SHOP_NAME_PREFIX <first-word>`, and run the setup again. A Router that was deleted keeps its name for about two minutes.
- The Redis Cloud keys are wrong or the API user key was deleted. Ask the person to check `.env.cloud`.

### Check the result

```bash
python scripts/seed/setup.py check
python scripts/try_memory.py save
python scripts/try_memory.py recall
python scripts/ask.py "where is my order"
```

The check reports each of the four services as `in .env`. `scripts/ask.py` prints the intent that the Router matched, then the answer from Context Gateway or Agent Playbooks, then what Agent Memory recalls about the customer. `try_memory.py recall` prints what Agent Memory extracted from the saved conversation. Extraction runs in the background, so `recall` checks again every 10 seconds, for up to six minutes.

Tell the person the names of the four services, that their values are in `.env`, and that the tutorial continues at its "Intent Router" section.

## What this setup leaves out

- Lens is created in the Redis Cloud console. The tutorial's "Lens" section shows the steps, and `.env.example` lists the three values to add.
- Deleting the services is in the tutorial's "Clean up" section. Run those commands only when the person asks.

## Layout

- `data/shop-data.json` holds the shop's records.
- `data/iris/` holds the files that the services are created from or called with: the data model of the Context Surface, the Router's intents, the playbook's FAQs and its skill, and the arguments of one tool call.
- `scripts/seed/setup.py` is the only script that creates anything. `scripts/ask.py` and `scripts/try_memory.py` play the agent and read only `.env`.
