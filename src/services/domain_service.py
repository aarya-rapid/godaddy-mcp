from __future__ import annotations
import re
from typing import List, Optional

from services.godaddy_client import GoDaddyClient

DEFAULT_TLDS = [
    ".com", ".ai", ".io", ".app",
    ".dev", ".co", ".net", ".org"
]

PREFIXES = ["", "get", "try"]
SUFFIXES = ["", "app", "ai"]


def _normalize_query(q: str) -> str:
    q = q.lower().strip()
    q = re.sub(r"[^a-z0-9 ]+", "", q)
    return q.replace(" ", "")


def _closeness_score(domain: str, base: str) -> int:
    """
    Lower score = closer to query
    """
    name = domain.split(".", 1)[0]

    # exact match
    if name == base:
        return 0

    score = abs(len(name) - len(base))

    if name.startswith(base):
        score += 1
    if name.endswith(base):
        score += 1

    for pre in PREFIXES:
        if pre and name.startswith(pre):
            score += 2

    for suf in SUFFIXES:
        if suf and name.endswith(suf):
            score += 2

    return score

    
def _normalize_godaddy_prices(raw: dict) -> dict:
    """
    GoDaddy returns prices in micros (1e6).
    This converts them to standard float dollars.
    """
    if not raw or "domains" not in raw:
        return raw

    for d in raw["domains"]:
        price = d.get("price")
        if price is None:
            continue

        try:
            d["price"] = float(price) / 1000000.0
        except Exception:
            # leave untouched if unexpected format
            pass

    return raw



class DomainService:
    def __init__(self, client: GoDaddyClient | None = None) -> None:
        self._client = client or GoDaddyClient()

    # ----------------------------------
    # BASIC CHECKS
    # ----------------------------------
    async def check_domain(self, domain: str) -> dict:
        return await self._client.check_availability(domain)

    async def check_domains(self, domains: List[str]) -> dict:
        return await self._client.check_availability_bulk(domains)

    # ----------------------------------
    # SEARCH DOMAIN CANDIDATES
    # ----------------------------------
    def _build_domains(
        self,
        query: str,
        tlds: Optional[List[str]],
    ) -> List[str]:

        base = _normalize_query(query)
        if not base:
            return []

        tlds_final = tlds or DEFAULT_TLDS
        tlds_final = [
            t if t.startswith(".") else f".{t}"
            for t in tlds_final
        ]

        labels = {
            f"{pre}{base}{suf}"
            for pre in PREFIXES
            for suf in SUFFIXES
        }

        domains = [
            f"{label}{tld}"
            for label in labels
            for tld in tlds_final
        ]

        return sorted(set(domains))

    # ----------------------------------
    # SEARCH + RETURN RAW AVAILABILITY
    # ----------------------------------
    async def search_domains(
        self,
        query: str,
        tlds: Optional[List[str]] = None,
        max_results: int = 50,
    ) -> dict:

        domains = self._build_domains(query, tlds)

        if max_results and max_results > 0:
            domains = domains[:max_results]

        if not domains:
            return {
                "query": query,
                "domains_checked": 0,
                "raw": {},
            }

        raw = await self._client.check_availability_bulk(domains)

        domains_reply = raw.get("domains", [])

        raw = _normalize_godaddy_prices(raw)

        return {
            "query": query,
            "domains_requested": len(domains),
            "domains_checked": len(domains_reply),
            "raw": raw,
        }

    # ----------------------------------
    # SEARCH UNDER BUDGET
    # ----------------------------------
    async def search_domains_under_budget(
        self,
        query: str,
        budget: float,
        count: int,
        tlds: Optional[List[str]] = None,
    ) -> dict:

        base_query = _normalize_query(query)

        base = await self.search_domains(query, tlds)
        raw = base["raw"]

        domains = raw.get("domains", [])

        priced = []

        for d in domains:
            if "domain" not in d or "price" not in d:
                continue

            try:
                price = float(d["price"]) 
            except Exception:
                continue

            priced.append({
                "domain": d["domain"],
                "price": price,
                "currency": d.get("currency", "USD"),
                "available": d.get("available", False),
                "closeness": _closeness_score(d["domain"], base_query),
            })

        if not priced:
            return {
                "query": query,
                "budget": budget,
                "requested_count": count,
                "found_count": 0,
                "total_price": 0.0,
                "feasible": False,
                "min_possible_total": None,
                "selected_domains": [],
            }

        priced.sort(key=lambda x: (x["price"], x["closeness"]))

        cheapest_n = priced[:count]
        min_possible_total = sum(item["price"] for item in cheapest_n)

        selected = []
        total = 0.0

        for item in priced:
            if len(selected) >= count:
                break

            if total + item["price"] > budget:
                continue

            selected.append(item)
            total += item["price"]

        feasible = len(selected) == count

        return {
            "query": query,
            "budget": float(budget),
            "requested_count": count,
            "found_count": len(selected),
            "total_price": total,
            "feasible": feasible,
            "min_possible_total": min_possible_total,
            "selected_domains": selected,
        }


    # ----------------------------------
    # PURCHASE DOMAIN
    # ----------------------------------
    async def purchase_domain(
        self,
        domain: str,
        period: int = 1,
        privacy: bool = False,
        renew_auto: bool = True,
        contacts: Optional[dict] = None,
        agreed_by: str = "127.0.0.1",
    ):
        result = await self._client.purchase_domain(
            domain=domain,
            period=period,
            privacy=privacy,
            renew_auto=renew_auto,
            contacts=contacts,
            agreed_by=agreed_by,
        )

        return {
            "success": True,
            "domain": domain,
            "period": period,
            "privacy": privacy,
            "renew_auto": renew_auto,
            "raw": result,
        }

