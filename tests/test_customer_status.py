from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.filters import CommandObject

from telegram_business_bot.domain import RequestDraft, RequestStatus
from telegram_business_bot.storage import SQLiteRepository
from telegram_business_bot.telegram_form import build_form_router

TIMEZONE = ZoneInfo("Asia/Vladivostok")
NOW = datetime.now(UTC)


def run_immediate(coroutine):
    """Drive the async handler tests without opening a Windows asyncio socket pair."""
    try:
        coroutine.send(None)
    except StopIteration:
        return
    raise AssertionError("test coroutine unexpectedly yielded")


class FakeMessage:
    def __init__(self, *, user_id=101, chat_id=101, chat_type="private"):
        self.from_user = type("User", (), {"id": user_id})() if user_id is not None else None
        self.chat = type("Chat", (), {"id": chat_id, "type": chat_type})()
        self.answers = []

    async def answer(self, text, **kwargs):
        self.answers.append(text)


def request_repository(path):
    repository = SQLiteRepository(path, dispatcher_user_ids={9001})
    repository.initialize()
    visit_day = NOW.astimezone(TIMEZONE).date() + timedelta(days=1)
    draft = RequestDraft(
        customer_user_id=101,
        customer_chat_id=101,
        category="washer",
        problem_summary="Не работает слив воды",
        district="central",
        visit_window=f"{visit_day:%Y-%m-%d} 09:00-12:00",
        contact_preference="telegram",
        contact_details=None,
        consent=True,
    ).validate(now=NOW, timezone=TIMEZONE)
    record = repository.submit(draft, "customer-status-test-key-01", now=NOW).record
    router = build_form_router(repository, TIMEZONE)
    handlers = {handler.callback.__name__: handler.callback for handler in router.message.handlers}
    return repository, record.reference, handlers["status_handler"]


def test_status_command_shows_only_reference_and_status_to_owner(tmp_path):
    async def scenario():
        _, reference, handler = request_repository(tmp_path / "requests.sqlite3")
        message = FakeMessage()
        await handler(message, CommandObject(args=reference))
        assert message.answers == [f"Заявка {reference}: Новая."]
        assert "Не работает" not in message.answers[0]
        assert "Телефон" not in message.answers[0]

    run_immediate(scenario())


def test_unavailable_lookup_responses_do_not_disclose_ownership(tmp_path):
    async def scenario():
        _, reference, handler = request_repository(tmp_path / "requests.sqlite3")
        cases = [
            (FakeMessage(user_id=202), reference),
            (FakeMessage(), "TB-0000000000000000"),
            (FakeMessage(), "not-a-reference extra"),
            (FakeMessage(chat_id=-1001, chat_type="group"), reference),
            (FakeMessage(user_id=None), reference),
        ]
        for message, argument in cases:
            await handler(message, CommandObject(args=argument))
            assert message.answers == ["Заявка недоступна."]

    run_immediate(scenario())


def test_status_reflects_dispatcher_update_and_help_documents_command(tmp_path):
    async def scenario():
        repository, reference, handler = request_repository(tmp_path / "requests.sqlite3")
        repository.update_status(reference, "contacted", actor_user_id=9001, now=NOW)
        message = FakeMessage()
        await handler(message, CommandObject(args=reference))
        assert message.answers == [f"Заявка {reference}: Связались с клиентом."]
        assert repository.get_for_customer(reference, 101).status is RequestStatus.CONTACTED

        router = build_form_router(repository, TIMEZONE)
        help_handler = next(
            handler.callback
            for handler in router.message.handlers
            if handler.callback.__name__ == "help_handler"
        )
        help_message = FakeMessage()
        await help_handler(help_message)
        assert "/status TB-НОМЕР" in help_message.answers[0]

    run_immediate(scenario())
