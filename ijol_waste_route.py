# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import json


class IjolWasteRoute(gl.Contract):
    """
    Ijol Waste Route: an Intelligent Contract that decides where a
    piece of waste may safely go in the submitter's country.

    A resident registers an item (what it is, its material, its
    condition, country, and a public evidence URL such as a photo
    page or local rule page). Validators independently read the
    evidence and judge the safest route with an LLM. Consensus
    requires the same route and the same hazard flag from an
    independent re-execution. Deterministic guardrails then apply
    on top of the judged route and can only make it stricter:

      HAZARDOUS  - batteries, chemicals, medical, e-waste, oil
      COMPOST    - food and garden organics, never meat to feed
      RECYCLE    - clean paper, metal, glass, rigid plastic
      REUSE      - intact items another person can use as-is
      REJECT     - contaminated or unidentifiable, do not swap

    Guardrails: hazardous material can never become REUSE or
    COMPOST; meat/fish organics can never become animal feed
    (they route to COMPOST or REJECT); a contaminated item can
    never become REUSE. The judged route is advisory input, the
    guardrails are law.

    Why GenLayer: "can this be reused?" depends on condition,
    contamination and local rules, which live in photos and web
    pages, not in deterministic state. A single classifier can be
    fooled by a flattering photo. Optimistic Democracy lets many
    validators read the same evidence and agree, while the safety
    guardrails stay deterministic and auditable.

    Original design by Rivalisme (Unuser), adapted from Ijol, a
    local waste-swap app built for Arbiter Hacks, rebuilt as a
    GenLayer primitive. Built from a phone, after work.
    """

    # item id (string) -> JSON record
    items: TreeMap[str, str]
    item_count: u256

    HAZARD_WORDS = (
        "battery", "batteries", "chemical", "paint", "solvent",
        "medical", "syringe", "e-waste", "electronic waste",
        "used oil", "motor oil", "pesticide", "asbestos",
    )
    MEAT_WORDS = ("meat", "fish", "chicken bone", "seafood")
    CONTAMINATED_WORDS = (
        "contaminated", "mouldy", "moldy", "soaked in oil",
        "chemical-soaked", "rotten",
    )

    def __init__(self):
        self.item_count = u256(0)

    # ---------- deterministic guardrails ----------

    def _contains(self, text: str, words) -> bool:
        low = text.lower()
        for w in words:
            if w in low:
                return True
        return False

    def _guard(self, route: str, hazard: bool, description: str) -> str:
        """Stricten a judged route. Never loosens it."""
        if hazard or self._contains(description, self.HAZARD_WORDS):
            return "HAZARDOUS"
        if self._contains(description, self.CONTAMINATED_WORDS):
            if route in ("REUSE", "RECYCLE"):
                return "REJECT"
        if self._contains(description, self.MEAT_WORDS):
            # Meat/fish organics: compost or reject, never feed/reuse.
            if route in ("REUSE", "RECYCLE"):
                return "COMPOST"
        if route not in ("HAZARDOUS", "COMPOST", "RECYCLE", "REUSE", "REJECT"):
            return "REJECT"
        return route

    # ---------- public write ----------

    @gl.public.write
    def register_item(
        self,
        item: str,
        material: str,
        condition: str,
        country: str,
        evidence_url: str,
    ) -> str:
        """Register waste and judge its safest route.

        evidence_url: public page/photo evidence validators can read.
        Returns the item id; read the verdict with get_item.
        """
        if len(item) < 3 or len(evidence_url) < 10:
            raise gl.vm.UserError("item and evidence_url are required")
        description = f"{item} {material} {condition}"

        def leader_fn() -> str:
            page = gl.nondet.web.render(evidence_url, mode="text")
            prompt = (
                "You are routing household waste safely.\n"
                f"Item: {item}\nMaterial: {material}\n"
                f"Condition: {condition}\nCountry: {country}\n"
                "Evidence page text (truncated):\n"
                f"{page[:4000]}\n\n"
                "Choose the safest route. Reply with JSON only: "
                '{"route": "HAZARDOUS" or "COMPOST" or "RECYCLE" or '
                '"REUSE" or "REJECT", "hazard": true or false}. '
                "Batteries, chemicals, medical waste and e-waste are "
                "always HAZARDOUS. Contaminated items are REJECT."
            )
            return gl.nondet.exec_prompt(prompt)

        def validator_fn(leader_result) -> bool:
            if not isinstance(leader_result, gl.vm.Return):
                return False
            try:
                leader = json.loads(leader_result.calldata)
            except Exception:
                return False
            mine = json.loads(leader_fn())
            return (
                leader.get("route") == mine.get("route")
                and bool(leader.get("hazard")) == bool(mine.get("hazard"))
                and leader.get("route")
                in ("HAZARDOUS", "COMPOST", "RECYCLE", "REUSE", "REJECT")
            )

        result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        judged = json.loads(result)
        route = self._guard(
            str(judged.get("route", "REJECT")),
            bool(judged.get("hazard", False)),
            description,
        )
        item_id = str(int(self.item_count))
        self.item_count = u256(int(self.item_count) + 1)
        record = {
            "owner": str(gl.message.sender_address),
            "item": item,
            "material": material,
            "condition": condition,
            "country": country,
            "evidence_url": evidence_url,
            "judged_route": str(judged.get("route", "REJECT")),
            "route": route,
            "hazard": bool(judged.get("hazard", False)),
        }
        self.items[item_id] = json.dumps(record, sort_keys=True)
        return item_id

    # ---------- public view ----------

    @gl.public.view
    def get_item(self, item_id: str) -> str:
        return self.items.get(item_id, "")

    @gl.public.view
    def get_route(self, item_id: str) -> str:
        raw = self.items.get(item_id, "")
        if raw == "":
            return ""
        return json.loads(raw)["route"]

    @gl.public.view
    def get_count(self) -> u256:
        return self.item_count
