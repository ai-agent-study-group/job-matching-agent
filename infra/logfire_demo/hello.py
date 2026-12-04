import logfire

logfire.configure(
    service_name="job-matching-agent",
    environment="local",
)

json_data = {
    "message": "Job matching requested for {job_id}",
    "job_id": "job-001",
    "category": "DevOps",
    "region": "Germany",
    "latency_ms": 125,
    "result_count": 12
}

logfire.info(json_data)
logfire.warn("This is a warning")
logfire.error("This is an error")

logfire.force_flush()


