"""Safe recovery for exceptions raised while aiogram processes updates."""

import logging

from aiogram.exceptions import TelegramAPIError
from aiogram.types import ErrorEvent

logger = logging.getLogger(__name__)
_RETRY_MESSAGE = "Не удалось обработать сообщение. Попробуйте ещё раз или отправьте /start."


async def handle_update_error(event: ErrorEvent) -> None:
    """Log safe error metadata and reply only when a private message is available."""
    update = event.update
    logger.error(
        "Update processing failed (update_id=%s, error_type=%s)",
        update.update_id,
        type(event.exception).__name__,
    )

    message = update.message
    if message is None or message.chat.type != "private" or message.from_user is None:
        return

    try:
        await message.answer(_RETRY_MESSAGE)
    except TelegramAPIError as error:
        # A user may have blocked the bot; never log Telegram's response or request data.
        logger.info("Could not deliver update recovery message (%s)", type(error).__name__)
