import asyncio
import time
import os
import random
import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GODADDY_API_KEY", "")
API_SECRET = os.getenv("GODADDY_API_SECRET", "")

if not API_KEY or not API_SECRET:
    raise RuntimeError("Set GODADDY_API_KEY and GODADDY_API_SECRET in .env")

BASE_URL = "https://api.ote-godaddy.com/v1/domains/available"

# 👇 Edit this list to scale to 20 / 50 / 100 domains easily
DOMAINS = [
    f"rapidinnovationtest{i}.com"
    for i in range(1, 51)
]

HEADERS = {
    "Authorization": f"sso-key {API_KEY}:{API_SECRET}",
    "Content-Type": "application/json",
    "Accept": "application/json"
}


async def call_with_retry(client, domain, max_retry_seconds=30.0):
    """
    Calls GoDaddy API with:
    - retry on 429 / 5xx
    - exponential backoff + jitter
    - total max time control
    """

    params = {
        "domain": domain,
        "checkType": "FAST"
    }

    start = time.perf_counter()
    attempt = 0

    while True:
        attempt += 1
        try:
            r = await client.get(BASE_URL, headers=HEADERS, params=params)

            # Success
            if r.status_code < 400:
                return {
                    "domain": domain,
                    "ok": True,
                    "status": r.status_code,
                    "attempts": attempt,
                    "elapsed_sec": round(time.perf_counter() - start, 2),
                }

            # Retryable
            if r.status_code in (429, 500, 502, 503, 504):
                pass
            else:
                return {
                    "domain": domain,
                    "ok": False,
                    "status": r.status_code,
                    "attempts": attempt,
                    "elapsed_sec": round(time.perf_counter() - start, 2),
                }

        except Exception as e:
            # treat network hiccups as retryable
            pass

        # timeout guard
        elapsed = time.perf_counter() - start
        if elapsed >= max_retry_seconds:
            return {
                "domain": domain,
                "ok": False,
                "status": "TIMEOUT",
                "attempts": attempt,
                "elapsed_sec": round(elapsed, 2),
            }

        # exponential backoff + jitter
        delay = (1.3 * (attempt ** 1.3)) + random.uniform(0, 0.6)
        await asyncio.sleep(delay)


async def burst(round_no: int, concurrency: int):
    async with httpx.AsyncClient() as client:
        targets = DOMAINS[:concurrency]
        tasks = [call_with_retry(client, d) for d in targets]

        results = await asyncio.gather(*tasks)

        print(f"\n=== ROUND {round_no} | concurrency={concurrency} ===")
        for r in results:
            print(r)

        success = len([r for r in results if r["ok"]])
        print(f"Summary: {success}/{len(results)} succeeded")


async def main(rounds=1, concurrency=10):
    for i in range(1, rounds + 1):
        await burst(i, concurrency)
        await asyncio.sleep(2)


if __name__ == "__main__":
    # tune these freely
    ROUNDS = 3
    CONCURRENCY = 50   # try 5 → 10 → 20 → 50 

    asyncio.run(main(rounds=ROUNDS, concurrency=CONCURRENCY))
