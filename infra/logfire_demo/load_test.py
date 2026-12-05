import asyncio
import random
from collections import Counter

import httpx

BASE_URL = "http://127.0.0.1:8000"

results = Counter()


async def worker(client, requests):

    for _ in range(requests):

        path = random.choices(
            [
                "/jobs",
                "/match",
                "/match?slow=true",
                "/error",
            ],
            weights=[30, 50, 15, 5],
        )[0]

        try:
            response = await client.get(path)

            results[response.status_code] += 1

            print(path, response.status_code)

        except httpx.RequestError:
            results["connection_error"] += 1

        await asyncio.sleep(0.2)


async def main():

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        timeout=10.0,
    ) as client:

        await asyncio.gather(
            *[
                worker(client, 50)
                for _ in range(5)
            ]
        )

    print("Results:", dict(results))


if __name__ == "__main__":
    asyncio.run(main())