# Context Gateway

**What it does.** Context Gateway gives your agent one MCP endpoint and one key for all its tools. A Context Surface on the Gateway turns records in a Redis database into read-only tools, so your team writes and hosts no MCP server for them.

**Example in the sample shop.** The Gateway has one Context Surface over the shop's products, customers, orders, order lines and shipments. Your agent gets tools such as `shop__get_shipment_by_id`.

**Command to try.** `iris context-gateway tools call shop__get_shipment_by_id --arg id=shp-0001`

**How to read the output.** Iris returns the whole record of shipment `shp-0001` as JSON.

**Values an app reads.** `IRIS_CONTEXT_GATEWAY_URL`, `IRIS_CONTEXT_GATEWAY_ID` and `IRIS_CONTEXT_GATEWAY_API_KEY`. The agent key can read every record on the Gateway, so your app puts the signed-in customer's ID into each tool's arguments, and each shopper sees only their own orders.

**Tutorial.** `tutorials/getting-started-with-redis-iris-context-gateway/content.md`
