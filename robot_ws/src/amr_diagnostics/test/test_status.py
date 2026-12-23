"""Unit tests for diagnostic level handling."""

import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from amr_diagnostics.node import AmrDiagnostics
from amr_diagnostics.status import (
    ERROR,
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
