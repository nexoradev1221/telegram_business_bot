import logging
from types import SimpleNamespace

from aiogram.exceptions import TelegramAPIError
from aiogram.methods import SendMessage

from telegram_business_bot.telegram_errors import handle_update_error


class FakeMessage:
    def __init__(self, *, chat_type="private", user_id=101, fail=False):
        self.chat = SimpleNamespace(type=chat_type)
        self.from_user = SimpleNamespace(id=user_id) if user_id is not None else None
        self.answers = []
        self.fail = fail

    async def answer(self, text):
        if self.fail:
            method = SendMessage(chat_id=101, text=text)
            raise TelegramAPIError(method, "sensitive Telegram response")
        self.answers.append(text)


def run_immediate(coroutine):
    """Drive async handler tests without opening a socket-backed event loop."""
    try:
        coroutine.send(None)
    except StopIteration:
        return
    raise AssertionError("test coroutine unexpectedly yielded")


def event(message=None, exception=None):
    return SimpleNamespace(
        update=SimpleNamespace(update_id=77, message=message),
        exception=exception or RuntimeError("private payload must stay out of logs"),
    )


def test_unparsed_update_is_logged_without_payload(caplog):
    async def scenario():
        with caplog.at_level(logging.ERROR, logger="telegram_business_bot.telegram_errors"):
            await handle_update_error(event())
        assert "update_id=77" in caplog.text
        assert "RuntimeError" in caplog.text
        assert "private payload" not in caplog.text

    run_immediate(scenario())


def test_private_message_gets_generic_retry_but_group_is_silent():
    async def scenario():
        private_message = FakeMessage()
        await handle_update_error(event(private_message))
        assert private_message.answers == [
            "Не удалось обработать сообщение. Попробуйте ещё раз или отправьте /start."
        ]

        group_message = FakeMessage(chat_type="group")
        await handle_update_error(event(group_message))
        assert group_message.answers == []

    run_immediate(scenario())


def test_recovery_reply_failure_from_blocked_chat_is_suppressed(caplog):
    async def scenario():
        blocked_message = FakeMessage(fail=True)
        with caplog.at_level(logging.INFO, logger="telegram_business_bot.telegram_errors"):
            await handle_update_error(event(blocked_message))
        assert blocked_message.answers == []
        assert "TelegramAPIError" in caplog.text
        assert "sensitive Telegram response" not in caplog.text

    run_immediate(scenario())
