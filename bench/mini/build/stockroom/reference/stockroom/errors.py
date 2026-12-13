"""Error types."""


class StockError(Exception):
    """Base class for refused stock operations."""


class UnknownProduct(StockError):
    """The SKU was never registered."""


class InsufficientStock(StockError):
    """Not enough units at the location, or not enough available."""


class BatchError(StockError):
    """A batch line failed; nothing from the batch was applied."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")
        self.line = line
