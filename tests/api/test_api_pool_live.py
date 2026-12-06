"""api/pool.py for live windows (§4.9): tagged window jobs (run_window) and slot(wait_s).

Real spawned workers with ScriptedAnalyzer (tests/api/_analyzers.py): a window job's sample rate picks its
command (WINDOW_COMMANDS). The helpers are those of test_api_pool.py, which stays unchanged.
"""
from __future__ import annotations

import asyncio
import functools
import sys
import time

import pytest

from api.analyzer import AnalyzerUnavailable
from api.pool import (NEEDS_SELECTOR_LOOP, AnalysisPool, AnalyzerFailed, JobState, PoolBusy, PoolUnavailable,
                      WorkerLost)
from tests.api._analyzers import WINDOW_P, FakeAnalyzer, started
from tests.api.test_api_pool import (TIMEOUT_S, analyze, assert_invariant, assert_reaped, control,  # noqa: F401
                                     job_file, run, started_pool, until)

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason=NEEDS_SELECTOR_LOOP)

PCM = b"\x00\x01" * 32000
OK_RATE, HANG, EXIT, ERROR, UNAVAILABLE, BAD_REPLY, WAIT, DROPPED = 16000, 8001, 8002, 8003, 8004, 8005, 8006, 8007


async def window(pool: AnalysisPool, rate: int = OK_RATE, timeout_s: float = TIMEOUT_S, wait_s: float | None = None):
    async with pool.slot(wait_s) as job:
        return await pool.run_window(job, PCM, rate, timeout_s)


# --- run_window -----------------------------------------------------------------------------------

def test_a_window_job_returns_p_or_none(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            assert await window(pool) == WINDOW_P
            assert await window(pool, DROPPED) is None
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0}
        finally:
            await pool.close()
    run(main())


