import logging
import logfire

logfire.configure(
    service_name="logfire-lab",
    environment="local",
)

logging.basicConfig(
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logfire.LogfireLoggingHandler(),
    ],
)

logger = logging.getLogger(__name__)

logger.info("Application started")

logger.warning(
    "Database connection is slow",
    extra={"latency_ms": 450},
)

logfire.force_flush()