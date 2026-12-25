"""Unit tests for diagnostic level handling."""

import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from amr_diagnostics.node import AmrDiagnostics
from amr_diagnostics.status import (
    ERROR,
    LIDAR_DEGRADED,
    LIDAR_DISCONNECTED,
    LIDAR_ERROR,
    LIDAR_INITIALIZING,
    LIDAR_ONLINE,
    LIDAR_RECOVERING,
    LIDAR_STALE,
    LidarHealth,
    OK,
    STALE,
    WARN,
    age_level,
    aggregate_level,
    upper_threshold_level,
)

from diagnostic_msgs.msg import DiagnosticStatus


class TestDiagnosticStatus(unittest.TestCase):
    """Check diagnostic message values and level helper functions."""

    def test_ros_diagnostic_level_uses_uint8_value(self):
        """The ROS message accepts the level as one byte."""
        message = DiagnosticStatus()
        message.level = bytes((WARN,))
        self.assertEqual(message.level, bytes((WARN,)))

    def test_age_levels_include_stale_when_no_sample(self):
        """Missing and old sensor data receive stale status."""
        self.assertEqual(age_level(None, 0.5, 2.0), STALE)
        self.assertEqual(age_level(0.2, 0.5, 2.0), OK)
        self.assertEqual(age_level(1.0, 0.5, 2.0), WARN)
        self.assertEqual(age_level(2.1, 0.5, 2.0), STALE)

    def test_threshold_levels(self):
        """Threshold boundaries produce the expected levels."""
        self.assertEqual(upper_threshold_level(50.0, 80.0, 95.0), OK)
        self.assertEqual(upper_threshold_level(80.0, 80.0, 95.0), WARN)
        self.assertEqual(upper_threshold_level(95.0, 80.0, 95.0), ERROR)

    def test_aggregate_priority(self):
        """Aggregate status returns the highest-priority condition."""
        self.assertEqual(aggregate_level([OK, WARN]), WARN)
        self.assertEqual(aggregate_level([STALE, ERROR]), ERROR)

    def test_lidar_initialization_and_disconnect(self):
        """Report startup while waiting, then disconnect after the timeout."""
        health = LidarHealth(started_at=10.0, initialization_timeout=3.0)
        self.assertEqual(health.status(11.0, 1, 0.25, None, 8.0, 0.8)[0], LIDAR_INITIALIZING)
        self.assertEqual(health.status(14.0, 0, 0.25, None, 8.0, 0.8)[0], LIDAR_DISCONNECTED)

    def test_lidar_requires_five_scans_before_online_and_goes_stale(self):
        """Require a short recovery streak and mark a silent stream stale."""
        health = LidarHealth(started_at=0.0, stale_after=2.0, recovery_samples=5)
        for index in range(5):
            health.observe(index * 0.125, 0.8, 'laser_link')
        self.assertEqual(health.status(0.55, 1, 0.25, 8.0, 8.0, 0.8)[0], LIDAR_ONLINE)
        self.assertEqual(health.status(3.0, 1, 0.25, 8.0, 8.0, 0.8)[0], LIDAR_STALE)
        health.observe(3.1, 0.8, 'laser_link')
        self.assertEqual(health.status(3.1, 1, 0.25, 8.0, 8.0, 0.8)[0], LIDAR_RECOVERING)

    def test_lidar_invalid_data_and_low_coverage_are_not_online(self):
        """Reject scans with no valid returns or inadequate angular coverage."""
        health = LidarHealth(started_at=0.0)
        health.observe(0.0, 0.0, 'laser_link', 'LaserScan contains no valid range measurements')
        self.assertEqual(health.status(0.1, 1, 0.25, 8.0, 8.0, 0.8)[0], LIDAR_ERROR)
        for index in range(5):
            health.observe(1.0 + index * 0.125, 0.1, 'laser_link')
        self.assertEqual(health.status(1.6, 1, 0.25, 8.0, 8.0, 0.8)[0], LIDAR_DEGRADED)

    def test_controller_request_timeout_clears_stale_state(self):
        """A hung controller service must not leave an old active state behind."""
        now = time.monotonic()
        future = Mock()
        future.done.return_value = False
        client = Mock()
        node = SimpleNamespace(
            _required_controllers=['diff_drive_controller'],
            _controller_request_pending=True,
            _controller_request_started=now - 3.0,
            _controller_query_timeout=2.0,
            _controller_future=future,
            _controller_client=client,
            _controller_state={'diff_drive_controller': 'active'},
            _controller_error='',
            _last_controller_query=now - 1.0,
        )

        AmrDiagnostics._query_controllers(node)

        client.remove_pending_request.assert_called_once_with(future)
        self.assertFalse(node._controller_request_pending)
        self.assertIsNone(node._controller_state)
        self.assertEqual(node._controller_error, 'Controller manager list_controllers request timed out')


if __name__ == '__main__':
    unittest.main()
