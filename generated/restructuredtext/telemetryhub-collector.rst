TelemetryHub Collector Knowledge Source
=======================================

What the Collector Does
-----------------------

TelemetryHub Collector receives OpenTelemetry traces, metrics, and logs, enriches them with deployment metadata, and exports them to the TelemetryHub ingest API.

The Collector should run close to workloads so that local telemetry buffering continues during short network interruptions.

Basic Installation
------------------

For Kubernetes, install TelemetryHub Collector with the Helm chart named telemetryhub-collector.

For Linux hosts, install the Collector package and configure the service with /etc/telemetryhub/collector.yaml.

.. important::

   Every Collector deployment MUST define an api_key_secret and ingest_endpoint before telemetry export is enabled.

Common Configuration
--------------------

Set resource_attributes.service.namespace when multiple teams send telemetry to the same TelemetryHub workspace.

Enable batch.compression when outbound bandwidth is constrained or when the Collector exports through a metered network link.

.. important::

   The Collector SHOULD use memory_limiter.limit_mib set to no more than 75 percent of the container memory limit.
