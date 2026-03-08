class BotError(Exception):
    """Base class for assistant bot errors."""


class BotUsageError(BotError):
    """Raised when the user provided invalid command usage (wrong args, etc.)."""


class BotExecutionError(BotError):
    """Raised when a command is valid but cannot be completed (missing data, etc.)."""
