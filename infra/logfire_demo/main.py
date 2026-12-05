import asyncio
import random
import time

import logfire
from fastapi import FastAPI

logfire.configure(
    service_name="job-matching-api",
    environment="local",
)

app = FastAPI(title="Logfire Hands-on")

# Automatic instrumentation
logfire.instrument_fastapi(app)
logfire.instrument_system_metrics()

# Custom application metrics
request_counter = logfire.metric_counter(
    "job_matching.requests",
    unit="1",
    description="Number of job matching requests",
)

request_duration = logfire.metric_histogram(
    "job_matching.duration",
    unit="ms",
    description="Job matching processing duration",
)


@app.get("/health")
async def health():
    try:
        with logfire.span("Health check"):
            await asyncio.sleep(0.05)
            logfire.info("Health check passed")
    except Exception:
        logfire.warn("Health check failed")
        raise
    return {"status": "healthy"}


@app.get("/jobs")
async def get_jobs():

    with logfire.span("Fetch jobs"):
        await asyncio.sleep(0.1)

        logfire.info("Jobs fetched", count=3)

        return {
            "jobs": ["DevOps", "MLOps", "SRE"]
        }


@app.get("/match")
async def match_jobs(slow: bool = False):

    start = time.perf_counter()
    status = "success"

    try:
        with logfire.span("Job matching"):

            with logfire.span("Database query"):
                await asyncio.sleep(0.1)

            with logfire.span("External API call"):
                await asyncio.sleep(0.2)

            with logfire.span("LLM inference"):
                delay = (
                    2.0 if slow
                    else random.uniform(0.1, 0.3)
                )

                await asyncio.sleep(delay)

                logfire.info(
                    "Inference completed",
                    model="mock-llm",
                    latency_ms=delay * 1000,
                )

            return {"matched_jobs": 3}

    except Exception:
        status = "error"
        raise

    finally:
        duration_ms = (
            time.perf_counter() - start
        ) * 1000

        request_counter.add(
            1, {"status": status}
        )

        request_duration.record(duration_ms)


@app.get("/error")
async def generate_error():

    with logfire.span("Database connection"):
        await asyncio.sleep(0.1)

        logfire.error("Database connection failed")

        raise RuntimeError(
            "Simulated database connection failure"
        )