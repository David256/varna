"""Telegram MaskPosition model.

See: https://core.telegram.org/bots/api#maskposition
"""

from __future__ import annotations

from typing import Any

from .base import VarnaObject


class VarnaMaskPosition(VarnaObject):
    """Describes the position on faces where a mask should be placed.

    This object is returned by :class:`~varna.models.sticker.VarnaSticker`
    for mask stickers and can also be passed when creating or editing
    sticker sets.
    """

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)

        # Required fields.
        self.point: str = data['point']
        self.x_shift: float = data['x_shift']
        self.y_shift: float = data['y_shift']
        self.scale: float = data['scale']

    def to_dict(self) -> dict[str, Any]:
        """Serialize the mask position to its Bot API JSON representation."""
        return {
            'point': self.point,
            'x_shift': self.x_shift,
            'y_shift': self.y_shift,
            'scale': self.scale,
        }
