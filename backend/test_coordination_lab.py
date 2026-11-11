import asyncio

import pytest

from coordination_lab import coordinate


@pytest.mark.asyncio
async def test_workers_exchange_bound_handoff_in_distinct_processes():
    result = await coordinate()
    assert result["receipt"]["allowed"] is True
    assert result["handoff"]["request_id"] == result["receipt"]["request_id"]
    assert result["handoff"]["allocator_pid"] != result["receipt"]["reviewer_pid"]
    assert result["receipt"]["actual_dispatch"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("case", [{"confirmed": False}, {"mismatch": True}, {"expired": True}])
async def test_handoff_preconditions_deny(case):
    assert (await coordinate(**case))["receipt"]["allowed"] is False


@pytest.mark.asyncio
async def test_deadline_cancels_coordination():
    with pytest.raises(TimeoutError):
        await coordinate(deadline=0.05)