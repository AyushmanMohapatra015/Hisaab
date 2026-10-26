import asyncio
import random
import time

import httpx

from .credits import CallBudget
from .errors import SpeechError


class Transport:
    def __init__(self, client: httpx.AsyncClient, budget: CallBudget, sleep=asyncio.sleep):
        self.client, self.budget, self.sleep = client, budget, sleep
        self.failures = 0
        self.open_until = 0.0

    async def post(self, path: str, **kwargs) -> httpx.Response:
        if time.monotonic() < self.open_until:
            raise SpeechError("circuit_open")
        final_error = SpeechError("provider_unavailable")
        for attempt in range(3):
            self.budget.reserve()
            try:
                response = await self.client.post(path, timeout=15, **kwargs)
                if response.is_success:
                    self.failures = 0
                    return response
                final_error = SpeechError("provider_error", response.status_code)
                if response.status_code not in {429, 500, 503}:
                    break
            except (httpx.TimeoutException, httpx.NetworkError):
                final_error = SpeechError("provider_timeout")
            if attempt < 2:
                await self.sleep(0.5 * 2**attempt + random.uniform(0, 0.15))
        self.failures += 1
        if self.failures >= 5:
            self.open_until = time.monotonic() + 60
        raise final_error
