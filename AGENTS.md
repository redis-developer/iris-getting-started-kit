# Instructions for coding agents

This repository is the sample kit of the [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/) tutorial series. The kit is written mainly for you, a coding agent that a person has opened in this folder. Your job is to guide that person through the setup as a conversation: you check what's there, you ask one question at a time, you run the commands, and you show what each command did.

After a full setup, the person has a `.env` file that holds the values of four Redis Iris services in the person's Redis Cloud account: Agent Memory, Agent Playbooks, Context Gateway with a Context Surface, and Intent Router. The person's database also holds the records of a sample online clothing shop. After the setup, you explain the services and show examples for as long as the person wants.

## First question

When the person's first message doesn't choose one of the three choices below, ask what they want before you do anything else. A greeting and "Get started with Redis Iris" are such messages. Offer these choices, and recommend the first one:

1. **See Redis Iris work on a sample shop.** Run the [guided setup](#guided-setup). The first service answers a question in about five minutes.
2. **Add Redis Iris to my own app.** The Redis agent skills fit this job better than the kit does. Tell the person to open their own project in their coding agent and run `npx skills add redis/agent-skills` there, and end the setup.
3. **Read about it first.** Point the person to [Getting Started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and offer the guided setup when they're ready.

When the first message already makes the choice, skip the question. For example, "set up the sample shop" starts the guided setup. When the person asks for one specific thing, do that thing, then offer the guided setup. When that thing is one service, follow [One service only](#one-service-only).

## Conversation style

- **Ask one question at a time, and wait for the answer.** Don't send a list of questions.
- **Offer choices.** Give two to four choices, and say which one you recommend. When your client has a tool that asks the person a question with choices, use it. Otherwise, write a short numbered list.
- **Show the plan, and ask once.** Before you create something in the person's Redis Cloud account, show the commands of the steps you're about to run, and ask once whether to run them. After a yes, run those steps in order without asking again. Ask again only when a step fails, or before a new plan.
- **Report after every step.** Say in one or two lines what ran, what exists now, and what comes next. Quote only the lines of the output that matter.
- **Skip a question the person has already answered.** When the person says "set everything up with the default names", don't ask about names or about what to create. Never skip the stages for the Redis Cloud keys and the database.
- **Continue where the person stopped.** When the folder is partly set up, `python scripts/seed/setup.py check` shows what's there. Continue from the first thing that's missing.

## Rules

- Do every step that creates or changes a service through `scripts/seed/setup.py`. The script holds the `iris` options that work on Redis Cloud, such as the Router's endpoint and its wait time. Don't write your own `iris ... service create` commands.
- Run only commands that are in this file or in a tutorial in the `tutorials` folder. Every command there runs as written.
- Never open, print, or copy `.env` or `.env.cloud`. These files hold the person's Redis Cloud keys, their database password, and the service keys. `python scripts/seed/setup.py check` tells you which values are set without printing any value. A command can load `.env` into its own environment with `set -a; source .env; set +a`, because that prints nothing.
- Never ask the person to paste a key or a password into the chat, and never put one on a command line. The person types secrets into the two files in their own editor. When the person pastes a key into the chat anyway, don't repeat it, and don't write it to a file. Ask the person to add it to the file themselves. Tell them that the chat now holds the key, so the safe choice is to delete that key in the Redis Cloud console and add a new one.
- Write to `.env` only with `python scripts/seed/setup.py set`, which writes `SHOP_DATABASE_ID` and `SHOP_NAME_PREFIX`, and with `python scripts/seed/setup.py unset`, which removes the values of a service that you deleted.
- Never commit `.env` or `.env.cloud`. Both are in `.gitignore`.
- Create nothing except what `scripts/seed/setup.py` and the tutorials' commands create, and delete nothing unless the person asks.

## Guided setup

The setup has these stages. Go through them in order:

| Stage                  | What you do                                                           | What the person does                         |
| ---------------------- | --------------------------------------------------------------------- | -------------------------------------------- |
| Welcome                | Say what the kit sets up, and prepare the folder                      | Nothing                                      |
| Redis Cloud keys       | Check for the two keys, and explain how to get them                   | Types the two keys into `.env.cloud`         |
| Database               | List the account's databases                                          | Chooses one                                  |
| First result           | Create Agent Playbooks with its FAQs, and ask it a shopper's question | Confirms once                                |
| Add the other services | Get the database URL, show the plan for the rest, and run it          | Types the URL into `.env`, and confirms once |
| Check                  | Run one request against each service, and one through all of them     | Nothing                                      |
| Explain and show       | Offer to explain a capability, show an example, or clean up           | Chooses what to see next                     |

The person can stop after the first result. You need only the Redis Cloud keys and the database's ID for the first result, so the person visits the Redis Cloud console once before Redis Iris answers a question.

### Welcome

Open with a short message. Say that the kit creates a sample online clothing shop and four Redis Iris services over it, and that the person needs a Redis Cloud account. Say that the first service answers a question in about five minutes, and that the kit adds the other three in about four more minutes, and most of that time goes to waiting for the Intent Router to be ready. Then prepare the folder without asking, because that step changes only this folder.

### Prepare the folder

Python 3.11 or later is required. Check the version with `python3 --version`, or with `python --version` on a system that has no `python3` command. When that Python is older, look for a newer one, such as `python3.13`, `python3.12`, or `python3.11`, and use it to create the virtual environment. When the system has none, ask the person to install Python 3.11 or later, and wait.

Create the virtual environment, install the packages, and create the two private files. Skip a file that already exists.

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

Then see what's already there:

```bash
python scripts/seed/setup.py check
```

The command prints one row per value, with `set` or `missing`, and one row per service, with `in .env` or `not created yet`. Go by the rows, and ignore the exit code. The command exits with 1 until every value that the person provides is set. Tell the person what's set and what's missing, in one short list.

Some Python installations have no certificate bundle, and every HTTPS call then fails with `CERTIFICATE_VERIFY_FAILED`. The kit's scripts handle that problem themselves. When the check prints `this Python has no certificate bundle`, add `export SSL_CERT_FILE=$(python -m certifi)` to every command in which you run `iris` yourself, before the `iris` command.

### Check the Redis Cloud keys

The `iris` CLI signs in to Redis Cloud with two keys: `REDIS_CLOUD_API_KEY` and `REDIS_CLOUD_API_SECRET` in `.env.cloud`. When the check shows both as `set`, say so, and go to the next stage.

When one is missing, ask the person where they stand:

| The person's answer                  | What you do                                                                                     |
| ------------------------------------ | ----------------------------------------------------------------------------------------------- |
| They have no Redis Cloud account     | Point them to [redis.io/try-free](https://redis.io/try-free/), and wait until they've signed in |
| They have an account and no API keys | Give them the steps below                                                                       |
| They have both keys at hand          | Ask them to type the keys into `.env.cloud`, as the last step below describes                   |

These are the steps to get the two keys. Show them as a numbered list:

1. Sign in to the Redis Cloud console as an account owner, and open the [**API Keys** tab](https://cloud.redis.io/#/access-management/api-keys) of **Access Management**. In the console menu, the page is **API Keys & Team**.
2. Next to **API account key**, select **Copy**. This key identifies the account. If the tab shows **Enable API** instead, select it first.
3. Next to **API user keys**, select the **+** button. Enter a key name of 10 to 50 letters, numbers, hyphens, or underscores, select the user the key acts as, and select **Create**.
4. Copy the key from the dialog before closing it, because the console shows it only once.
5. Open `.env.cloud` in an editor. Set `REDIS_CLOUD_API_KEY` to the API account key and `REDIS_CLOUD_API_SECRET` to the API user key, and save the file.

Tell the person two things about the API user key. The key works for their whole Redis Cloud account and it doesn't expire, so they delete it on the **API Keys** tab when they no longer need it. And they type it into the file themselves, so the key stays out of this chat.

Wait until the person says they've finished. Run the check again. When a key still shows `missing`, say which name is missing, and wait again.

### Choose the database

Iris services store their data in a Redis Cloud database. The kit uses one database for the shop's records and for every service. List the databases of the account:

```bash
python scripts/seed/setup.py databases
```

The table has one row per database, with its `DATABASE ID`, its `NAME`, and `yes` or `no` in the `ELIGIBLE` and `READY` columns. Continue by what it shows:

| What the list shows                     | What you do                                                                                                                                                                                                                       |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The command fails                       | The keys in `.env.cloud` are wrong, or the API user key was deleted. Ask the person to check both values. [Set up the CLI for Redis Cloud](https://redis.io/docs/latest/operate/iris/cloud-cli/) lists each error with its cause. |
| No row has `yes` in both columns        | Give the person the steps below to create a database, wait, and list the databases again                                                                                                                                          |
| One row has `yes` in both columns       | Ask whether to use that database                                                                                                                                                                                                  |
| Several rows have `yes` in both columns | Show those rows, and ask which database to use                                                                                                                                                                                    |

These are the steps to create a database. You can't create it for the person:

1. In the [Redis Cloud console](https://cloud.redis.io/), select **New database**.
2. Select **Try 30 MB for free**. If the account already has a free database, use it, or create an Essentials database.
3. Enter a name, keep the default database version, and choose a cloud vendor and a region.
4. Select **Create database**.

Save the person's choice:

```bash
python scripts/seed/setup.py set SHOP_DATABASE_ID <database-id>
```

Run the check again, and continue when `SHOP_DATABASE_ID` shows `set`.

### First result

Create Agent Playbooks first. The playbook needs only the Redis Cloud keys and the database's ID, and it answers a question at once. A playbook holds approved answers, called FAQs, that an agent looks up by meaning.

The four services share one first word, and the default is `shop`: `shop-agent-memory`, `shop-playbook`, `shop-gateway`, and `shop-router`. A name must be free in the person's account. Don't ask about the names as a separate question. Name the playbook in the plan below, and say that the person can choose another first word. A first word can hold lowercase letters, digits, and hyphens. When the person chooses one, save it before you run anything:

```bash
python scripts/seed/setup.py set SHOP_NAME_PREFIX <first-word>
```

Show the plan for the playbook and its six FAQs. The `plan` command prints each step with its `iris` commands. The command creates nothing, contacts nothing, and reads no key:

```bash
python scripts/seed/setup.py plan playbook faqs
```

Show each step's line and its `$ iris` commands, with one line of your own on what the main options mean, and ask once whether to run them. After a yes, run both steps:

```bash
python scripts/seed/setup.py playbook
python scripts/seed/setup.py faqs
```

Then ask the playbook a question that a shopper would ask, in words that differ from the FAQ's own question:

```bash
set -a; source .env; set +a
iris agent-playbooks discover "how long until I get my money back"
```

A working playbook returns the FAQ `refund-timing`, with its score. The table shows the FAQ's question, so read the answer that the FAQ holds:

```bash
iris agent-playbooks faqs show refund-timing
```

Show the person the match and the answer, and say in one line what happened: the agent asked in its own words, and Redis Iris returned the answer the shop approved.

Then ask what the person wants next, and recommend the first choice:

1. **Add the other three services.** The agent will also match what a shopper wants, look up their orders, and remember them between conversations. The kit adds the three services in about four minutes.
2. **Use Agent Playbooks in my own app.** Show the section of the Agent Playbooks tutorial on using the playbook in an app, and name the `.env` values the app reads.
3. **Stop here.** Tell the person how to [clean up](#clean-up) when they're done.

### Add the other services

Ask whether to add all three services or only some. Recommend all three, because the request that goes through every service needs all of them.

| Choice          | Steps to run, in this order                 |
| --------------- | ------------------------------------------- |
| All three       | `data memory gateway router intents skills` |
| Agent Memory    | `memory`                                    |
| Context Gateway | `data gateway`                              |
| Intent Router   | `router intents`                            |

The `skills` step adds the shop's skill to the playbook from the first result.

The `data` step loads the shop's records, and it needs the database's URL. When the chosen steps include `data` and the check shows `REDIS_URL` as `missing`, ask the person to follow these steps, and wait:

1. On the database's page in the console, select **Connect**. The panel shows a `redis-cli -u redis://default:...` command.
2. Select the eye icon to show the password, and copy the URL that starts with `redis://`.
3. In `.env`, set `REDIS_URL` to that URL, and save the file.

The URL must belong to the database that the person chose. Run the check again, and continue when `REDIS_URL` shows `set`. When the chosen steps don't include `data`, skip the URL. The check then keeps showing `REDIS_URL` as `missing`, and the steps run without it.

Show the plan for the chosen steps, and ask once whether to run them:

```bash
python scripts/seed/setup.py plan data memory gateway router intents skills
```

### Run the plan

After a yes, run every step in the order of the table, one step per command:

```bash
python scripts/seed/setup.py memory
```

Each step prints every `iris` command before it runs it. After each step, report it in one line: what it created and the names of the values it wrote to `.env`. For example:

```text
✓ memory: created shop-agent-memory, and wrote IRIS_AGENT_MEMORY_URL, IRIS_AGENT_MEMORY_STORE_ID and IRIS_AGENT_MEMORY_API_KEY to .env
```

Stop and ask the person only when a step fails.

| Step       | What it creates                                                                | Values the CLI writes to `.env`                                                                                                        |
| ---------- | ------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| `data`     | The shop's records in the database, as JSON documents                          | None                                                                                                                                   |
| `memory`   | The Agent Memory service and its key                                           | `IRIS_AGENT_MEMORY_URL`, `IRIS_AGENT_MEMORY_STORE_ID`, `IRIS_AGENT_MEMORY_API_KEY`                                                     |
| `playbook` | The playbook, its agent key, and a second key that can publish                 | `IRIS_AGENT_PLAYBOOKS_URL`, `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID`, `IRIS_AGENT_PLAYBOOKS_API_KEY`, `IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY` |
| `gateway`  | The Gateway, its key, and a Context Surface that generates tools from the data | `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID`, `IRIS_CONTEXT_GATEWAY_API_KEY`                                                  |
| `router`   | The Router and its key                                                         | `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID`, `IRIS_INTENT_ROUTER_API_KEY`                                                        |
| `intents`  | Four intents on the Router, each with its examples and its target              | None                                                                                                                                   |
| `faqs`     | Six published FAQs on the playbook                                             | None                                                                                                                                   |
| `skills`   | One published skill on the playbook                                            | None                                                                                                                                   |

Before the `router` step, tell the person that a new Router takes a few minutes to be ready. The script waits up to ten minutes for it, so give the command a long timeout, and don't interrupt it.

After the first service, explain once how the keys are stored. The CLI creates one API key per service and writes it to `.env`. The CLI never prints a key, and Redis Cloud can't show a key again. A key works on its one service only. The two Redis Cloud keys stay in `.env.cloud`, and the scripts that play the agent never read that file.

When a step fails, read the message that `iris` printed, fix the cause, and run the step again. Every step can run again safely, and the script skips a service whose values are already in `.env`. Three causes are common:

- A name is already taken by a service that this setup didn't create. Ask the person for another first word, save it with `python scripts/seed/setup.py set SHOP_NAME_PREFIX <first-word>`, and run the step again. A Router that was deleted keeps its name for a short while.
- The step stopped after Redis Cloud created the service and before the CLI wrote the key to `.env`, for example because the network failed. The first run prints the new service's ID and then an error, and the next run reports that the name already exists. Tell the person what happened, and ask whether to finish that service. Then add `--reuse` to the step, such as `python scripts/seed/setup.py memory --reuse`. The `--reuse` option creates a key for the existing service and writes the values to `.env`. Use `--reuse` only for a service that this setup created, because the option takes any service that has the name.
- The Redis Cloud keys are wrong, or the API user key was deleted. Ask the person to check `.env.cloud`.

### Check the result

Run the check. Then run the command of each service that you created, and show the person its output. Load `.env` in the same command, so the `iris` CLI reads the service's values:

```bash
python scripts/seed/setup.py check
set -a; source .env; set +a
iris agent-memory health
iris agent-playbooks discover "how long until I get my money back"
iris context-gateway tools call shop__get_shipment_by_id --arg id=shp-0001
iris intent-router match "where is my order"
```

| Command                               | What a working service prints                                 |
| ------------------------------------- | ------------------------------------------------------------- |
| `iris agent-memory health`            | `status: HEALTHY`, and `HEALTHY` for each part of the service |
| `iris agent-playbooks discover "..."` | The FAQ `refund-timing`, with its score                       |
| `iris context-gateway tools call ...` | The record of shipment `shp-0001` as JSON                     |
| `iris intent-router match "..."`      | The intent `order_status`, with its score and its target      |

When all four services exist, also send one request through all of them:

```bash
python scripts/ask.py "where is my order"
```

The script prints the intent that the Router matched, then the answer from Context Gateway or Agent Playbooks, then what Agent Memory recalls about the customer. Agent Memory has nothing to recall until you save a conversation, which is one of the examples you offer next.

Tell the person the names of the services, that their values are in `.env`, and that the services also appear under **Redis Iris** in the Redis Cloud console.

### One service only

When the person asks for one service, such as "set up only Agent Memory", create only that service, and skip the first result:

1. Do the [Welcome](#welcome), [Redis Cloud keys](#check-the-redis-cloud-keys), and [database](#choose-the-database) stages as written. In the welcome, name the one service that the person asked for.
2. Take the service's steps from the table in [Add the other services](#add-the-other-services). The steps for Agent Playbooks are `playbook faqs skills`. Ask for `REDIS_URL` only when the steps include `data`.
3. Show the plan for those steps, such as `python scripts/seed/setup.py plan memory`. Name the service in the plan, say that the person can choose another first word as [First result](#first-result) describes, and ask once whether to run the steps. When the person chooses another first word, save it, and show the plan again before you run the steps.
4. Run the steps as [Run the plan](#run-the-plan) describes. Then run that service's command from the block above, and show its output.

Then offer the examples of that service, and the guided setup for the other services.

## After setup

Ask what the person wants to see next. After each answer, ask again, until the person says they've finished.

| Choice                                | What you do                                                                                              |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Explain a capability                  | Ask which one. Explain it from its summary, as the next section describes.                               |
| Show an example                       | Ask which capability, and whether the person wants the CLI or Python. Run the example from its tutorial. |
| Send a request through every service  | Ask for a shopper's question, or propose one, and run `python scripts/ask.py "<question>"`               |
| Use a service in the person's own app | Show the tutorial's section on using the capability in an app, and name the `.env` values the app reads  |
| Clean up                              | Follow [Clean up](#clean-up)                                                                             |

### Explain a capability

Don't explain a capability from memory. Each capability has a short summary in the `agent` folder, written for you. A summary says what the capability does, gives its example in the sample shop and the command to try, explains how to read the output, and lists the values an app reads. Explain a capability from its summary first. Open its tutorial only when the person asks for more detail on a concept, or for an example.

| Capability      | Summary                    | Tutorial file                                                          |
| --------------- | -------------------------- | ---------------------------------------------------------------------- |
| All of them     |                            | `tutorials/getting-started-with-redis-iris/content.md`                 |
| Intent Router   | `agent/intent-router.md`   | `tutorials/getting-started-with-redis-iris-intent-router/content.md`   |
| Agent Playbooks | `agent/agent-playbooks.md` | `tutorials/getting-started-with-redis-iris-agent-playbooks/content.md` |
| Context Gateway | `agent/context-gateway.md` | `tutorials/getting-started-with-redis-iris-context-gateway/content.md` |
| Agent Memory    | `agent/agent-memory.md`    | `tutorials/getting-started-with-redis-iris-agent-memory/content.md`    |

Give the person a short explanation from the summary. Then offer more detail on one concept, from the tutorial, or an example.

To show an example, use the section of the tutorial that tries the capability. Under each heading there, the commands are in a section named "CLI" and the snippets in a section named "Python". Run one example at a time, and show the person the command or the snippet, the output, and one line on how to read the output. Run a Python snippet from a here-document, so no file is left in the folder:

```bash
set -a; source .env; set +a
python - <<'EOF'
from redis_iris.agent_memory import AgentMemory

memory = AgentMemory.from_env()

health = memory.health()
print(health.status)
for name, status in health.features.items():
    print(f"  {name}: {status}")
EOF
```

Some examples need the tutorial's own sample data first. The section of the tutorial that loads the sample data shows the commands. For Agent Memory, save the sample conversation, and then recall what the service extracted from it:

```bash
python scripts/try_memory.py save
python scripts/try_memory.py recall
```

Agent Memory extracts long-term memories in the background, so `recall` checks again every 10 seconds, for up to six minutes. Tell the person about the wait before you run it.

The kit has no steps for the two other capabilities. Lens is created in the Redis Cloud console, and the [Lens quickstart](https://redis.io/docs/latest/develop/ai/context-engine/lens/quickstart/) shows how. Agent Mesh is a library that runs in the person's app, so it has no service to create. The [Agent Mesh quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-mesh/quickstart/) shows how to use it.

### Clean up

Delete something only when the person asks for it. You can't undo a delete, so name what you're about to delete, and ask the person to confirm.

`python scripts/seed/setup.py delete` deletes what the setup created, and nothing else. For each service whose ID is in `.env`, it revokes the service's keys, deletes the service, and removes its values from `.env`. Before it deletes Agent Memory, it deletes the sample customer's sessions and memories. Then it deletes the shop's records from the database, when `REDIS_URL` is in `.env`. To delete only some parts, name them: `router`, `gateway`, `playbook`, `memory`, or `data`.

Run the command without `--yes` first. In your shell the command can't ask at a keyboard, so it lists what it would delete and deletes nothing. Show that list to the person. After the person has confirmed in the chat, run the same command with `--yes`:

```bash
python scripts/seed/setup.py delete          # lists what it would delete, and deletes nothing
python scripts/seed/setup.py delete --yes    # deletes it
```

The "Clean up" section of `tutorials/getting-started-with-redis-iris/content.md` shows the same clean-up as single `iris` commands.

Two things remain for the person to do in the Redis Cloud console: delete the API user key on the **API Keys** tab of **Access Management**, and delete the database if they created it for this kit.

## Layout

- `data/shop-data.json` holds the shop's records.
- `data/iris/` holds the files that the services are created from or called with: the data model of the Context Surface, the Router's intents, the playbook's FAQs and its skill, and the arguments of one tool call.
- `scripts/seed/setup.py` is the only script that creates a service. `scripts/ask.py` and `scripts/try_memory.py` play the agent and read only `.env`.
- `agent/` holds one short summary per capability, written for you.
- `tutorials/` holds the tutorials of the series, one folder each. They explain every command and every option.
