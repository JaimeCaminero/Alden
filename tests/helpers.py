from collections.abc import Awaitable


class FakeDatabaseHealth:
    def __init__(self, ready: bool) -> None:
        self.ready = ready
        self.closed = False

    def is_ready(self) -> Awaitable[bool]:
        return self._is_ready()

    async def _is_ready(self) -> bool:
        return self.ready

    def close(self) -> Awaitable[None]:
        return self._close()

    async def _close(self) -> None:
        self.closed = True
