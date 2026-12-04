from datetime import datetime, timedelta, timezone
from unittest import TestCase

from services.health_policy import current_status, service_status


class HealthPolicyTest(TestCase):
    def test_three_consecutive_failures_mark_service_unavailable(self):
        status, failures = "Unknown", 0
        for expected in ("Degraded", "Degraded", "Unavailable", "Unavailable"):
            status, failures = service_status(status, failures, False, 4)
            self.assertEqual(status, expected)
        self.assertEqual(failures, 4)

    def test_recovery_resets_failures_and_slow_service_is_degraded(self):
        self.assertEqual(service_status("Unavailable", 4, True, 25), ("Operational", 0))
        self.assertEqual(service_status("Unavailable", 4, True, 1200), ("Degraded", 0))

    def test_success_between_failures_restarts_the_threshold(self):
        status, failures = service_status("Degraded", 2, True, 10)
        self.assertEqual(service_status(status, failures, False, 10), ("Degraded", 1))

    def test_missing_or_stale_observations_are_unknown(self):
        now = datetime.now(timezone.utc)
        self.assertEqual(current_status("Operational", None, now, 10), "Unknown")
        self.assertEqual(current_status("Unavailable", now - timedelta(seconds=51), now, 10), "Unknown")
        self.assertEqual(current_status("Unavailable", now - timedelta(seconds=49), now, 10), "Unavailable")
