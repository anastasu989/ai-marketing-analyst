"""Idempotency key helpers.

An idempotency key deduplicates repeated enqueues of the same logical work
(e.g. a retried webhook delivery, or a re-scheduled ingestion for the same
tenant/source/date). The broker skips a message whose key was already seen.
Downstream, DB unique constraints remain the durable guarantee.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def make_idempotency_key(*parts: Any) -> str:
    """Build a stable idempotency key from arbitrary parts.

    Parts are JSON-normalized so ordering of dict keys does not matter.
    """
    normalized = json.dumps(parts, sort_keys=True, default=str, separators=(",", ":"))
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return digest
