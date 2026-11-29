"""Allowlisted dispatcher commands for request review and status changes."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from telegram_business_bot.domain import (
    CATEGORIES,
    STATUS_LABELS,
    RequestStatus,
    RequestValidationError,
)
from telegram_business_bot.storage import (
    DispatcherAccessDenied,
    RequestUnavailable,
    SQLiteRepository,
    StorageError,
)


def build_dispatcher_router(
    repository: SQLiteRepository,
    dispatcher_chat_id: int,
    timezone: ZoneInfo,
) -> Router:
    router = Router(name="dispatcher-commands")

    def authorized(message: Message) -> bool:
        return (
            message.chat.id == dispatcher_chat_id
            and message.from_user is not None
            and message.from_user.id in repository.dispatcher_user_ids
        )

    @router.message(Command("requests"))
    async def list_requests_handler(message: Message) -> None:
        if not authorized(message):
            await message.answer("Команда недоступна.")
            return
        try:
            records = repository.list_for_dispatcher(message.from_user.id, limit=20)
        except (DispatcherAccessDenied, StorageError):
            await message.answer("Не удалось получить список заявок.")
            return
        if not records:
            await message.answer("Заявок пока нет.")
            return
        lines = ["Последние заявки:"]
        for record in records:
            local_created = record.created_at.astimezone(timezone)
            lines.append(
                f"{record.reference} — {STATUS_LABELS[record.status]} — "
                f"{CATEGORIES[record.request.category]} — {local_created:%d.%m %H:%M}"
            )
        await message.answer("\n".join(lines))

    @router.message(Command("set_status"))
    async def set_status_handler(message: Message, command: CommandObject) -> None:
        if not authorized(message):
            await message.answer("Команда недоступна.")
            return
        parts = (command.args or "").split()
        if len(parts) != 2:
            await message.answer("Формат: /set_status TB-НОМЕР new|contacted|scheduled|closed")
            return
        reference, target = parts
        try:
            changed = repository.update_status(
                reference,
                target,
                actor_user_id=message.from_user.id,
                now=datetime.now(UTC),
            )
        except RequestUnavailable:
            await message.answer("Заявка недоступна.")
            return
        except (RequestValidationError, DispatcherAccessDenied) as error:
            await message.answer(str(error))
            return
        except StorageError:
            await message.answer("Не удалось обновить статус заявки.")
            return
        await message.answer(
            f"Заявка {changed.reference}: {STATUS_LABELS[RequestStatus(changed.status)]}."
        )

    return router
