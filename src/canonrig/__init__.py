"""Canonrig public API."""
__version__ = "0.4.0"

from .evaluator import evaluate_case
from .manifest import load_manifest

__all__ = ["evaluate_case", "load_manifest"]
