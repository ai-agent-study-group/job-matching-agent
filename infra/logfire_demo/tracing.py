import time
import logfire

logfire.configure(
    service_name="logfire-lab",
    environment="local",
)


def fetch_data():
    with logfire.span("Fetch data"):
        time.sleep(0.2)
        logfire.info("Data fetched")
        return ["job-1", "job-2", "job-3"]

def process_data(data):
    with logfire.span("Process data"):
        time.sleep(0.5)
        logfire.info(
            "Processing {count} jobs",
            count=len(data),
        )
        return data

with logfire.span("Job matching workflow"):
    data = fetch_data()
    results = process_data(data)

    with logfire.span("Save results"):
        time.sleep(0.1)
        logfire.info("Results saved")


logfire.force_flush()