# Intent Router

**What it does.** Intent Router matches a user's request to one of your intents before your agent spends a model call on routing it. Each intent has a few example phrasings and a target. Iris matches a phrasing it hasn't seen when its meaning is close to an example.

**Example in the sample shop.** "Where is my order", "has my order shipped yet" and "track my package" all match the intent `order_status`, whose target is the order lookup.

**Command to try.** `iris intent-router match "where is my order"`

**How to read the output.** Iris lists the intents that match, best first, each with its score and its target. Your app sends the request to the target, because the Router calls no tools or models itself.

**Values an app reads.** `IRIS_INTENT_ROUTER_URL`, `IRIS_INTENT_ROUTER_ID` and `IRIS_INTENT_ROUTER_API_KEY`.

**Tutorial.** `tutorials/getting-started-with-redis-iris-intent-router/content.md`
