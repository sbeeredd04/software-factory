"""shiftplan: shift planning for a small shop."""
from shiftplan.errors import AssignmentError
from shiftplan.planner import Planner

__version__ = "0.1.0"
__all__ = ["Planner", "AssignmentError"]
