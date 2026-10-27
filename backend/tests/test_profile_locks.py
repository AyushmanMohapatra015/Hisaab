import asyncio

import pytest

from app.api.locks import ProfileLocks


async def test_inactive_profiles_do_not_accumulate_locks():
    locks = ProfileLocks()
    for index in range(1000):
        async with locks.hold(f"synthetic-{index}"):
            assert len(locks) == 1
        assert len(locks) == 0


async def test_same_profile_waits_until_holder_exits():
    locks = ProfileLocks()
    started, entered = asyncio.Event(), asyncio.Event()

    async def waiter():
        started.set()
        async with locks.hold("worker"):
            entered.set()

    async with locks.hold("worker"):
        task = asyncio.create_task(waiter())
        await started.wait()
        assert not entered.is_set()
        assert len(locks) == 1
    await task
    assert entered.is_set()
    assert len(locks) == 0


async def test_different_profiles_can_enter_concurrently():
    locks = ProfileLocks()

    async def second_profile():
        async with locks.hold("second"):
            assert len(locks) == 2

    async with locks.hold("first"):
        await asyncio.wait_for(second_profile(), timeout=1)
        assert len(locks) == 1
    assert len(locks) == 0


async def test_cancelled_waiter_keeps_holder_lock_registered():
    locks = ProfileLocks()
    started = asyncio.Event()

    async def waiter():
        started.set()
        async with locks.hold("worker"):
            pytest.fail("Cancelled waiter acquired the lock")

    async with locks.hold("worker"):
        task = asyncio.create_task(waiter())
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert len(locks) == 1
    assert len(locks) == 0


async def test_cancelled_holder_releases_waiter_and_registry():
    locks = ProfileLocks()
    acquired, queued = asyncio.Event(), asyncio.Event()

    async def holder():
        async with locks.hold("worker"):
            acquired.set()
            await asyncio.Event().wait()

    async def waiter():
        queued.set()
        async with locks.hold("worker"):
            return "acquired"

    first = asyncio.create_task(holder())
    await acquired.wait()
    second = asyncio.create_task(waiter())
    await queued.wait()
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    assert await asyncio.wait_for(second, timeout=1) == "acquired"
    assert len(locks) == 0


async def test_departing_holder_preserves_queued_lock_for_new_arrival():
    locks = ProfileLocks()
    queued, waiter_entered, release_waiter = (asyncio.Event() for _ in range(3))
    arrivals = []

    async def waiter():
        queued.set()
        async with locks.hold("worker"):
            arrivals.append("waiter")
            waiter_entered.set()
            await release_waiter.wait()

    async def newcomer():
        async with locks.hold("worker"):
            arrivals.append("newcomer")

    async with locks.hold("worker"):
        first = asyncio.create_task(waiter())
        await queued.wait()
    # The queued task has not resumed yet. A newcomer must reuse its lock.
    second = asyncio.create_task(newcomer())
    await waiter_entered.wait()
    await asyncio.sleep(0)
    assert arrivals == ["waiter"]
    assert len(locks) == 1
    release_waiter.set()
    await asyncio.gather(first, second)
    assert arrivals == ["waiter", "newcomer"]
    assert len(locks) == 0


async def test_exception_in_holder_releases_lock():
    locks = ProfileLocks()
    with pytest.raises(ValueError, match="synthetic"):
        async with locks.hold("worker"):
            raise ValueError("synthetic")
    assert len(locks) == 0
    async with locks.hold("worker"):
        assert len(locks) == 1
    assert len(locks) == 0


async def test_cancellation_during_handoff_preserves_next_waiter():
    locks = ProfileLocks()
    first_queued, second_queued = asyncio.Event(), asyncio.Event()

    async def waiter(started):
        started.set()
        async with locks.hold("worker"):
            return "acquired"

    async with locks.hold("worker"):
        first = asyncio.create_task(waiter(first_queued))
        await first_queued.wait()
        second = asyncio.create_task(waiter(second_queued))
        await second_queued.wait()
    # Release has woken the first waiter, but it has not resumed acquisition.
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    assert await asyncio.wait_for(second, timeout=1) == "acquired"
    assert len(locks) == 0
