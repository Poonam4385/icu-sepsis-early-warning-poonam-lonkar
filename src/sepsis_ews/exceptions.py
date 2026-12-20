# exceptions.py
class SepsisPipelineError(Exception):
    """Base class for all pipeline errors."""


class DataIngestionError(SepsisPipelineError):
    """Raw files missing, unreadable or empty."""


class SchemaValidationError(SepsisPipelineError):
    """Columns missing, wrong order or unsorted patient time series."""


class LeakageError(SepsisPipelineError):
    """A patient appears in more than one split, or a feature uses future data."""
