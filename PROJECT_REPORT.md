# Nexora Technologies enterprise service desk

## Problem

Corporate IT teams need to connect employee reports with shared outages and recover incomplete business transactions. The original project provides AI troubleshooting, ticket tracking and knowledge retrieval. This development increment uses stored operational evidence to support outage triage and approved recovery.

## Implemented modules

The health monitor schedules checks for five local services. It records latency and availability measurements and opens a single incident when a service crosses the failure threshold. Employee complaints link to the shared incident. A successful probe after restoration verifies the recovery.

The reconciliation module identifies simulated successful payments whose orders remain pending after a processing delay. An engineer reviews the evidence, approves recovery and executes the proposed order confirmation. Server authorization, database row locks and persisted verification support safe retry.

## Evaluation

The backend tests cover permission checks and workflow state transitions. PostgreSQL integration tests exercise concurrent health checks and recovery calls. React tests verify employee and support navigation and initial page rendering. The [test report](TEST_REPORT.md) distinguishes automated checks from browser-to-Compose acceptance work.

See the [architecture](ARCHITECTURE.md), [contribution record](ORIGINAL_CONTRIBUTIONS.md) and [implementation progress](PROGRESS.md).
