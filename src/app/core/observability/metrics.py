"""Application metrics — stub for S1.

Real metric registration (queue depth, task latency, Claude cost, etc.) lands in
later stages. Placeholder keeps the import path stable.
"""

from __future__ import annotations


def setup_metrics(service_name: str) -> None:
    """Set up metrics. No-op in S1; real metric registration lands later."""
    return None
