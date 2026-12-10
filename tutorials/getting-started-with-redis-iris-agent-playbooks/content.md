# Getting Started with Redis Iris Agent Playbooks

> **TL;DR:** Agent Playbooks is the Redis Iris capability that holds the answers and the procedures your team has approved. You publish FAQs and skills to a playbook, and your agent finds the entry that fits a request by meaning. An FAQ returns an approved answer, and a skill returns the steps for a task. This tutorial explains how publishing and discovery work, then creates a playbook for a sample shop with the `iris` command-line interface (CLI), loads its FAQs and a skill, and retrieves them from the CLI and from Python.

Many of the questions an agent gets are questions your business has already answered, and many of its tasks are tasks your team already knows how to do. [Agent Playbooks](https://redis.io/agent-playbooks/) gives those answers and procedures one home. People review and publish each entry, and your agent receives only what was published.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the playbook that holds the shop's approved answers and its procedure for a late parcel. Agent Playbooks is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and it works on its own.

## What Agent Playbooks is

Agent Playbooks is a service that holds playbooks. A playbook is a registry of entries, and an entry is one of two kinds:

| Entry | Use it for                                                      | What your agent receives                                                                                     |
| ----- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| FAQ   | An approved answer to a question that users ask again and again | The question and the whole answer                                                                            |
| Skill | A procedure for a task, with optional supporting files          | A name and a description first. Your agent loads the instructions and the files only for the skill it picks. |

Your agent sends a request to the playbook and gets back the published entries that match, best first, each with its score and its version.

```mermaid
graph LR
    A["how long until I get my money back"] --> B["Agent Playbooks"]
    E["my parcel is late"] --> B
    B --> C["FAQ refund-timing, version 1, score 0.83"]
    B --> F["Skill delivery-issue-handling, version 1, score 0.75"]
    C --> D["Your agent answers with the approved text"]
    F --> G["Your agent loads the steps and follows them"]
```

## The problem Agent Playbooks solves

A shop's return policy has one right answer, and a late parcel has one approved way to handle it. Agents usually hold that knowledge in one of three places:

| Where the answer or the procedure lives today | What goes wrong                                                                                                             |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| In the system prompt                          | Every turn carries every policy, whether the request needs it or not, and a change to one policy needs a new agent release  |
| In the model's own words                      | The model writes a new answer each time, so two shoppers hear two versions of one policy, and every answer costs model time |
| In documents the agent retrieves              | The agent gets passages to interpret, and nobody approved the answer the model writes from them                             |

A playbook replaces all three. Each answer and each procedure is an entry with versions, a person publishes the version that agents receive, and your agent gets only the entries that fit the request.

### FAQs work as a semantic cache of approved answers

A semantic cache returns a stored answer when a new question means the same as an earlier one, so the model isn't called again. An FAQ does that job. "How long until I get my money back" finds the answer stored under "When will I get my refund?", and your agent can send it without a model call.

The difference is what is stored. A cache stores what a model generated once. An FAQ stores an answer that a person approved and published, with versions you can roll back. Your agent can send the answer as it is, or give it to the model as the approved text to answer from.

## What the playbook does and what your agent does

The playbook stores, publishes, and finds entries. Your agent uses them. The playbook never calls a model or a tool:

| Step     | Agent Playbooks                                                                               | Your agent or your team                                                              |
| -------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Author   | Stores each entry and every version of it                                                     | Your team, or your content pipeline, writes the FAQs and the skills                  |
| Publish  | Serves the one version you published                                                          | A person with the content key chooses that version                                   |
| Discover | Embeds the request, searches the published entries, and returns the matches with their scores | Your agent sends the request and reads the result                                    |
| Use      | Returns an FAQ's answer, a skill's instructions, and a skill's supporting files as data       | Your agent sends the answer or follows the steps, with its own tools and permissions |
| No match | Returns an empty result                                                                       | Your agent hands the request to the model, or proposes a new FAQ                     |
| Propose  | Holds a suggested entry for review. Accepting it creates a version that isn't published.      | Your agent suggests, and a person accepts and publishes                              |

A skill's steps run in your agent. The playbook returns the instructions, and your agent decides which tools it calls and what the user is allowed to do.

## When to use an FAQ and when to use a skill

| The request                                                    | Use                                                                         | Example in the sample shop                                                |
| -------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| Has one right answer that is the same for every user           | An FAQ                                                                      | "What is your return policy?"                                             |
| Needs steps, live data, or a decision between approved options | A skill                                                                     | "My parcel is late": read the shipment, then apply the approved next step |
| Is answered by a record alone                                  | A tool, such as a [Context Gateway](https://redis.io/context-gateway/) tool | "What did I order last week?"                                             |
| Is open-ended                                                  | The model                                                                   | "Which jacket goes with these boots?"                                     |

The sample shop has six FAQs and one skill.

## Core concepts

| Term          | What it is                                                                                                                                     | In the sample shop                     |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| Playbook      | One registry of entries, with its own keys and discovery settings                                                                              | `shop-playbook`                        |
| FAQ           | An entry that pairs a question with an approved answer                                                                                         | Six FAQs, such as `refund-timing`      |
| Skill         | An entry that is an [Agent Skill](https://agentskills.io/home): a folder with a `SKILL.md` file of instructions, and optional supporting files | `delivery-issue-handling`              |
| Entry key     | The readable name you give an entry when you create it. It stays the same across versions.                                                     | `refund-timing`                        |
| Version       | An unchangeable snapshot of an entry's content. An edit adds a new version.                                                                    | Every entry is at version 1            |
| Publish       | Choosing the version that agents receive. Publishing an earlier version rolls an entry back.                                                   | The setup script publishes every entry |
| Attributes    | Labels on an entry that a request can filter on                                                                                                | `topic: returns`, `audience: shopper`  |
| Minimum score | The lowest score at which discovery returns an entry. A playbook has one for FAQs and one for skills.                                          | 0.70 for FAQs, and 0.68 for skills     |
| Proposal      | A suggested entry that waits for a person to review it                                                                                         | You file one later in this tutorial    |

## How publishing and discovery work

```mermaid
graph LR
    A["You or the setup script"] --> B["New version, not published"]
    P["A proposal from an agent or a person"] -->|a reviewer accepts it| B
    B -->|Publish| C["Published version"]
    Q["Your agent's request"] --> D["Discovery"]
    C --> D
    D --> E["An FAQ's answer, or a skill's preview"]
```

An entry has two sides. On the authoring side, every create or edit makes a new version, and nothing reaches an agent until you publish it. On the agent side, discovery searches published versions only:

1. Your agent sends a request.
2. The playbook turns the request into a vector with its embedding model.
3. A vector search compares the request with each FAQ's question, and with each skill's name and description.
4. The playbook drops the FAQs under its minimum score for FAQs, and the skills under its minimum score for skills.
5. The playbook returns the remaining entries, best first. An FAQ comes back with its whole answer. A skill comes back as a preview, and your agent loads the instructions only for the skill it picks.

No large language model (LLM) reads the request. The only model involved is the embedding model, so a discovery costs one embedding call and one vector search.

This design has four consequences for how you build with it:

- **Write the question the way users ask it.** Discovery matches an FAQ's question. It doesn't search the answer's text.
- **A skill's description decides its match.** Discovery matches a skill's name and description, so the description should say what the skill handles in the words a user would use.
- **A draft can't reach an agent.** Versions that aren't published and open proposals aren't searchable.
- **Agents can suggest, and people decide.** An agent's key can file a proposal. Accepting a proposal creates a version that isn't published, and publishing stays a separate step.

## Install and set up

You need a Redis Cloud database for the playbook's entries, the sample kit, and the `iris` CLI connected to your Redis Cloud account. If you followed [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), you have all three, so continue at [Create a playbook](#create-a-playbook).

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

## Create a playbook

Create the shop's playbook with the kit's setup script, `scripts/seed/setup.py`. Run it from the kit's top folder:

```bash
python scripts/seed/setup.py playbook
```

The script runs two `iris` commands and prints each one before it runs. The first command creates the playbook and the key your agent uses, and writes the playbook's values to `.env`:

```bash
iris agent-playbooks service create \
    --name shop-playbook \
    --database-id <database-id> \
    --faq-min-score 0.7 \
    --skill-min-score 0.68 \
    --write-env .env
```

| Option              | What it sets                                                                                                                                       |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--name`            | The playbook's name                                                                                                                                |
| `--database-id`     | The database that holds the entries and their search index                                                                                         |
| `--faq-min-score`   | The lowest score at which discovery returns an FAQ                                                                                                 |
| `--skill-min-score` | The lowest score at which discovery returns a skill                                                                                                |
| `--write-env`       | Creates the agent's key, and writes `IRIS_AGENT_PLAYBOOKS_URL`, `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID`, and `IRIS_AGENT_PLAYBOOKS_API_KEY` to the file |

The command keeps the default embedding model, OpenAI's `text-embedding-3-small`. To choose another, add `--embedding-provider`, `--embedding-model`, and `--embedding-dimensions`. You can't change the database or the embedding model after you create the playbook. You can change the two minimum scores at any time with `iris agent-playbooks service update <playbook-id>`.

The two minimum scores differ because the two kinds of entry match on different text. An FAQ matches on its question, which reads like the request. A skill matches on its name and description, which describe a task, so a skill has its own range of scores. In our tests with the sample skill, questions about a delivery scored from 0.70 to 0.76, and questions about other topics scored 0.67 or lower, so the kit sets the minimum score for skills between the two. Measure the scores of your own entries before you choose your values.

The agent's key can `read` and `propose`, so your agent can retrieve published entries and suggest new ones, and it can't change what is published. Authoring takes a second key, which the script's second command creates:

```bash
iris agent-playbooks service key <playbook-id> --role content --write .env
```

This key can `read`, `write`, and `publish`. The CLI writes it to `.env` as `IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY`, and the commands that create and publish entries use it when it is set.

| Use                                        | Actions                    | How you create the key                         |
| ------------------------------------------ | -------------------------- | ---------------------------------------------- |
| Retrieve published entries (agent runtime) | `read`                     | `service key <playbook-id> --actions read`     |
| Retrieve entries and file proposals        | `read`, `propose`          | `service create --write-env`, or `service key` |
| Author and publish entries                 | `read`, `write`, `publish` | `service key <playbook-id> --role content`     |

In production, give your agent only the agent's key, and keep the content key with the people or the pipeline that publish.

## Load the sample data (CLI)

The playbook's sample data is the shop's six FAQs and one skill.

### Load the FAQs

Each file in `data/iris/faqs/` is one FAQ. The file's name is its entry key:

```json
{
    "entryKey": "refund-timing",
    "question": "When will I get my refund?",
    "answer": "Refunds are issued within 5 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including \"received\" and \"refunded\", in your Orders tab.",
    "intents": [
        "how long do refunds take",
        "where is my refund",
        "refund not received"
    ],
    "attributes": { "audience": "shopper", "topic": "returns" }
}
```

Discovery matches the `question`. The `intents` are paraphrases that come back with a match, to help your agent read the entry, and the `attributes` are labels that a request can filter on. Create and publish the six FAQs:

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

`faqs sync` compares the folder with the playbook. It creates an entry for each new file, adds a version for each file that changed, and with `--publish all` publishes the latest version of each. When you run the step again, every row shows `NOOP`, because nothing changed. To add an FAQ of your own, add a JSON file to the folder and run the step again.

### Load the skill

A skill is a folder. The shop's skill tells the assistant how to handle a late, stuck, or missing parcel:

```text
data/iris/skills/delivery-issue-handling/
├── SKILL.md                  The skill's name, its description, and its instructions
├── .iris-playbook.json       The entry's intents and attributes
└── references/
    └── next-steps.md         A supporting file: the approved next step for each situation
```

`SKILL.md` starts with the name and the description, which are the text that discovery matches. The instructions follow:

```markdown
---
name: delivery-issue-handling
description: "Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step."
---

# Delivery issue handling

Use this skill when a shopper asks where an order is, or says a delivery is late, stuck, or missing.
```

Create and publish the skill:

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

Load `.env` into your shell so the `iris` CLI can read it, and list what the playbook serves:

```bash
set -a; source .env; set +a
iris agent-playbooks faqs list
iris agent-playbooks skills list
```

```text
ENTRY KEY        ENTRY ID                              VERSIONS  SERVING    UPDATED
---------------  ------------------------------------  --------  ---------  --------------------------------
returns-policy   ent_402e9087890b4da7b165d32f44704b5a  1         version 1  2026-12-10T13:06:36.477646+00:00
refund-timing    ent_5000a929802e4b02935221dd89ee8402  1         version 1  2026-12-10T13:06:36.095197+00:00
exchanges        ent_bfd6ff5502f147e89139a2f8f204e0f1  1         version 1  2026-12-10T13:06:35.727611+00:00
delivery-times   ent_8ff793f9a06644fa9e0df8e99a057915  1         version 1  2026-12-10T13:06:35.508261+00:00
payment-methods  ent_ee3a8364ce6940a688994c2250f9d916  1         version 1  2026-12-10T13:06:35.476714+00:00
cancel-order     ent_acb2bd025c084a4086de4981f063f9f9  1         version 1  2026-12-10T13:06:35.022914+00:00
ENTRY KEY                ENTRY ID                              VERSIONS  SERVING    UPDATED
-----------------------  ------------------------------------  --------  ---------  --------------------------------
delivery-issue-handling  ent_d243dde87b9446abaf26e52c2d11d53c  1         version 1  2026-12-10T13:03:19.083839+00:00
```

The `SERVING` column shows the version that agents receive. Your entry IDs and times differ.

## Load the sample data (Python)

Your content pipeline can create and publish the same FAQs with the SDK. `playbooks.client` is the SDK's client for the whole Agent Playbooks API, and authoring takes the content key, so the snippet passes that key to `from_env`:

```python
import json
import os
from pathlib import Path

from redis_iris.agent_playbooks import AgentPlaybooks

content_key = os.environ["IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"]
playbooks = AgentPlaybooks.from_env({**os.environ, "IRIS_AGENT_PLAYBOOKS_API_KEY": content_key})
existing = {entry.entry_key for entry in playbooks.client.list_faqs().items}

for path in sorted(Path("data/iris/faqs").glob("*.json")):
    faq = json.loads(path.read_text(encoding="utf-8"))
    if faq["entryKey"] in existing:
        continue
    draft = playbooks.client.create_faq(
        entry_key=faq["entryKey"],
        content={
            "intents": faq["intents"],
            "attributes": faq["attributes"],
            "payload": {"faq": {"question": faq["question"], "answer": faq["answer"]}},
        },
    )
    playbooks.client.publish_faq(faq_id=draft.entry.entry_id, version=draft.version.version)
    print(draft.entry.entry_key, draft.version.version, "published")
```

```text
cancel-order 1 published
delivery-times 1 published
exchanges 1 published
payment-methods 1 published
refund-timing 1 published
returns-policy 1 published
```

Save the snippet to a file in the kit's top folder, and run it with `.env` loaded in your shell, as in the CLI section. `create_faq` makes version 1 of an entry, and nothing is served until `publish_faq` runs. The snippet skips an FAQ whose entry key the playbook already has, so on a playbook you loaded with the CLI it prints nothing.

A skill is a folder of files, so load skills with `iris agent-playbooks skills sync`, which packages each folder for you.

## Try the playbook (CLI)

`discover` is the call your agent makes: it returns the published FAQs and skills that match a request.

### Find an approved answer

Ask the playbook a question in words the FAQ doesn't use:

```bash
iris agent-playbooks discover "how long until I get my money back"
```

```text
ENTRY KEY      TYPE  VERSION  SCORE   PREVIEW                     CLASS
-------------  ----  -------  ------  --------------------------  ----------
refund-timing  FAQ   1        0.8255  When will I get my refund?  discovered
```

The table shows the FAQ's question. Your agent receives the answer with the match. To read the answer from the CLI, show the FAQ:

```bash
iris agent-playbooks faqs show refund-timing
```

```text
When will I get my refund?

Refunds are issued within 5 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including "received" and "refunded", in your Orders tab.
```

### Find a skill and load it

A request about a task finds the skill:

```bash
iris agent-playbooks discover "my parcel is late"
```

```text
ENTRY KEY                TYPE   VERSION  SCORE   PREVIEW                                                                                                                                               CLASS
-----------------------  -----  -------  ------  ----------------------------------------------------------------------------------------------------------------------------------------------------  ----------
delivery-issue-handling  SKILL  1        0.7528  Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step.  discovered
```

Discovery returns only the skill's preview, which is its name and its description. Your agent loads the instructions when it picks the skill:

```bash
iris agent-playbooks skills show delivery-issue-handling
```

```text
delivery-issue-handling version 1

# Delivery issue handling

Use this skill when a shopper asks where an order is, or says a delivery is late, stuck, or missing.

## Inputs

- The shopper's orders and shipments, read with the Context Gateway tools `shop__filter_order` (by customer) and `shop__filter_shipment` (by order). Never guess an order. If the shopper has several, name the most recent one that isn't delivered, and ask whether they meant another.
- The shipment's `status`, `carrier`, `trackingNumber`, `eta`, `events`, and `deliveredAt`.

## Procedure

1. State the facts first: the carrier, the place and time of the last scan, and the current delivery estimate. Say "tomorrow by 3 pm", not a raw timestamp.
2. If `status` is `delayed`, say that the carrier issued a new estimate, and give it. Apologize once.
3. Find the shopper's situation in `references/next-steps.md`, and apply the approved next step for it.
4. Don't promise a delivery time that the records don't show.

## Completion

The shopper knows where the parcel is, when it should arrive, and what happens if it doesn't.
```

Step 3 of the procedure names a supporting file. Your agent reads a supporting file only when a step needs it:

```bash
iris agent-playbooks skills resource get delivery-issue-handling references/next-steps.md --output -
```

```text
# Approved next steps for delivery issues

| Situation | What to say | What to do |
| --- | --- | --- |
| In transit, within the estimate | Reassure with the last scan and the ETA | Nothing else |
| Delayed, new estimate issued | Apologize once; give the new estimate | Offer to notify when it is out for delivery |
| More than 3 days past the original estimate | Offer a replacement or a full refund, shopper's choice | Start whichever they pick; they keep the late parcel |
| Marked delivered, not received | Ask to check neighbors, mailroom, building reception | Replacement after 24 hours if still missing |
| Returned to sender | Explain the carrier could not deliver | Confirm the address and reship, or refund |
```

The three calls load a little more each time: the preview for every request, the instructions for the skill your agent picks, and a supporting file for the step that needs it. A playbook with many skills adds only the previews to your agent's prompt.

### Compare more requests

With the shop's entries, we got these results:

| Request                               | Result                                                                          |
| ------------------------------------- | ------------------------------------------------------------------------------- |
| how long until I get my money back    | FAQ `refund-timing`, with a score of 0.83                                       |
| can I swap these for a different size | FAQ `exchanges`, with a score of 0.85                                           |
| can I pay with PayPal                 | FAQ `payment-methods`, with a score of 0.75                                     |
| my parcel is late                     | Skill `delivery-issue-handling`, with a score of 0.75                           |
| it says delivered but I don't have it | Skill `delivery-issue-handling`, with a score of 0.72                           |
| how long does delivery take           | FAQ `delivery-times`, with a score of 0.82, and the skill, with a score of 0.72 |
| what's the weather in Paris           | No match                                                                        |
| show me running shoes                 | No match                                                                        |

None of these requests repeats an FAQ's question or the skill's description word for word. The playbook matches by meaning. Scores depend on the embedding model, so your numbers can differ.

One request can return an FAQ and a skill. Your agent chooses: an FAQ's answer settles a general question, and the skill handles one shopper's parcel. When nothing matches, the result is empty, and your agent decides what happens next. A common choice is to hand the request to the model.

### Narrow a request with a filter

"When will my order arrive" is close to more than one entry, and the best match is about refunds:

```bash
iris agent-playbooks discover "when will my order arrive"
```

```text
ENTRY KEY                TYPE   VERSION  SCORE   PREVIEW                                                                                                                                               CLASS
-----------------------  -----  -------  ------  ----------------------------------------------------------------------------------------------------------------------------------------------------  ----------
refund-timing            FAQ    1        0.7290  When will I get my refund?                                                                                                                            discovered
delivery-times           FAQ    1        0.7113  How long does delivery take and is shipping free?                                                                                                     discovered
delivery-issue-handling  SKILL  1        0.7005  Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step.  discovered
```

When your app already knows the topic, for example from the intent that [Intent Router](https://redis.io/tutorials/getting-started-with-redis-iris-intent-router/) matched, pass it as a filter on the entries' attributes:

```bash
iris agent-playbooks discover "when will my order arrive" \
    --filter '{"eq": {"name": "topic", "value": "delivery"}}'
```

```text
ENTRY KEY                TYPE   VERSION  SCORE   PREVIEW                                                                                                                                               CLASS
-----------------------  -----  -------  ------  ----------------------------------------------------------------------------------------------------------------------------------------------------  ----------
delivery-times           FAQ    1        0.7113  How long does delivery take and is shipping free?                                                                                                     discovered
delivery-issue-handling  SKILL  1        0.7005  Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step.  discovered
```

The filter keeps only the entries whose `topic` attribute is `delivery`. You can run the same searches in the console: the playbook's **Playground** tab shows what an agent receives for a request.

## Try the playbook (Python)

`AgentPlaybooks.from_env()` reads the playbook's endpoint, its ID, and the agent's key from the environment. `discover` returns the matching entries, best first, and `best_faq` is the best FAQ among them:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("how long until I get my money back")
faq = found.best_faq
print(faq.entry_key, faq.version, round(faq.score, 2))
print(faq.faq.answer)
```

```text
refund-timing 1 0.83
Refunds are issued within 5 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including "received" and "refunded", in your Orders tab.
```

For a skill, `discover` returns the preview. `skill` loads the instructions and lists the supporting files, and `skill_resource` reads one file by its resource ID:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("my parcel is late")
for entry in found.entries:
    print(entry.entry_type, entry.entry_key, entry.version, round(entry.score, 2))

skill = playbooks.skill(found.best_skill)
print(skill.name, skill.version)
print(skill.instructions.splitlines()[0])
for resource in skill.resources:
    print(resource.path, resource.size_bytes)

next_steps = next(resource for resource in skill.resources if resource.path == "references/next-steps.md")
file = playbooks.skill_resource(skill, next_steps.resource_id)
print(file.text.splitlines()[0])
```

```text
skill delivery-issue-handling 1 0.75
delivery-issue-handling 1
# Delivery issue handling
SKILL.md 1266
references/next-steps.md 719
# Approved next steps for delivery issues
```

When nothing matches, the result has no entries and its `best` is `None`. A filter takes the same attribute as in the CLI, and `eq` builds it:

```python
from redis_iris.agent_playbooks import AgentPlaybooks, eq

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("what's the weather in Paris")
print(found.best, len(found.entries))

found = playbooks.discover("when will my order arrive", filter_=eq("topic", "delivery"))
for entry in found.entries:
    print(entry.entry_type, entry.entry_key, round(entry.score, 2))
```

```text
None 0
faq delivery-times 0.71
skill delivery-issue-handling 0.7
```

Save each snippet to a file in the kit's top folder, and run it with `.env` loaded in your shell.

## Propose, review, and publish an FAQ

A shopper asks about a student discount, and the playbook has no entry for it. Your agent can't publish, but its key can file a proposal for a person to review:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

proposal = playbooks.propose_faq(
    key="student-discount",
    question="Do you offer a student discount?",
    answer="Yes. Verified students get 10 percent off full-price items. Verify your student status on your Account page, and the discount applies at checkout.",
    intents=["is there a discount for students", "student pricing"],
    attributes={"audience": "shopper", "topic": "payment"},
)
print(proposal.proposal_id, proposal.state)
```

```text
prp_ad7bb5dcf8b344ca9b9a7111490a4c38 OPEN
```

Filing an identical proposal again returns the existing one, so an agent that proposes the same answer on many turns doesn't fill the inbox. The reviewer sees the proposal in the playbook's inbox:

```bash
iris agent-playbooks proposals list
```

```text
PROPOSAL ID                           STATE  REV  EVIDENCE  SCORE  ACTION  CANDIDATE
------------------------------------  -----  ---  --------  -----  ------  --------------------------------
prp_ad7bb5dcf8b344ca9b9a7111490a4c38  OPEN   1    0         -      add     Do you offer a student discount?
```

`iris agent-playbooks proposals show <proposal-id>` prints the proposed question and answer. Accept the proposal with the ID from your own output:

```bash
iris agent-playbooks proposals accept <proposal-id>
```

```text
accepted FAQ ent_0b79fa746bc34846a9879485d9190c06 version 1
```

Accepting creates the FAQ at version 1, and `iris agent-playbooks faqs list` shows it as `unpublished`. An agent still can't find it:

```bash
iris agent-playbooks discover "is there a discount for students"
```

```text
ENTRY KEY  TYPE  VERSION  SCORE  PREVIEW  CLASS
---------  ----  -------  -----  -------  -----
```

Publish the version, and ask again:

```bash
iris agent-playbooks faqs publish student-discount
iris agent-playbooks discover "is there a discount for students"
```

```text
published student-discount version 1
ENTRY KEY         TYPE  VERSION  SCORE   PREVIEW                           CLASS
----------------  ----  -------  ------  --------------------------------  ----------
student-discount  FAQ   1        0.8941  Do you offer a student discount?  discovered
```

The answer reached agents only after two decisions by a person: accepting the proposal, and publishing the version. To stop serving an entry and keep its versions, withdraw it with `iris agent-playbooks faqs withdraw <entry-key>`. Publishing a version serves the entry again.

## Use the result in your agent

Your agent branches on the kind of the best entry. The kit's `scripts/ask.py` does this for the shop's policy questions: it answers with the best FAQ, and prints the FAQ's entry key, version, and score with the answer.

A few habits keep a playbook reliable as it grows:

- **Send an FAQ's answer as it is, or give it to the model.** Sending it as it is needs no model call. Giving it to the model lets the model fit the approved text to the shopper's situation.
- **Load a skill only when your agent picks it.** The preview is enough to choose. The instructions and the supporting files enter the prompt only for the task that needs them.
- **Record the entry key and the version with each answer.** They tell you later which version of a policy a user received.
- **Treat the score as similarity.** A score says how close the request is to an entry's text. It doesn't say that the entry is the right one, so test real requests before you change a minimum score.
- **Keep the content key away from your agent.** The agent's key can read and propose. Only the people or the pipeline that publish need the key that can write.
- **Handle a failed call apart from an empty result.** An empty result means the playbook has no entry for the request. A failed call means your agent doesn't know yet, so it shouldn't answer as if no approved answer exists.

## Clean up (CLI)

To empty the playbook and keep it, delete its entries. Each command asks you to confirm, and a delete removes the entry with all its versions:

```bash
iris agent-playbooks faqs delete cancel-order delivery-times exchanges payment-methods refund-timing returns-policy
iris agent-playbooks skills delete delivery-issue-handling
```

If you published the student discount FAQ, delete it too, and remove its accepted proposal. An accepted proposal moves to the trash view, and while it is there, filing the same proposal again returns it and creates nothing new:

```bash
iris agent-playbooks faqs delete student-discount
iris agent-playbooks proposals list --view trash
iris agent-playbooks proposals purge <proposal-id>
```

To delete the playbook itself, use the two Redis Cloud keys in `.env.cloud`. A delete removes the playbook with its entries and its proposals, and it can't be undone:

```bash
(set -a; source .env.cloud; source .env; set +a; iris agent-playbooks service delete "$IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID")
```

Deleting a playbook keeps its two keys. List the playbook's keys with `iris identity keys list --resource-id <playbook-id>`, and delete them with `iris identity keys revoke <key-id>`. Then remove the `IRIS_AGENT_PLAYBOOKS_*` lines from `.env`.

## Clean up (Python)

The content key can delete the playbook's entries from your code:

```python
import os

from redis_iris.agent_playbooks import AgentPlaybooks

content_key = os.environ["IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"]
playbooks = AgentPlaybooks.from_env({**os.environ, "IRIS_AGENT_PLAYBOOKS_API_KEY": content_key})

for entry in playbooks.client.list_faqs().items:
    playbooks.client.delete_faq(faq_id=entry.entry_id)
for entry in playbooks.client.list_skills().items:
    playbooks.client.delete_skill(skill_id=entry.entry_id)

print(len(playbooks.client.list_faqs().items), len(playbooks.client.list_skills().items))
```

```text
0 0
```

The snippet keeps the playbook. Deleting the playbook takes the CLI, because a delete needs your Redis Cloud keys, and your code holds only the playbook's own keys.

## Next steps

- [Agent Playbooks quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/quickstart/)
- [Agent Playbooks concepts](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/), for versions, publication, proposals, and extraction
- [Integrate Agent Playbooks with an agent](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/agent-integration/)
- [Getting started with Redis Iris Intent Router](https://redis.io/tutorials/getting-started-with-redis-iris-intent-router/), the capability that decides when a request goes to the playbook
- [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
