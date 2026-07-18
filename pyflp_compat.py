"""PyFLP EventEnum compatibility shim for CPython 3.11+."""

from __future__ import annotations

from pyflp._events import EventEnum, _EventEnumMeta

_installed = False


def install() -> None:
    """Patch EventEnum so unknown byte IDs resolve via _missing_."""
    global _installed
    if _installed:
        return

    _orig_call = _EventEnumMeta.__call__

    def _call(cls, value=None, *args, **kwds):  # type: ignore[no-untyped-def]
        if cls is EventEnum and value is not None and not args and not kwds:
            try:
                return _orig_call(cls, value)
            except ValueError:
                resolved = cls._missing_(value)
                if isinstance(resolved, EventEnum):
                    return resolved
        return _orig_call(cls, value, *args, **kwds)

    _EventEnumMeta.__call__ = _call  # type: ignore[method-assign]
    _installed = True
