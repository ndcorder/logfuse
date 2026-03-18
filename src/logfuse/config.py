MAX_ENTRIES = 100_000
DEFAULT_INITIAL_LINES = 1000
POLL_INTERVAL = 0.1

LEVEL_COLORS: dict[str, str] = {
    "ERROR": "red",
    "FATAL": "red",
    "CRITICAL": "red",
    "WARN": "yellow",
    "WARNING": "yellow",
    "INFO": "cyan",
    "DEBUG": "dim",
    "TRACE": "dim italic",
}