def test_window_timeout_kills_and_replaces_the_worker(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            async with pool.slot() as job:
                with pytest.raises(TimeoutError):
                    await pool.run_window(job, PCM, HANG, 1)
                assert job.state is JobState.RETIRED
                assert_reaped(job.worker)  # before the exception left run_window()
                hung = job.worker.pid
            assert_invariant(pool)
            await until(lambda: pool.counts()["idle"] == 1)
            assert hung not in pool.worker_pids()
            assert await window(pool) == WINDOW_P
        finally:
            await pool.close()
    run(main())


def test_window_worker_death_is_worker_lost_and_replaced(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            (before,) = pool.worker_pids()
            with pytest.raises(WorkerLost):
                await window(pool, EXIT)
            assert_invariant(pool)
            await until(lambda: pool.counts()["idle"] == 1)
            assert before not in pool.worker_pids()
            assert await window(pool) == WINDOW_P
        finally:
            await pool.close()
    run(main())


def test_window_errors_keep_the_worker(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            before = pool.worker_pids()
            with pytest.raises(AnalyzerFailed) as caught:
                await window(pool, ERROR)
            assert "analyzer error for the test" in caught.value.worker_traceback
            with pytest.raises(AnalyzerUnavailable):
                await window(pool, UNAVAILABLE)
            with pytest.raises(AnalyzerFailed) as bad:
                await window(pool, BAD_REPLY)  # a reply that is not None or a probability
            assert "unexpected worker reply 'ok' to a window job" in bad.value.worker_traceback
            assert pool.worker_pids() == before and pool.counts()["idle"] == 1
        finally:
            await pool.close()
    run(main())


def test_window_and_file_jobs_share_one_worker(control, tmp_path):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            before = pool.worker_pids()
            assert await window(pool) == WINDOW_P
            assert (await analyze(pool, job_file(tmp_path, "f"))).model_version == "mock"
            assert await window(pool, DROPPED) is None
            assert pool.worker_pids() == before
            assert len(started(control)) == 3
        finally:
            await pool.close()
    run(main())


def test_one_job_per_slot_across_kinds(control, tmp_path):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            async with pool.slot() as job:
                await pool.run(job, job_file(tmp_path, "f"), TIMEOUT_S)
                with pytest.raises(RuntimeError, match="one job per slot"):
                    await pool.run_window(job, PCM, OK_RATE, TIMEOUT_S)
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0}
        finally:
            await pool.close()
    run(main())


def test_cancelled_window_job_kills_its_worker(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            (worker,) = pool._idle
            task = asyncio.create_task(window(pool, HANG))
            await until(lambda: len(started(control)) == 1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert_reaped(worker)
            assert_invariant(pool)
            await until(lambda: pool.counts()["idle"] == 1)
        finally:
            await pool.close()
    run(main())


def test_an_unknown_job_kind_is_an_error_reply_and_the_worker_stays(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            before = pool.worker_pids()
            for message in (("weird", 1), "a bare path"):
                async with pool.slot() as job:
                    kind, payload = await pool._exchange(job, message, TIMEOUT_S)
                assert kind == "error" and "unknown job kind" in payload
            assert pool.worker_pids() == before
            assert await window(pool) == WINDOW_P
        finally:
            await pool.close()
    run(main())


def test_the_mock_refuses_window_jobs(control):
    async def main():
        pool = AnalysisPool(functools.partial(FakeAnalyzer), size=1, start_timeout_s=30)
        await pool.start()
        try:
            with pytest.raises(AnalyzerUnavailable):
                await window(pool)
            assert pool.counts()["idle"] == 1
        finally:
            await pool.close()
    run(main())


# --- slot(wait_s) -----------------------------------------------------------------------------------

async def hold(pool: AnalysisPool):
    """Take the only worker without a job; return the context manager to release it later."""
    manager = pool.slot()
    await manager.__aenter__()
    return manager


def test_without_wait_s_a_full_pool_is_busy_at_once(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            held = await hold(pool)
            begin = time.monotonic()
            with pytest.raises(PoolBusy):
                async with pool.slot():
                    pass
            assert time.monotonic() - begin < 0.5
            assert not pool._waiters
            await held.__aexit__(None, None, None)
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0}
        finally:
            await pool.close()
    run(main())


def test_a_waiter_gets_a_freed_worker(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            busy = asyncio.create_task(window(pool, WAIT))
            await until(lambda: len(started(control)) == 1)
            waiting = asyncio.create_task(window(pool, wait_s=20))
            await until(lambda: len(pool._waiters) == 1)
            (control / "release").touch()
            assert await busy == WINDOW_P
            assert await waiting == WINDOW_P
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0} and not pool._waiters
        finally:
            await pool.close()
    run(main())


def test_a_waiter_is_busy_at_its_deadline(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            held = await hold(pool)
            begin = time.monotonic()
            with pytest.raises(PoolBusy):
                await window(pool, wait_s=0.5)
            assert 0.5 <= time.monotonic() - begin < 5
            assert not pool._waiters
            await held.__aexit__(None, None, None)
            assert_invariant(pool)
        finally:
            await pool.close()
    run(main())


def test_no_reservation_an_upload_takes_the_freed_worker_and_the_waiter_keeps_waiting(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            first = await hold(pool)
            waiting = asyncio.create_task(window(pool, wait_s=20))
            await until(lambda: len(pool._waiters) == 1)
            await first.__aexit__(None, None, None)  # frees the worker and wakes the waiter...
            upload = await hold(pool)  # ...but the upload takes it first, with no await in between
            await asyncio.sleep(0.3)
            assert not waiting.done() and len(pool._waiters) == 1  # woken, found none, waiting again
            assert pool.counts() == {"idle": 0, "held": 1, "restarting": 0}
            await upload.__aexit__(None, None, None)
            assert await waiting == WINDOW_P
        finally:
            await pool.close()
    run(main())


def test_no_reservation_the_waiter_is_busy_if_the_upload_keeps_the_worker_past_the_deadline(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            first = await hold(pool)
            begin = time.monotonic()
            waiting = asyncio.create_task(window(pool, wait_s=1.0))
            await until(lambda: len(pool._waiters) == 1)
            await first.__aexit__(None, None, None)
            upload = await hold(pool)
            with pytest.raises(PoolBusy):
                await waiting
            assert time.monotonic() - begin >= 1.0
            await upload.__aexit__(None, None, None)
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0}
        finally:
            await pool.close()
    run(main())


def test_a_cancelled_waiter_holds_no_worker(control):
    async def main():
        pool = await started_pool(control, size=1)
        try:
            held = await hold(pool)
            waiting = asyncio.create_task(window(pool, wait_s=20))
            await until(lambda: len(pool._waiters) == 1)
            waiting.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiting
            assert not pool._waiters
            assert pool.counts() == {"idle": 0, "held": 1, "restarting": 0}
            assert_invariant(pool)
            await held.__aexit__(None, None, None)
            assert pool.counts() == {"idle": 1, "held": 0, "restarting": 0}
            assert await window(pool) == WINDOW_P
        finally:
            await pool.close()
    run(main())


def test_a_pool_closing_during_the_wait_is_unavailable_at_once(control):
    async def main():
        pool = await started_pool(control, size=1)
        held = await hold(pool)
        waiting = asyncio.create_task(window(pool, wait_s=30))
        await until(lambda: len(pool._waiters) == 1)
        begin = time.monotonic()
        closing = asyncio.create_task(pool.close())
        with pytest.raises(PoolUnavailable):
            await waiting
        assert time.monotonic() - begin < 2
        await held.__aexit__(None, None, None)
        await closing
    run(main())


def test_a_pool_breaking_during_the_wait_is_unavailable_at_once(control):
    async def main():
        pool = await started_pool(control, size=1, fail_from_build=2)  # the replacement fails
        try:
            hung = asyncio.create_task(window(pool, HANG, timeout_s=1))
            await until(lambda: len(started(control)) == 1)
            begin = time.monotonic()
            waiting = asyncio.create_task(window(pool, wait_s=30))
            with pytest.raises(TimeoutError):
                await hung
            with pytest.raises(PoolUnavailable):
                await waiting
            assert time.monotonic() - begin < 15
            assert not pool.info().ready
        finally:
            await pool.close()
    run(main())
