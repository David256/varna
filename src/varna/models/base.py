"""Base class for Telegram API object models."""

from typing import Any


class VarnaObject:
    """Base wrapper for every Telegram API object."""

    def __init__(self, data: dict[str, Any]) -> None:
        """Wrap a raw API payload.

        Args:
            data: Raw JSON dictionary for this object.
        """
        self._raw: dict[str, Any] = data

    def _get(self, key: str, default: Any = None) -> Any:
        """Return an optional field from the raw payload."""
        return self._raw.get(key, default)

    @property
    def raw(self) -> dict[str, Any]:
        """Return the raw JSON payload backing this object."""
        return self._raw

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._raw!r})'
