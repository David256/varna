from collections.abc import Callable, Coroutine
from typing import Any

from varna.models import VarnaMessage


class FilterForCommand:
    """Filter message that are command calling"""

    COMMAND_PROPERTY = '__associated_command'

    def __init__(self, command: str, alias: list[str] | None = None) -> None:
        self.__command = command
        self.__alias = alias

    def __call__(
        self,
        function: Callable[..., Coroutine[Any, Any, Any]],
    ) -> Callable[..., Coroutine[Any, Any, Any]]:
        async def pseudo_function(parent: Any, message: VarnaMessage) -> Any:
            if message.command:
                if message.command.command == self.__command:
                    return await function(parent, message)
                if (
                    self.__alias is not None
                    and message.command.command in self.__alias
                ):
                    return await function(parent, message)

        pseudo_function.__name__ = function.__name__

        # Inject the command info
        setattr(
            pseudo_function, FilterForCommand.COMMAND_PROPERTY, self.__command
        )

        return pseudo_function
