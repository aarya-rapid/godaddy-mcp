from __future__ import annotations

import httpx
from datetime import datetime, timezone
from typing import List, Optional
import asyncio
import random

from helper.config import godaddy_settings

class GoDaddyClient:
    def __init__(self) -> None:
        self.api_key = godaddy_settings.api_key
        self.api_secret = godaddy_settings.api_secret
        self.base_url = godaddy_settings.base_url.rstrip("/")

        self.headers = {
            "Authorization": f"sso-key {self.api_key}:{self.api_secret}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    async def _get(self, path: str, params=None):
        resp = await self._request_with_retry(
            "GET",
            f"{self.base_url}{path}",
            headers=self.headers,
            params=params,
        )
        return resp.json()
    

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        *,
        headers=None,
        params=None,
        json=None,
        max_retry_seconds: float = 30.0,
        base_delay: float = 1.3,
    ):
        start = asyncio.get_event_loop().time()
        attempt = 0

        async with httpx.AsyncClient(timeout=30) as client:
            while True:
                attempt += 1
                try:
                    resp = await client.request(
                        method,
                        url,
                        headers=headers,
                        params=params,
                        json=json,
                    )

                    # success
                    if resp.status_code < 400:
                        return resp

                    # retryable
                    if resp.status_code in (429, 500, 502, 503, 504):
                        pass
                    else:
                        resp.raise_for_status()

                except Exception:
                    pass

                elapsed = asyncio.get_event_loop().time() - start
                if elapsed >= max_retry_seconds:
                    raise RuntimeError(
                        f"Retry timeout after {attempt} attempts ({elapsed:.2f}s)"
                    )

                delay = base_delay * (attempt ** 1.3)
                delay += random.uniform(0, 0.6)

                await asyncio.sleep(delay)


    # ---------------------------
    #  DOMAIN AVAILABILITY (SINGLE)
    # ---------------------------
    async def check_availability(self, domain: str) -> dict:
        """
        Docs:
        GET /v1/domains/available?domain=example.com
        """
        data = await self._get(
            "/v1/domains/available",
            params={"domain": domain, "checkType": "FAST"},
        )

        # Normalize response slightly
        return {
            "domain": domain,
            "available": data.get("available", False),
            "currency": data.get("currency"),
            "price": data.get("price")/1000000.0 if data.get("price") else None,
        }

    # ---------------------------
    #  DOMAIN AVAILABILITY (BULK)
    # ---------------------------
    async def check_availability_bulk(self, domains: List[str]) -> dict:
        if not domains:
            return {}

        url = f"{self.base_url}/v1/domains/available"
        
        params = {
            "checkType": "FAST"
        }

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                url,
                headers=self.headers,
                params=params,
                json=domains    # <-- RAW ARRAY. THIS IS THE CORRECT FORMAT
            )

            try:
                resp.raise_for_status()
            except Exception:
                print("==== GoDaddy Bulk Error ====")
                print("Status:", resp.status_code)
                print("Body:", resp.text)
                print("============================")
                raise

            return resp.json()
        

    # ---------------------------
    #  PURCHASE DOMAIN 
    # ---------------------------
    async def purchase_domain(
        self,
        domain: str,
        period: int = 1,
        privacy: bool = False,
        renew_auto: bool = True,
        contacts: Optional[dict] = None,
        agreed_by: str = "127.0.0.1",
    ):
        url = f"{self.base_url}/v1/domains/purchase"

        if not contacts:
            # Default SAFE test contacts — OTE allows this
            contacts = {
                "nameFirst": "Test",
                "nameLast": "User",
                "email": "test@example.com",
                "phone": "+1.4805058800",
                "addressMailing": {
                    "address1": "123 Test St",
                    "city": "Pune",
                    "state": "MH",
                    "postalCode": "411001",
                    "country": "IN"
                }
            }

        payload = {
            "consent": {
                "agreedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "agreedBy": agreed_by,
                "agreementKeys": [
                    "DNRA"      # Required GoDaddy domain agreement
                ]
            },
            "contactAdmin": contacts,
            "contactBilling": contacts,
            "contactRegistrant": contacts,
            "contactTech": contacts,
            "domain": domain,
            "period": period,
            "privacy": privacy,
            "renewAuto": renew_auto,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                url,
                headers=self.headers,
                json=payload
            )

            try:
                resp.raise_for_status()
            except Exception:
                print("==== GoDaddy Purchase Error ====")
                print("Status:", resp.status_code)
                print("Body:", resp.text)
                print("===============================")
                raise

            return resp.json()
