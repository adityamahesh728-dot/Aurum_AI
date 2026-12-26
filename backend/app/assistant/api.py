import asyncio, logging
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from fastapi import APIRouter, HTTPException, Request as Connection
from .answer import answer, Answer, Request

router = APIRouter(prefix="/api/assistant")
pool = ThreadPoolExecutor(max_workers=1)
slots = BoundedSemaphore(3)


@router.post("", response_model=Answer)
async def ask(q: Request, request: Connection) -> Answer:
    if not slots.acquire(False):
        raise HTTPException(429, "Assistant busy. Retry shortly.")
    task = pool.submit(answer, q)
    task.add_done_callback(lambda _: slots.release())
    try:
        for _ in range(150):
            if task.done():
                result = task.result()
                if len(result.model_dump_json()) > 200000:
                    raise ValueError()
                return result
            if await request.is_disconnected():
                raise HTTPException(499, "Cancelled")
            await asyncio.sleep(0.1)
        raise HTTPException(504, "Evidence timed out. Try strict mode.")
    except HTTPException:
        raise
    except Exception as exc:
        logging.warning("Assistant evidence unavailable (%s)", type(exc).__name__)
        raise HTTPException(
            503, "Cannot verify evidence. Check the local data services."
        ) from None
    finally:
        task.cancel()


from ..agents.engine import Orchestrator, Result


@router.post("/agents", response_model=Result)
async def agents(q: Request, request: Connection) -> Result:
    if not slots.acquire(False):
        raise HTTPException(429, "Analysis queue full.")
    try:
        run = Orchestrator(q)
        job = asyncio.create_task(run.run())
        try:
            async with asyncio.timeout(15):
                while not job.done():
                    await asyncio.wait([job], timeout=0.15)
                    if await request.is_disconnected():
                        raise HTTPException(499, "Cancelled")
                return job.result()
        except TimeoutError:
            raise HTTPException(504, "Evidence deadline exceeded.") from None
        finally:
            job.cancel()
            await asyncio.gather(job, return_exceptions=True)
    finally:
        slots.release()
