from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from typing import List, Optional, Dict


from services.domain_service import DomainService


mcp = FastMCP("godaddy-domains", json_response=True)
_service = DomainService()


@mcp.tool()
async def check_domain_availability(domain: str) -> dict:
    """
    Check availability for a single domain on GoDaddy.
    Returns normalized availability + price.
    """
    return await _service.check_domain(domain)


@mcp.tool()
async def check_domains_availability(domains: List[str]) -> dict:
    """
    Bulk check domain availability (up to GoDaddy API limit).
    Returns raw GoDaddy JSON.
    """
    return await _service.check_domains(domains)


@mcp.tool()
async def search_domains(
    query: str,
    tlds: List[str] = [],
    max_results: int = 50,
) -> dict:
    """
    Generates domain ideas based on the query and checks
    their availability status in bulk.
    """
    return await _service.search_domains(
        query=query,
        tlds=tlds or None,
        max_results=max_results,
    )


@mcp.tool()
async def search_domains_under_budget(
    query: str,
    budget: float,
    count: int,
    tlds: List[str] = [],
) -> dict:
    """
    Searches domains & selects available ones under a given budget.
    """
    return await _service.search_domains_under_budget(
        query=query,
        budget=budget,
        count=count,
        tlds=tlds or None,
    )

@mcp.tool()
async def purchase_domain(
    domain: str,
    period: int = 1,
    privacy: bool = False,
    renew_auto: bool = True,
    agreed_by: str = "127.0.0.1",
    contacts: Optional[Dict] = None,
) -> dict:
    """
    Purchase a domain using GoDaddy API (OTE Sandbox Safe)

    NOTE:
    - In OTE this does NOT charge real money
    - In production this WILL BUY A DOMAIN
    - Uses default test contact profile if none provided
    """

    return await _service.purchase_domain(
        domain=domain,
        period=period,
        privacy=privacy,
        renew_auto=renew_auto,
        agreed_by=agreed_by,
        contacts=contacts,
    )
