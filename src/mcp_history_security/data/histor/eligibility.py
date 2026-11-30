"""Eligibility entry point for candidate tool-version histories.

The window rules are implemented once, in ``windows.assess_windows``, which the
pipeline uses for every candidate. This module re-exports it so the documented
``eligibility`` stage does not carry a second, divergent implementation.
"""

from .windows import assess_windows

__all__ = ["assess_windows"]
