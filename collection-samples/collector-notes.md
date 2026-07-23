# Retry behavior

TelemetryHub Collector retries a failed export up to three times with exponential backoff.

Operators should inspect queue utilization and the most recent export error before restarting the Collector.
