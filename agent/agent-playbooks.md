# Agent Playbooks

**What it does.** Agent Playbooks holds the answers (FAQs) and procedures (skills) that the shop approved. Your agent looks them up by meaning. A person publishes the version that agents receive, so every shopper hears the same policy, and your agent can send an FAQ's answer without calling a model.

**Example in the sample shop.** A shopper asks "how long until I get my money back", and Iris returns the FAQ `refund-timing`, which is stored under a different question. A shopper writes "my parcel is late", and Iris returns the skill `delivery-issue-handling`.

**Command to try.** `iris agent-playbooks discover "how long until I get my money back"`

**How to read the output.** Iris lists the published entries that match, best first, each with its score and its version. The list shows an FAQ's question, and `iris agent-playbooks faqs show refund-timing` prints its answer. When the list is empty, your agent hands the request to the model.

**Values an app reads.** `IRIS_AGENT_PLAYBOOKS_URL`, `IRIS_AGENT_PLAYBOOKS_PLAYBOOK_ID` and `IRIS_AGENT_PLAYBOOKS_API_KEY`. Give your agent only the agent key. The content key can publish entries, so it stays with the people who approve answers.

**Tutorial.** `tutorials/getting-started-with-redis-iris-agent-playbooks/content.md`
