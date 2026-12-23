# Getting Started with Redis Iris Agent Playbooks

> **TL;DR:** Agent Playbooks is the Redis Iris capability that holds the answers and the procedures your team has approved. You publish FAQs and skills to a playbook, and your agent finds the entry that fits a request by meaning. An FAQ returns an approved answer, and a skill returns the steps for a task. This tutorial explains how publishing, versions, and discovery work, then creates a playbook for a sample shop, loads its FAQs and a skill, retrieves them with discovery, search, and pins, publishes a new version of an answer, and reviews a proposal. Every step is shown with the `iris` command-line interface (CLI) and with Python.

Many of the questions an agent gets are questions your business has already answered, and many of its tasks are tasks your team already knows how to do. [Agent Playbooks](https://redis.io/agent-playbooks/) gives those answers and procedures one home. People review and publish each entry, and your agent receives only what was published.

The examples use sample ecommerce data: a small online clothing shop with a shopping assistant, an AI agent that answers shoppers' questions about products, orders, and the shop's policies. You create the playbook that holds the shop's approved answers and its procedure for a late parcel. Agent Playbooks is one of the six capabilities of [Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), and it works on its own.

This tutorial uses the CLI and Python. The [Agent Playbooks documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/) shows the same calls with cURL, and describes the Model Context Protocol (MCP) endpoint that an agent can use in place of the SDK. Each section below links to the documentation page that goes deeper, and [Next steps](#next-steps) lists every page.

## What is Agent Playbooks?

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

A playbook keeps its entries and their search index in a Redis database in your Redis Cloud account, which you choose when you create the playbook.

Your team and your agent reach a playbook in five ways:

| Way                          | Who uses it                          | What it is for                                                                                                                                         |
| ---------------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The `iris` CLI               | Your team and your content pipeline  | Creating a playbook, loading and publishing entries, reviewing proposals, and testing a request from a terminal                                        |
| The Python SDK, `redis-iris` | Your agent and your own tools        | Discovering entries, loading skills, and filing proposals from code, and the authoring calls too                                                       |
| The HTTP API                 | An app in any language               | The same operations as the SDK. The [API reference](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/api-reference/) lists them. |
| The MCP endpoint             | An agent or a client that speaks MCP | Read-only tools that discover entries, load a skill, and fetch a skill's file                                                                          |
| The Redis Cloud console      | Your team                            | Adding and publishing entries, reviewing proposals, and testing a request in the **Playground** tab                                                    |

This tutorial uses the CLI and the SDK. [Connect an agent over MCP](#connect-an-agent-over-mcp) describes the MCP endpoint, and [View and manage a playbook](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/) describes the console.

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

## What does the playbook do, and what does your agent do?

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

## When should you use an FAQ instead of a skill?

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
| Version       | An unchangeable snapshot of an entry's content. An edit adds a new version.                                                                    | Every entry starts at version 1        |
| Publish       | Choosing the version that agents receive. Publishing an earlier version rolls an entry back.                                                   | The setup script publishes every entry |
| Withdraw      | Stopping an entry from being served. Its versions stay, and publishing one serves the entry again.                                             | `faqs withdraw <entry-key>`            |
| Attributes    | Labels on an entry that a request can filter on                                                                                                | `topic: returns`, `audience: shopper`  |
| Intents       | Up to five paraphrases of the task. They come back with a match to help your agent read the entry, and discovery doesn't match on them.        | `how long do refunds take`             |
| Metadata      | Other context for your app, such as a reference to a source document. A filter can't search it.                                                | Not used                               |
| Discovery     | One request that returns the matching FAQs and skill previews together                                                                         | `discover "my parcel is late"`         |
| Search        | A request for one kind of entry, with its own minimum score and result count                                                                   | `faqs search`, `skills search`         |
| Pin           | An entry that a discovery request names, so it comes back whatever it scores                                                                   | `--pin-key delivery-times`             |
| Minimum score | The lowest score at which discovery returns an entry. A playbook has one for FAQs and one for skills.                                          | 0.70 for FAQs, and 0.68 for skills     |
| Proposal      | A suggested entry that waits for a person to review it                                                                                         | An FAQ about a student discount        |
| Evidence      | An observation attached to a proposal, which tells the reviewer where the suggestion came from                                                 | Not used                               |
| Action        | What a key may do on a playbook: `read`, `write`, `publish`, or `propose`                                                                      | The agent's key has `read`, `propose`  |

[Agent Playbooks concepts](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/) defines each term in more detail.

## How do publishing and discovery work?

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

A discovery returns at most the playbook's maximum number of results, which is 10 unless you change it. The SDK's `discover` asks for 5 unless you pass `limit`. Discovery always uses the playbook's two minimum scores, and a request can't override them. To set a minimum score for one request, search one kind of entry, as [Search one kind of entry](#search-one-kind-of-entry) shows. [How discovery selects entries](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#how-discovery-selects-entries) describes each step, and [Configure discovery](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#configure-discovery) lists every setting, including a token budget for the previews of one response.

This design has four consequences for how you build with it:

- **Write the question the way users ask it.** Discovery matches an FAQ's question. It doesn't search the answer's text.
- **A skill's description decides its match.** Discovery matches a skill's name and description, so the description should say what the skill handles in the words a user would use.
- **A draft can't reach an agent.** Versions that aren't published and open proposals aren't searchable.
- **Agents can suggest, and people decide.** An agent's key can file a proposal. Accepting a proposal creates a version that isn't published, and publishing stays a separate step.

## Why do versions and publishing matter?

An approved answer changes over time: a policy is updated, a mistake is fixed, a procedure gains a step. A playbook keeps every change as a version, and a person chooses the one version that agents receive. Writing a change and serving a change are two separate steps, and that separation is what makes an approved answer safe to change:

| Situation                      | With the answer in a prompt or in code           | With a playbook                                                                                                       |
| ------------------------------ | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| A policy changes               | You edit the prompt and release your agent again | You add a version and publish it. Every agent that uses the playbook gets it on its next request.                     |
| A change needs a review        | The edit is live as soon as it is saved          | The new version isn't served until a person publishes it, so a reviewer reads the exact text that agents will receive |
| A change turns out to be wrong | You find the earlier text and release again      | You publish the earlier version again. A version never changes, so agents get the exact text they got before.         |
| A user disputes an answer      | Nothing records which wording the user received  | Every result carries the entry key and the version, so your agent can log them with the answer                        |
| An entry must stop for a while | You delete the text and lose it                  | You withdraw the entry. Agents stop receiving it, and its versions stay.                                              |

```mermaid
graph LR
    V1["Version 1, published"] -->|Edit| V2["Version 2, not published. Agents still get version 1."]
    V2 -->|Publish version 2| S2["Agents get version 2"]
    S2 -->|Publish version 1 again| S1["Agents get version 1"]
```

The same rules hold for a skill. An edit to its instructions or to a supporting file adds a version, and agents load the published one. You add a version, publish it, and roll it back in [Change an answer with a new version](#change-an-answer-with-a-new-version).

A few rules are worth knowing before you build a publishing step:

- **A new version replaces the whole content.** It carries its own question, answer, intents, and attributes, so include the ones you want to keep.
- **The last publish wins.** When two people publish different versions of one entry at about the same time, agents get the version that was published last. Publishing the version that is already published changes nothing.
- **Versions stay until you delete the entry.** An entry holds up to 100 versions by default. You can't delete one version, and withdrawing an entry doesn't free its space.

[Versions](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/#versions) and [Publication](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/#publication) in the product documentation describe the model.

## Where do new entries come from?

A playbook grows from three sources. All three end at the same step: a person publishes.

| Source                        | How it works                                                                                                                                                                                                                                                                                                                                                        | What a person decides                                                            |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Your team                     | Your team writes FAQ files and skill folders, and the CLI or your content pipeline creates the entries                                                                                                                                                                                                                                                              | Which version to publish                                                         |
| Your agent                    | When a request has no entry, your agent files a proposal with a suggested question and answer                                                                                                                                                                                                                                                                       | Whether to accept the proposal, and then whether to publish the entry it creates |
| Conversations in Agent Memory | An administrator connects an [Agent Memory](https://redis.io/agent-memory/) service to the playbook. A background worker reads finished conversations, derives questions and answers from them, and compares them with the published FAQs and the open proposals. It files a proposal for a new question, or adds the conversation as evidence to an open proposal. | The same two decisions. Extraction suggests FAQs, and it never publishes.        |

Evidence tells a reviewer where a suggestion came from and how often it came up. It doesn't make an answer correct, so the reviewer still checks the answer against its sources.

The proposal in this tutorial suggests a new entry. To change an entry that exists, add a version to it.

This tutorial files one proposal from an agent and reviews it. It doesn't set up extraction. A few facts help you plan for it:

- **Extraction reads one Agent Memory service.** A playbook connects to one whole service in the same account, and you can't select some of its namespaces.
- **Extraction suggests FAQs, and never skills.** A skill proposal comes from your team, your agent, or your own pipeline.
- **A conversation has to be saved and idle.** Your agent saves each conversation to Agent Memory, as [Getting started with Redis Iris Agent Memory](https://redis.io/tutorials/getting-started-with-redis-iris-agent-memory/) shows. Retrieving from the playbook doesn't record a conversation. Extraction reads a conversation after it has been idle for a set time, which is 30 minutes by default.
- **Not every conversation produces a proposal.** A conversation with no reusable answer, or one that a published FAQ already covers, adds nothing.

[Automate proposal generation](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#automate-proposal-generation) covers extraction and proposals from your own sources, and [Automatic FAQ extraction](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#automatic-faq-extraction) covers the setup in the Redis Cloud console.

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

Set both minimum scores when you create a playbook, as the command above does. A playbook also has a maximum number of results for one discovery, which is 10 unless you set `--max-results`.

The two minimum scores differ because the two kinds of entry match on different text. An FAQ matches on its question, which reads like the request. A skill matches on its name and description, which describe a task, so a skill has its own range of scores. In our tests with the sample skill, questions about a delivery scored from 0.70 to 0.76, and questions about other topics scored 0.67 or lower, so the kit sets the minimum score for skills between the two. Measure the scores of your own entries before you choose your values.

[Control relevance and result count](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#control-relevance-and-result-count) explains how to compare requests before you choose a value.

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

A key carries one or more of four actions:

| Action    | What it allows                                                                                                       |
| --------- | -------------------------------------------------------------------------------------------------------------------- |
| `read`    | Retrieving published entries, listing entries, and reading proposals                                                 |
| `write`   | Creating entries, adding versions, reading versions that aren't published, deleting entries, and reviewing proposals |
| `publish` | Publishing and withdrawing entries, and reading their versions                                                       |
| `propose` | Filing proposals and attaching evidence                                                                              |

`write`, `publish`, and `propose` each include `read`. `write` doesn't include `publish`, so you can give authoring to one person or pipeline and publishing to another. A key's actions apply to the whole playbook. Attributes only filter a request, so content that some agents must not see belongs in a playbook of its own.

Each key expires 90 days after you create it. To choose another lifetime, add `--expires` to `service create` or `service key`, for example `--expires 30d`.

The database you name with `--database-id` has to support the JSON data type and the Redis Query Engine, and it needs a default user with a password and a public endpoint. [Create a playbook](https://redis.io/docs/latest/operate/iris/agent-playbook/create-playbook/) lists the requirements and shows the same steps in the Redis Cloud console, and [Playbooks](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/#playbooks) describes the four actions. To run Agent Playbooks on your own Kubernetes cluster, see [Self-managed Redis Agent Playbooks](https://redis.io/docs/latest/operate/iris/agent-playbook/self-managed/).

## Load the sample data

The playbook's sample data is the shop's six FAQs and one skill. Each step has a CLI section and a Python section that do the same work, so run either one. The CLI section is open.

The `iris` commands and the Python snippets read the playbook's values from your shell. Load `.env` once in the terminal you use for the rest of this tutorial, and save each Python snippet to a file in the kit's top folder before you run it:

```bash
set -a; source .env; set +a
```

### Load the FAQs

<details open>
<summary>CLI</summary>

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

Discovery matches the `question`. The `intents` are paraphrases that come back with a match, to help your agent read the entry, and the `attributes` are labels that a request can filter on.

A few habits make an FAQ easy to find and safe to send:

- **Write the question the way a user asks it, with the condition that sets it apart.** "When will I get my refund?" is easier to match than "Refund help."
- **Keep one answer in one FAQ.** "When will I get my refund?" and "How do I return an item?" need different answers, so they are two entries.
- **Make the answer complete on its own.** Your agent receives the answer without the document or the conversation it came from.

A question can have up to 2,048 characters, and an answer up to 32,768. An entry can have five intents and 32 attributes, and an entry key can have 64 characters. [Write an answer](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/#write-an-answer) describes each field, including `metadata`.

Check the files before you load them. The command reads the files and contacts nothing:

```bash
iris agent-playbooks faqs validate data/iris/faqs
```

```text
VALID  cancel-order  digest=e3794857f761f56acea3eff334b218e309551f7c42cc59b7235e3ea90fc75d7c
VALID  delivery-times  digest=aa82ec3dca0eaba4baba69c4a06c61f33819b2e5c2393482f0dfd13062695fe6
VALID  exchanges  digest=60bef9a5e2f298edffabbdd47697f63d0bb1a8986ed41062ae5f89c772da907b
VALID  payment-methods  digest=31427c2a57367101298805b92feaf9a62b07ac33a48efe7b99e8d9fdaeb0ff43
VALID  refund-timing  digest=907969e2e4f34aa884ac86b468cef0b7f672243c90565e33656f58088ed952c3
VALID  returns-policy  digest=7e710a97a09541b0bbb374320fd6545fd14dd3300ad8ecb6335666920f354947
summary: 6 valid, 0 error(s)
```

Create and publish the six FAQs:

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

List what the playbook serves:

```bash
iris agent-playbooks faqs list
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
```

`VERSIONS` counts an entry's versions, and `SERVING` shows the version that agents receive. Your entry IDs, your times, and the order of the rows differ.

[Manage FAQs](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/) covers the same steps with the API's own calls, and [Add a FAQ](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#add-a-faq) shows how to add one in the Redis Cloud console.

</details>

<details>
<summary>Python</summary>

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

`create_faq` makes version 1 of an entry, and nothing is served until `publish_faq` runs. The snippet skips an FAQ whose entry key the playbook already has, so after the CLI section it prints nothing.

[Create a draft FAQ](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/#create-a-draft-faq) and [Publish a version](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/#publish-a-version) describe the two calls.

</details>

### Load the skill

<details open>
<summary>CLI</summary>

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

The folder follows the [Agent Skills specification](https://agentskills.io/specification). The `name` has to match the folder's name. The `description` is the text that discovery matches, so it names the task and the situations the skill handles, in up to 1,024 characters. "Help with deliveries" would match too many requests. The instructions say what the skill needs as input, what it decides, and when it is complete, and they name each supporting file by its path inside the folder. A skill can have up to 64 files, and its compressed archive can be up to 5 MiB.

Check the folder before you load it. This command also contacts nothing:

```bash
iris agent-playbooks skills validate data/iris/skills
```

```text
VALID  delivery-issue-handling  digest=93f3114670c910b8e2f3ae4b36065f0c02ddce696b67bd959c223a190b5e6d0a  resources=2
summary: 1 valid, 0 error(s)
```

Create and publish the skill, and list the playbook's skills:

```bash
python scripts/seed/setup.py skills
iris agent-playbooks skills list
```

```text
$ iris agent-playbooks skills sync data/iris/skills --publish all
STATUS   ACTION   ENTRY KEY                VERSION  DETAIL
-------  -------  -----------------------  -------  ------
APPLIED  CREATE   delivery-issue-handling  1
APPLIED  PUBLISH  delivery-issue-handling  1
skills: created and published the Skills in data/iris/skills/
ENTRY KEY                ENTRY ID                              VERSIONS  SERVING    UPDATED
-----------------------  ------------------------------------  --------  ---------  --------------------------------
delivery-issue-handling  ent_d243dde87b9446abaf26e52c2d11d53c  1         version 1  2026-12-10T13:03:19.083839+00:00
```

`skills sync` packages each folder under `data/iris/skills/`, creates the entry, and publishes it.

The playbook checks a skill's structure and size when you load it. It doesn't check that the procedure is right, so a person reads a skill before publishing it. [Prepare a skill package](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/#prepare-a-skill-package) and [Upload and validate a skill](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/#upload-and-validate-a-skill) describe the package and the checks.

</details>

<details>
<summary>Python</summary>

The API takes a skill as a ZIP archive that holds the skill's folder. The snippet builds the archive, creates the entry with the intents and attributes from `.iris-playbook.json`, and publishes it:

```python
import base64
import io
import json
import os
import zipfile
from pathlib import Path

from redis_iris.agent_playbooks import AgentPlaybooks

content_key = os.environ["IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"]
playbooks = AgentPlaybooks.from_env({**os.environ, "IRIS_AGENT_PLAYBOOKS_API_KEY": content_key})
existing = {entry.entry_key for entry in playbooks.client.list_skills().items}

for folder in sorted(Path("data/iris/skills").iterdir()):
    if not folder.is_dir() or folder.name in existing:
        continue
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(folder.rglob("*")):
            if file.is_file() and file.name != ".iris-playbook.json":
                archive.write(file, f"{folder.name}/{file.relative_to(folder).as_posix()}")
    draft = playbooks.client.create_skill(
        entry_key=folder.name,
        package_base64=base64.b64encode(package.getvalue()).decode(),
        content=json.loads((folder / ".iris-playbook.json").read_text(encoding="utf-8")),
    )
    playbooks.client.publish_skill(skill_id=draft.entry.entry_id, version=draft.version.version)
    print(draft.entry.entry_key, draft.version.version, "published")
```

```text
delivery-issue-handling 1 published
```

The snippet skips a skill the playbook already has, so after the CLI section it prints nothing.

</details>

[Review and publish a version](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/#review-and-publish-a-version) lists what a reviewer reads before publishing a skill.

## Try the playbook

`discover` is the call your agent makes. It returns the published FAQs and skills that match a request.

### Check the playbook

<details open>
<summary>CLI</summary>

Check that the playbook is ready before you send it a request:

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

The first line is the playbook's own status, and the other lines are the parts that it depends on.

</details>

<details>
<summary>Python</summary>

`get_playbook_health` returns the same fields:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

health = playbooks.client.get_playbook_health()
print(health.status.value, health.content_redis.value, health.inference.value)
```

```text
READY READY READY
```

</details>

### Find an approved answer

<details open>
<summary>CLI</summary>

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

A request that no entry covers returns an empty table:

```bash
iris agent-playbooks discover "what's the weather in Paris"
```

```text
ENTRY KEY  TYPE  VERSION  SCORE  PREVIEW  CLASS
---------  ----  -------  -----  -------  -----
```

To print a whole result as JSON, including each FAQ's answer, put `--json` before `agent-playbooks`, as in `iris --json agent-playbooks discover "how long until I get my money back"`.

</details>

<details>
<summary>Python</summary>

`AgentPlaybooks.from_env()` reads the playbook's endpoint, its ID, and the agent's key from the environment. `discover` returns the matching entries, best first, and `best_faq` is the best FAQ among them. When nothing matches, the result has no entries and its `best` is `None`:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("how long until I get my money back")
faq = found.best_faq
print(faq.entry_key, faq.version, round(faq.score, 2))
print(faq.faq.answer)

nothing = playbooks.discover("what's the weather in Paris")
print(nothing.best, len(nothing.entries))
```

```text
refund-timing 1 0.83
Refunds are issued within 5 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including "received" and "refunded", in your Orders tab.
None 0
```

</details>

[Discovery](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#discovery) describes the request and the result.

### Find a skill and load it

<details open>
<summary>CLI</summary>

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

The product documentation calls this progressive disclosure, and [Load skills with progressive disclosure](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#load-skills-with-progressive-disclosure) describes each step.

</details>

<details>
<summary>Python</summary>

`discover` returns the skill's preview. `skill` loads the instructions and lists the supporting files, and `skill_resource` reads one file by its resource ID:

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

Pass `skill` the preview that discovery returned, as the snippet does, so the entry and its version stay together. The agent's key loads only the published version. If someone publishes a new version between the two calls, the load fails, and your agent discovers again and loads what the new result names. `skill_resource` returns a file's bytes as `data`, its `mime_type`, and its `text` when the file is text. [Load instructions and files](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/#load-instructions-and-files) has more.

</details>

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

One request can return an FAQ and a skill. Your agent chooses: an FAQ's answer settles a general question, and the skill handles one shopper's parcel. When nothing matches, your agent decides what happens next. A common choice is to hand the request to the model.

### Narrow a request with a filter

<details open>
<summary>CLI</summary>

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

A filter can combine conditions with `and` and `or`, for example `{"and": [{"eq": {"name": "topic", "value": "delivery"}}, {"eq": {"name": "audience", "value": "shopper"}}]}`. A comparison is exact and typed, so the string `"true"` doesn't match the boolean `true`. [Select an audience with filters](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#select-an-audience-with-filters) lists the rules, and [Playground tab](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#playground-tab) describes the console's test.

</details>

<details>
<summary>Python</summary>

`filter_` takes the same attribute filter, and `eq` builds it:

```python
from redis_iris.agent_playbooks import AgentPlaybooks, eq

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("when will my order arrive", filter_=eq("topic", "delivery"))
for entry in found.entries:
    print(entry.entry_type, entry.entry_key, round(entry.score, 2))
```

```text
faq delivery-times 0.71
skill delivery-issue-handling 0.7
```

In a Python dictionary, write the two combining operators as `and_` and `or_`.

</details>

### Search one kind of entry

<details open>
<summary>CLI</summary>

Discovery returns FAQs and skills together, and it always uses the playbook's minimum scores. Search returns one kind of entry, and each request can set its own minimum score and result count. That makes search the right call for two jobs: an app that wants only answers or only procedures, and a look at how far a request falls below a minimum score.

The shop has no FAQ about shipping to other countries, so discovery returns nothing for "do you ship abroad". A search with a lower minimum score shows the closest FAQs and their scores:

```bash
iris agent-playbooks discover "do you ship abroad"
iris agent-playbooks faqs search "do you ship abroad" --min-score 0.5 --limit 2
```

```text
ENTRY KEY  TYPE  VERSION  SCORE  PREVIEW  CLASS
---------  ----  -------  -----  -------  -----
ENTRY KEY        TYPE  VERSION  SCORE   PREVIEW                                            CLASS
---------------  ----  -------  ------  -------------------------------------------------  ----------
delivery-times   FAQ   1        0.6575  How long does delivery take and is shipping free?  discovered
payment-methods  FAQ   1        0.6167  What payment methods do you accept?                discovered
```

The closest FAQ scores 0.66, which is under the playbook's 0.70, and it doesn't answer the question. The playbook is right to return nothing. Run a search like this for the requests you care about before you change a playbook's minimum score, because a lower score also returns entries that don't fit. `iris agent-playbooks skills search` does the same for skills.

</details>

<details>
<summary>Python</summary>

`search_faqs` and `search_skills` are calls on `playbooks.client`:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()
question = "do you ship abroad"

print("discovery returns", len(playbooks.discover(question).entries), "entries")

found = playbooks.client.search_faqs(query=question, min_score=0.5, limit=2)
for match in found.items:
    print(match.entry_key, match.version, round(match.score, 2), match.faq.question)
```

```text
discovery returns 0 entries
delivery-times 1 0.66 How long does delivery take and is shipping free?
payment-methods 1 0.62 What payment methods do you accept?
```

Without `min_score`, a search uses the playbook's minimum score for that kind of entry. [Search](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#search) and [Control relevance and result count](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#control-relevance-and-result-count) describe each option.

</details>

### Pin an entry your agent must receive

<details open>
<summary>CLI</summary>

Sometimes your app knows that a turn needs a certain entry, whatever it scores. A late parcel is an example. The skill handles the shopper's parcel, and the shop also wants its standard delivery times in front of the model. "My parcel is late" doesn't return the `delivery-times` FAQ by itself, so the request pins it:

```bash
iris agent-playbooks discover "my parcel is late" --pin-key delivery-times
```

```text
ENTRY KEY                TYPE   VERSION  SCORE   PREVIEW                                                                                                                                               CLASS
-----------------------  -----  -------  ------  ----------------------------------------------------------------------------------------------------------------------------------------------------  ----------
delivery-times           FAQ    1        -       How long does delivery take and is shipping free?                                                                                                     pinned
delivery-issue-handling  SKILL  1        0.7528  Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step.  discovered
```

The pinned entry comes first, with `pinned` in the `CLASS` column and no score. A pin skips the minimum score and the filter, and it still takes one of the request's result slots. A pin has to name a published entry, so a request that pins a missing or a withdrawn entry fails.

</details>

<details>
<summary>Python</summary>

`pin` takes entry keys or entry IDs. The result keeps the pinned entries apart from the matches:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("my parcel is late", pin=["delivery-times"])
for entry in found.pinned:
    print("pinned:", entry.entry_type, entry.entry_key, entry.version)
for entry in found.discovered:
    print("discovered:", entry.entry_type, entry.entry_key, entry.version, round(entry.score, 2))
```

```text
pinned: faq delivery-times 1
discovered: skill delivery-issue-handling 1 0.75
```

`found.entries` lists the pinned entries first, so `found.best` is the first pin. [Pin required knowledge](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/#pin-required-knowledge) covers pins in more detail.

</details>

## Change an answer with a new version

A policy changes: the shop now issues refunds within 3 business days, not 5. The new answer becomes version 2 of the same entry. Agents keep receiving version 1 until a person publishes version 2, and one more command brings version 1 back.

### Add, publish, and roll back a version

<details open>
<summary>CLI</summary>

Write the new answer to a file, and push it. `faqs push` adds a version when a file differs from the entry's latest version, and it doesn't publish:

```bash
sed 's/within 5 business days/within 3 business days/' data/iris/faqs/refund-timing.json > refund-timing-v2.json
iris agent-playbooks faqs push refund-timing-v2.json
```

```text
STATUS   ACTION  ENTRY KEY      VERSION  DETAIL
-------  ------  -------------  -------  ------
APPLIED  APPEND  refund-timing  2
```

The entry has two versions now, and agents still get version 1:

```bash
iris agent-playbooks faqs versions refund-timing
iris agent-playbooks discover "how long until I get my money back"
```

```text
refund-timing  version 2
refund-timing  version 1
ENTRY KEY      TYPE  VERSION  SCORE   PREVIEW                     CLASS
-------------  ----  -------  ------  --------------------------  ----------
refund-timing  FAQ   1        0.8254  When will I get my refund?  discovered
```

A reviewer reads the new version before any agent receives it:

```bash
iris agent-playbooks faqs show refund-timing --version 2
```

```text
When will I get my refund?

Refunds are issued within 3 business days of the returned item reaching our warehouse. Your bank may take a further 3 to 5 business days to show it. You can see the return status, including "received" and "refunded", in your Orders tab.
```

Publish version 2, and the next request gets it:

```bash
iris agent-playbooks faqs publish refund-timing --version 2
iris agent-playbooks discover "how long until I get my money back"
```

```text
published refund-timing version 2
ENTRY KEY      TYPE  VERSION  SCORE   PREVIEW                     CLASS
-------------  ----  -------  ------  --------------------------  ----------
refund-timing  FAQ   2        0.8254  When will I get my refund?  discovered
```

No agent was changed or restarted. If the new answer turns out to be wrong, roll back by publishing version 1 again:

```bash
iris agent-playbooks faqs publish refund-timing --version 1
iris agent-playbooks discover "how long until I get my money back"
```

```text
published refund-timing version 1
ENTRY KEY      TYPE  VERSION  SCORE   PREVIEW                     CLASS
-------------  ----  -------  ------  --------------------------  ----------
refund-timing  FAQ   1        0.8255  When will I get my refund?  discovered
```

Version 2 stays in the entry's history, so you can publish it again later. Remove the file you made with `rm refund-timing-v2.json`.

[Update an answer](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/#update-an-answer) describes the same steps with the API. [Publish a version](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#publish-a-version) shows them in the Redis Cloud console, where **Compare versions** shows what changed between two versions.

</details>

<details>
<summary>Python</summary>

The snippet does the same for another FAQ, `delivery-times`: it adds a version with a shorter delivery time, publishes it, and rolls it back. After each step it asks the playbook what agents receive:

```python
import json
import os
from pathlib import Path

from redis_iris.agent_playbooks import AgentPlaybooks

content_key = os.environ["IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"]
playbooks = AgentPlaybooks.from_env({**os.environ, "IRIS_AGENT_PLAYBOOKS_API_KEY": content_key})
question = "how long does delivery take"

def served() -> str:
    faq = playbooks.discover(question).best_faq
    return f"version {faq.version}: {faq.faq.answer.split('.')[0]}."

entry = next(faq for faq in playbooks.client.list_faqs().items if faq.entry_key == "delivery-times")
faq = json.loads(Path("data/iris/faqs/delivery-times.json").read_text(encoding="utf-8"))
answer = faq["answer"].replace("3 to 5 business days", "2 to 4 business days")

draft = playbooks.client.append_faq_version(
    faq_id=entry.entry_id,
    content={
        "intents": faq["intents"],
        "attributes": faq["attributes"],
        "payload": {"faq": {"question": faq["question"], "answer": answer}},
    },
)
print("added version", draft.version.version)
print("agents get", served())

playbooks.client.publish_faq(faq_id=entry.entry_id, version=draft.version.version)
print("after publishing, agents get", served())

playbooks.client.publish_faq(faq_id=entry.entry_id, version=1)
print("after rolling back, agents get", served())
```

```text
added version 2
agents get version 1: Standard delivery takes 3 to 5 business days from the day your order ships.
after publishing, agents get version 2: Standard delivery takes 2 to 4 business days from the day your order ships.
after rolling back, agents get version 1: Standard delivery takes 3 to 5 business days from the day your order ships.
```

`append_faq_version` adds the version, and `publish_faq` chooses the version that agents receive, for a new version and for a rollback alike.

A skill changes the same way, with `append_skill_version` and `publish_skill`. [Update a skill](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/#update-a-skill) has the example.

</details>

## Propose, review, and publish an FAQ

A shopper asks about a student discount, and the playbook has no entry for it. Your agent can't publish, but its key can file a proposal for a person to review.

### Propose an FAQ

<details open>
<summary>Python</summary>

Your agent files the proposal with the SDK and the agent's key:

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

Filing an identical proposal again returns the existing one, so an agent that proposes the same answer on many turns doesn't fill the inbox.

[Create a proposal](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#create-a-proposal) describes the request, and [Handle an existing candidate](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#handle-an-existing-candidate) describes what the API returns for a duplicate.

</details>

### Review and publish the proposal

<details open>
<summary>CLI</summary>

The reviewer sees the proposal in the playbook's inbox:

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

[Accept and publish](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#accept-and-publish) describes both steps, and [Proposals tab](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#proposals-tab) shows the same review in the Redis Cloud console.

</details>

<details>
<summary>Python</summary>

A review tool of your own can do the same with the content key. The snippet reads each open proposal, accepts it, and publishes the version that the acceptance created:

```python
import os

from redis_iris.agent_playbooks import AgentPlaybooks

content_key = os.environ["IRIS_AGENT_PLAYBOOKS_CONTENT_API_KEY"]
playbooks = AgentPlaybooks.from_env({**os.environ, "IRIS_AGENT_PLAYBOOKS_API_KEY": content_key})
question = "is there a discount for students"

for proposal in playbooks.client.list_proposals(view="INBOX").items:
    candidate = playbooks.client.get_proposal(proposal_id=proposal.proposal_id).action.add.candidate
    print("proposed:", candidate.content.payload.faq.question)

    accepted = playbooks.client.accept_proposal(proposal_id=proposal.proposal_id, expected_revision=proposal.revision)
    created = accepted.result.version_created
    print("accepted as version", created.version, "| agents find:", playbooks.discover(question).best)

    playbooks.client.publish_faq(faq_id=created.entry_id, version=created.version)
    print("published | agents find:", playbooks.discover(question).best.entry_key)
```

```text
proposed: Do you offer a student discount?
accepted as version 1 | agents find: None
published | agents find: student-discount
```

`expected_revision` is the revision the reviewer read, so the playbook refuses the acceptance if the proposal changed in between. After the CLI section the inbox is empty, and the snippet prints nothing.

</details>

### More that a reviewer can do

Accepting is one of several things a reviewer can do with a proposal. Each command takes the proposal's ID from `proposals list`:

| Task                                           | Command                                                |
| ---------------------------------------------- | ------------------------------------------------------ |
| Find the open proposals closest to a question  | `iris agent-playbooks proposals search "<question>"`   |
| Read a proposal's question and answer          | `iris agent-playbooks proposals show <proposal-id>`    |
| Reject a proposal, which moves it to the trash | `iris agent-playbooks proposals dismiss <proposal-id>` |
| Bring a dismissed proposal back to the inbox   | `iris agent-playbooks proposals restore <proposal-id>` |
| Delete a dismissed proposal for good           | `iris agent-playbooks proposals purge <proposal-id>`   |

The product documentation covers the rest of the review:

- **Edit a proposal before you accept it.** A reviewer replaces the proposed question or answer and names the revision they read, so two reviewers can't overwrite each other. [Review and edit a candidate](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#review-and-edit-a-candidate) has the steps.
- **Attach evidence.** A key with the `propose` action can add an observation to an open proposal, such as a passage from a policy document or a conversation in which the question came up. A proposal holds up to 100 evidence records. [Attach evidence](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#attach-evidence) lists the fields.
- **Search before you propose.** An agent or a pipeline searches the open proposals first, and attaches evidence to one that covers the same need.
- **Review a proposal in time.** By default, an open proposal leaves the inbox 30 days after its last change, and a dismissed proposal is deleted 30 days after it was dismissed. [Proposal and evidence limits](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/limits/#proposal-and-evidence-limits) has every deadline.
- **Propose a skill.** A proposal can carry a skill package. `iris agent-playbooks proposals create --entry-type skill <skill-folder>` files one from a skill's folder, and the commands in the table work on it too. [Review skill proposals](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/#review-skill-proposals) shows how a reviewer reads its instructions and files.

## Use the result in your agent

Your agent branches on the kind of the best entry. The kit's `scripts/ask.py` does this for the shop's policy questions: it answers with the best FAQ, and prints the FAQ's entry key, version, and score with the answer.

### Give the result to a model

<details open>
<summary>Python</summary>

When a model writes the reply, your app discovers first and gives the model the result with the user's request. `as_prompt()` writes a discovery result as text for that purpose:

```python
from redis_iris.agent_playbooks import AgentPlaybooks

playbooks = AgentPlaybooks.from_env()

found = playbooks.discover("how long does delivery take")
print(found.as_prompt())
```

```text
Playbook (published), best first:
- FAQ [delivery-times v1] (0.82) How long does delivery take and is shipping free? Standard delivery takes 3 to 5 business days from the day your order ships. Shipping is free on orders of 50 dollars or more; otherwise it is 4.99. Orders placed before 2 pm local time usually ship the same day. You can track every parcel from the Orders tab.
- Skill [delivery-issue-handling v1] (0.72) delivery-issue-handling: Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step.
```

Each line has the entry's key, its version, and its score. An FAQ comes with its answer, and a skill comes with its description only. Add the text to the turn as knowledge for that request. The model answers from the FAQ, or asks for the skill's instructions.

The product documentation builds a complete agent on this pattern. The app discovers with the SDK before the first model call, and stops without a model call when the discovery fails or returns nothing. The model then loads the skill it picks through MCP. [Integrate with an agent](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/agent-integration/) has the programs for the OpenAI Agents SDK and for LangGraph.

The SDK has an async form of each call: `adiscover`, `askill`, and `askill_resource` on `AgentPlaybooks`, and an `_async` suffix on the calls of `playbooks.client`. [Use Python asynchronously](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/quickstart/#use-python-asynchronously) has an example.

> **Tip:** Using a coding agent? Run `npx skills add redis/agent-skills`, and then ask the agent, for example, "Add Redis Agent Playbooks to this app." The agent can add these calls to your own agent's code.

</details>

### Connect an agent over MCP

A playbook also has an MCP endpoint, so an agent or a client that speaks MCP can use it without the SDK. The connection has three settings:

| Setting   | Value                                                                     |
| --------- | ------------------------------------------------------------------------- |
| Transport | Streamable HTTP                                                           |
| Endpoint  | `<playbook-url>/iris/data/v1/agent-playbooks/playbooks/<playbook-id>/mcp` |
| Header    | `Authorization: Bearer <agent-key>`                                       |

`<playbook-url>` and `<playbook-id>` are the values of `IRIS_AGENT_PLAYBOOKS_URL` and `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID` in your `.env`, and the key needs the `read` action. The endpoint offers three tools, which match the three steps of [Find a skill and load it](#find-a-skill-and-load-it):

| Tool               | What it returns                                            |
| ------------------ | ---------------------------------------------------------- |
| `discover_entries` | The published FAQ answers and skill previews for a request |
| `load_skill`       | The instructions of one skill, and the list of its files   |
| `fetch_resource`   | One of a skill's files                                     |

The tools only read. Authoring, publishing, and proposals go through the CLI, the SDK, or the HTTP API. [Connect with MCP](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/mcp/) has a client you can run, and it shows how to read a skill's files as MCP resources.

### Habits that keep a playbook reliable

A few habits keep a playbook reliable as it grows:

- **Send an FAQ's answer as it is, or give it to the model.** Sending it as it is needs no model call. Giving it to the model lets the model fit the approved text to the shopper's situation.
- **Load a skill only when your agent picks it.** The preview is enough to choose. The instructions and the supporting files enter the prompt only for the task that needs them.
- **Keep an entry's ID and its version together.** Load a skill with the pair that one discovery returned. If the load fails because a new version was published in between, discover again once, and load what the new result names.
- **Record the entry key and the version with each answer.** They tell you later which version of a policy a user received.
- **Change an answer with a new version.** Add the version, have a person read it, and publish it. Keep the earlier version for a rollback.
- **Treat the score as similarity.** A score says how close the request is to an entry's text. It doesn't say that the entry is the right one, so test real requests before you change a minimum score.
- **Keep the content key away from your agent.** The agent's key can read and propose. Only the people or the pipeline that publish need the key that can write.
- **Handle a failed call apart from an empty result.** An empty result means the playbook has no entry for the request. A failed call means your agent doesn't know yet, so it shouldn't answer as if no approved answer exists. [Handle request errors](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/limits/#handle-request-errors) lists each error with what your agent does about it. For example, a `403` means the key lacks an action, and a `429` asks your agent to wait before it retries.
- **Read the state before you repeat a write.** A timeout doesn't prove that a create or a new version failed, and a repeated call can add a second entry or version. List the entry first.

## Limits to plan for

A playbook has limits on its content and its requests. These are the defaults that shape how you write entries:

| Limit                                       | Default           |
| ------------------------------------------- | ----------------- |
| Entries in a playbook                       | 10,000            |
| Versions of an entry                        | 100               |
| An FAQ's question                           | 2,048 characters  |
| An FAQ's answer                             | 32,768 characters |
| Intents of an entry                         | 5                 |
| Attributes of an entry                      | 32                |
| A skill's description                       | 1,024 characters  |
| Files in a skill, with `SKILL.md`           | 64                |
| A skill's compressed archive                | 5 MiB             |
| The text of a discovery or a search request | 4,096 characters  |
| Results of one discovery or search          | 50                |
| Open proposals in a playbook                | 5,000             |

A deployment can set lower values. [Service limits and errors](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/limits/) has the full list, with the errors a request can return and the ones that are safe to retry.

## Clean up

<details open>
<summary>CLI</summary>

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

A revoked key can keep working for a short time, until the service's cached authorization expires. The Redis Cloud console has the same actions in the playbook's **Configuration** tab, under [Danger zone](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/#danger-zone): one clears every entry, one clears every proposal, and one deletes the playbook.

</details>

<details>
<summary>Python</summary>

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

`delete_faqs` and `delete_skills` on `playbooks.client` delete up to 100 entries in one call. [Remove content in bulk](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/limits/#remove-content-in-bulk) describes them, and [Withdraw or delete an FAQ](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/#withdraw-or-delete-an-faq) compares a withdrawal with a delete.

</details>

## Next steps

### Product documentation

Each page of the [Agent Playbooks documentation](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/) goes deeper into one part of this tutorial:

| Page                                                                                                           | Read it for                                                                                                      |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| [Overview](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/)                            | What a playbook holds, and a first request                                                                       |
| [Concepts](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/concepts/)                   | Playbooks, actions, entries, versions, publication, discovery, proposals, evidence, and extraction               |
| [Quickstart](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/quickstart/)               | One FAQ from draft to published to updated, in Python, with cURL, and with the CLI                               |
| [Manage FAQs](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-faqs/)             | Writing an answer, publishing, updating, listing, an entry's state, withdrawing, and deleting                    |
| [Manage skills](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/manage-skills/)         | Packaging a skill, uploading, publishing, updating, and loading instructions and files                           |
| [Proposals](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/proposals/)                 | Finding, creating, editing, and accepting proposals, evidence, skill proposals, and extraction from Agent Memory |
| [Retrieval](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/retrieval/)                 | Discovery, pins, the preview budget, search, minimum scores, and filters                                         |
| [MCP](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/mcp/)                             | The playbook's tools and skill files for an MCP client                                                           |
| [Agent integration](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/agent-integration/) | Complete agents with the OpenAI Agents SDK and with LangGraph                                                    |
| [API reference](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/api-reference/)         | Every operation of the HTTP API, and its OpenAPI contract                                                        |
| [Limits and errors](https://redis.io/docs/latest/develop/ai/context-engine/agent-playbooks/limits/)            | Content and request limits, proposal deadlines, error types, and safe retries                                    |
| [Create a playbook](https://redis.io/docs/latest/operate/iris/agent-playbook/create-playbook/)                 | The steps in the Redis Cloud console, the database requirements, and keys                                        |
| [View and manage a playbook](https://redis.io/docs/latest/operate/iris/agent-playbook/manage-playbook/)        | The console's Registry, Proposals, Playground, and Configuration tabs                                            |
| [Self-managed Redis Agent Playbooks](https://redis.io/docs/latest/operate/iris/agent-playbook/self-managed/)   | Agent Playbooks on your own Kubernetes cluster                                                                   |

### More tutorials

- [Getting started with Redis Iris Intent Router](https://redis.io/tutorials/getting-started-with-redis-iris-intent-router/), the capability that decides when a request goes to the playbook
- [Getting started with Redis Iris Agent Memory](https://redis.io/tutorials/getting-started-with-redis-iris-agent-memory/), the capability whose saved conversations a playbook can turn into FAQ proposals
- [Getting started with Redis Iris](https://redis.io/tutorials/getting-started-with-redis-iris/), for the other capabilities and a request that uses them together
