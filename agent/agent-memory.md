# Agent Memory

**What it does.** Agent Memory keeps your agent's conversations outside the app, and it keeps the facts worth remembering about each user. Iris pulls those facts from each conversation in the background. When your agent asks, Iris returns only the facts that fit the request.

**Example in the sample shop.** A shopper says she wears a size 8, prefers gray and navy, and wants no leather products. Later your agent asks what shoe size and colors she prefers, and Iris returns those facts, so she doesn't repeat them.

**Commands to try.** `python scripts/try_memory.py save`, then `python scripts/try_memory.py recall`. Iris pulls the facts out in the background, so tell the person that `recall` can take a few minutes to show them.

**How to read the output.** `save` prints the conversation it stored. `recall` prints the facts that fit the question, ready to put in a prompt.

**Values an app reads.** `IRIS_AGENT_MEMORY_URL`, `IRIS_AGENT_MEMORY_STORE_ID` and `IRIS_AGENT_MEMORY_API_KEY`. The agent key can read every user's memories, so your app sets the owner of each request from the signed-in user.

**Tutorial.** `tutorials/getting-started-with-redis-iris-agent-memory/content.md`
