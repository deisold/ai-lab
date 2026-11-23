"""Responsibility: Redact configured credentials from exported trace attributes."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from langfuse.types import MaskOtelSpansParams, MaskOtelSpansResult


def mask_trace_secrets(*, params: MaskOtelSpansParams) -> MaskOtelSpansResult:
    from langfuse.types import MaskOtelSpansResult, OtelSpanPatch

    secrets = [
        value for name in ("LANGFUSE_SECRET_KEY", "LM_STUDIO_API_KEY")
        if (value := os.getenv(name))
    ]
    patches = {}
    for identifier, span in params.spans.items():
        replacements = {}
        for key, value in span.attributes.items():
            if not isinstance(value, str):
                continue
            masked = value
            for secret in secrets:
                masked = masked.replace(secret, "[REDACTED]")
            if masked != value:
                replacements[key] = masked
        if replacements:
            patches[identifier] = OtelSpanPatch(set_attributes=replacements)
    return MaskOtelSpansResult(span_patches=patches)
