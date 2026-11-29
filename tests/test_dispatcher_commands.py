import asyncio
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.filters import CommandObject

from telegram_business_bot.dispatcher_commands import build_dispatcher_router
from telegram_business_bot.domain import RequestDraft, RequestStatus
from telegram_business_bot.storage import DispatcherAccessDenied, SQLiteRepository

DISPATCHER_ID = 9001
DISPATCHER_CHAT_ID = -100123
TIMEZONE = ZoneInfo("Asia/Vladivostok")
NOW = datetime.now(UTC)


class FakeMessage:
    def __init__(self, *, user_id=DISPATCHER_ID, chat_id=DISPATCHER_CHAT_ID):
        self.from_user = type("User", (), {"id": user_id})()
        self.chat = type("Chat", (), {"id": chat_id})()
        self.answers = []

    async def answer(self, text, **kwargs):
        self.answers.append(text)


def request_repository(path):
    repository = SQLiteRepository(path, dispatcher_user_ids={DISPATCHER_ID})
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
    saved = repository.submit(draft, "dispatcher-test-submission-01", now=NOW)
    return repository, saved.record.reference


def handlers_for(repository):
    router = build_dispatcher_router(repository, DISPATCHER_CHAT_ID, TIMEZONE)
    return {handler.callback.__name__: handler.callback for handler in router.message.handlers}


def test_list_command_shows_only_authorized_recent_request(tmp_path):
    async def scenario():
        repository, reference = request_repository(tmp_path / "requests.sqlite3")
        handlers = handlers_for(repository)
        authorized = FakeMessage()
        await handlers["list_requests_handler"](authorized)
        assert reference in authorized.answers[0]
        assert "Новая" in authorized.answers[0]

        unauthorized = FakeMessage(user_id=101)
        await handlers["list_requests_handler"](unauthorized)
        assert unauthorized.answers == ["Команда недоступна."]
        assert reference not in unauthorized.answers[0]

        wrong_chat = FakeMessage(chat_id=-100999)
        await handlers["list_requests_handler"](wrong_chat)
        assert wrong_chat.answers == ["Команда недоступна."]

    asyncio.run(scenario())


def test_set_status_persists_history_for_allowlisted_dispatcher(tmp_path):
    async def scenario():
        repository, reference = request_repository(tmp_path / "requests.sqlite3")
        handler = handlers_for(repository)["set_status_handler"]
        message = FakeMessage()
        await handler(message, CommandObject(args=f"{reference} contacted"))
        saved = repository.get_for_customer(reference, 101)
        assert saved is not None and saved.status is RequestStatus.CONTACTED
        assert "Связались с клиентом" in message.answers[0]
        history = repository.history_for_customer(reference, 101)
        assert [item.to_status for item in history] == [RequestStatus.NEW, RequestStatus.CONTACTED]

    asyncio.run(scenario())


def test_set_status_rejects_bad_usage_and_invalid_transition(tmp_path):
    async def scenario():
        repository, reference = request_repository(tmp_path / "requests.sqlite3")
        handler = handlers_for(repository)["set_status_handler"]
        bad_usage = FakeMessage()
        await handler(bad_usage, CommandObject(args=reference))
        assert "Формат:" in bad_usage.answers[0]

        invalid_transition = FakeMessage()
        await handler(invalid_transition, CommandObject(args=f"{reference} scheduled"))
        assert "Такое изменение статуса недопустимо." in invalid_transition.answers[0]
        assert repository.get_for_customer(reference, 101).status is RequestStatus.NEW

    asyncio.run(scenario())


def test_repository_dispatcher_list_rejects_unallowlisted_actor(tmp_path):
    repository, _ = request_repository(tmp_path / "requests.sqlite3")
    try:
        repository.list_for_dispatcher(101)
    except DispatcherAccessDenied:
        pass
    else:
        raise AssertionError("unallowlisted actor should not list requests")
