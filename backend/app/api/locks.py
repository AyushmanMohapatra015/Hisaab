"""Per-profile mutual exclusion for a single application event loop."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field


@dataclass
class _Entry:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    users: int = 0


class ProfileLocks:
    """Keep a lock only while its profile has a holder or queued acquirer.

    All access must happen on one event loop. This is process-local coordination;
    multiple application workers still require shared locking.
    """

    def __init__(self):
        self._entries: dict[str, _Entry] = {}

    def __len__(self) -> int:
        return len(self._entries)

    @asynccontextmanager
    async def hold(self, identity: str) -> AsyncIterator[None]:
        entry = self._entries.get(identity)
        if entry is None:
            entry = self._entries[identity] = _Entry()
        # Count before awaiting acquisition so a departing holder cannot remove
        # the lock while another task is queued on that same instance.
        entry.users += 1
        try:
            async with entry.lock:
                yield
        finally:
            entry.users -= 1
            if entry.users == 0:
                del self._entries[identity]
