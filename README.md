# Ijol Waste Route — a GenLayer Intelligent Contract

Ijol Waste Route decides where a piece of waste may safely go in the
submitter's country: HAZARDOUS, COMPOST, RECYCLE, REUSE, or REJECT.

A resident registers an item with its material, condition, country and
a public evidence URL. Validators independently read the evidence and
judge the safest route with an LLM; consensus requires the same route
and hazard flag from an independent re-execution. Deterministic
guardrails then apply and can only make the route stricter: hazardous
material can never become REUSE or COMPOST, meat/fish organics can
never become animal feed, and contaminated items can never be swapped.

## Why GenLayer

"Can this be reused?" depends on condition, contamination and local
rules, which live in photos and web pages, not deterministic state. A
single classifier can be fooled by a flattering photo. Optimistic
Democracy lets many validators read the same evidence and agree, while
the safety guardrails stay deterministic and auditable on-chain.

## Interface

- `register_item(item, material, condition, country, evidence_url)`
  judges and stores the route, returns the item id.
- `get_item(item_id)` returns the full JSON record.
- `get_route(item_id)` returns just the final route.
- `get_count()` returns how many items were routed.

## Tests

`python3 tests/test_guardrails.py` — deterministic guardrail tests.

Original design by Rivalisme (Unuser), adapted from Ijol, a local
waste-swap app built for Arbiter Hacks, rebuilt as a GenLayer
primitive. Built from a phone, after work, with AI as the only team.
