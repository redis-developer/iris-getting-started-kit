---
name: delivery-issue-handling
description: "Handle a late, stuck, or missing delivery: tell the shopper where the parcel is from live shipment records, and apply the shop's approved next step."
---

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
