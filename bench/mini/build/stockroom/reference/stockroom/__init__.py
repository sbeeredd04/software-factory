"""stockroom: stock keeping for a small parts supplier."""
from stockroom.errors import BatchError, InsufficientStock, StockError, UnknownProduct
from stockroom.service import Inventory

__version__ = "0.1.0"
__all__ = ["Inventory", "StockError", "UnknownProduct", "InsufficientStock", "BatchError"]
