"""Pure helpers using standard diagnostic_msgs/DiagnosticStatus numeric levels."""

OK = 0
WARN = 1
ERROR = 2
STALE = 3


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
