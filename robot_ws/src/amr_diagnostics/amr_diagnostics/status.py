"""Pure helpers using standard diagnostic_msgs/DiagnosticStatus numeric levels."""

OK = 0
WARN = 1
ERROR = 2
STALE = 3

LIDAR_INITIALIZING = 'INITIALIZING'
LIDAR_ONLINE = 'ONLINE'
LIDAR_DEGRADED = 'DEGRADED'
LIDAR_STALE = 'STALE'
LIDAR_DISCONNECTED = 'DISCONNECTED'
LIDAR_RECOVERING = 'RECOVERING'
LIDAR_ERROR = 'ERROR'


class LidarHealth:
    """Classify LiDAR health from ROS receipt time and observed scan contents."""

    def __init__(self, started_at, initialization_timeout=3.0, stale_after=2.0, recovery_samples=5):
        """Initialize timeouts and clear the observed scan state."""
        self.started_at = started_at
        self.initialization_timeout = initialization_timeout
        self.stale_after = stale_after
        self.recovery_samples = recovery_samples
        self.last_received = None
        self.valid_ratio = None
        self.frame_id = ''
        self.error = ''
        self.recovery_count = 0

    def observe(self, now, valid_ratio, frame_id, error=''):
        """Record one scan and update the consecutive recovery count."""
        previous_age = None if self.last_received is None else now - self.last_received
        was_unavailable = self.error or previous_age is None or previous_age > self.stale_after
        self.last_received = now
        self.valid_ratio = valid_ratio
        self.frame_id = frame_id
        self.error = error
        if error:
            self.recovery_count = 0
        elif was_unavailable:
            self.recovery_count = 1
        elif self.recovery_count:
            self.recovery_count += 1

    def status(self, now, publisher_count, minimum_valid_ratio, frequency_hz, expected_hz, frequency_ratio):
        """Classify current data quality, timing, and ROS publisher state."""
        if self.last_received is None:
            if now - self.started_at < self.initialization_timeout:
                return LIDAR_INITIALIZING, WARN, 'Waiting for the first valid scan'
            return LIDAR_DISCONNECTED, ERROR, 'No scan received before initialization timed out'
        age = max(0.0, now - self.last_received)
        if age > self.stale_after:
            if publisher_count <= 0:
                return LIDAR_DISCONNECTED, ERROR, 'No /scan publisher and last scan is stale'
            return LIDAR_STALE, STALE, f'No scan received for {age:.2f} s'
        if self.error:
            return LIDAR_ERROR, ERROR, self.error
        if publisher_count <= 0 and age > 0.5:
            return LIDAR_DISCONNECTED, ERROR, 'No /scan publisher is visible'
        if self.recovery_count and self.recovery_count < self.recovery_samples:
            return LIDAR_RECOVERING, WARN, f'Received {self.recovery_count}/{self.recovery_samples} recovery scans'
        if age > 0.5:
            return LIDAR_DEGRADED, WARN, f'Scan age is {age:.2f} s'
        if self.valid_ratio is not None and self.valid_ratio < minimum_valid_ratio:
            return LIDAR_DEGRADED, WARN, f'Valid measurement ratio is {self.valid_ratio:.1%}'
        if expected_hz > 0 and frequency_hz is not None and frequency_hz < expected_hz * frequency_ratio:
            return LIDAR_DEGRADED, WARN, f'Scan rate {frequency_hz:.2f} Hz is below the configured limit'
        return LIDAR_ONLINE, OK, 'Recent valid scans are arriving at the configured rate'


def age_level(age_seconds, warn_after, stale_after):
    """Return the diagnostic level associated with a sensor message age."""
    if age_seconds is None or age_seconds < 0:
        return STALE
    if age_seconds > stale_after:
        return STALE
    if age_seconds > warn_after:
        return WARN
    return OK


def upper_threshold_level(value, warning, error):
    """Return the diagnostic level for a value and its upper limits."""
    if value is None:
        return WARN
    if value >= error:
        return ERROR
    if value >= warning:
        return WARN
    return OK


def aggregate_level(levels):
    """Return the highest-priority level from a collection of statuses."""
    if not levels:
        return WARN
    if ERROR in levels:
        return ERROR
    if STALE in levels:
        return STALE
    if WARN in levels:
        return WARN
    return OK
