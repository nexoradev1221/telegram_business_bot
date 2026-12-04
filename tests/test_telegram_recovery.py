from zoneinfo import ZoneInfo

from telegram_business_bot.storage import SQLiteRepository
from telegram_business_bot.telegram_form import Form, build_form_router


class FakeState:
    def __init__(self, data):
        self.data = data
        self.current = Form.phone

    async def get_data(self):
        return self.data.copy()

    async def update_data(self, **values):
        self.data.update(values)

    async def set_state(self, state):
        self.current = state


class FakeMessage:
    def __init__(self, text):
        self.text = text
        self.answers = []

    async def answer(self, text, **kwargs):
        self.answers.append(text)


def run_immediate(coroutine):
    """Drive async handler tests without opening a socket-backed event loop."""
    try:
        coroutine.send(None)
    except StopIteration:
        return
    raise AssertionError("test coroutine unexpectedly yielded")


def phone_handler():
    router = build_form_router(SQLiteRepository("unused.sqlite3"), ZoneInfo("Asia/Vladivostok"))
    return next(
        handler.callback
        for handler in router.message.handlers
        if handler.callback.__name__ == "phone_handler"
    )


def test_missing_phone_input_keeps_phone_step_and_requests_retry():
    async def scenario(text):
        state = FakeState({"contact_preference": "phone"})
        message = FakeMessage(text)
        await phone_handler()(message, state)
        assert state.current == Form.phone
        assert state.data == {"contact_preference": "phone"}
        assert message.answers == ["Номер не получен. Введите номер с кодом страны ещё раз."]

    run_immediate(scenario(None))
    run_immediate(scenario("   "))


def test_entered_phone_moves_forward_to_review():
    async def scenario():
        state = FakeState(
            {
                "contact_preference": "phone",
                "category": "washer",
                "problem_summary": "Не работает слив воды",
                "district": "central",
                "visit_window": "2026-12-10 09:00-12:00",
            }
        )
        message = FakeMessage("+71234567890")
        await phone_handler()(message, state)
        assert state.current == Form.review
        assert state.data["contact_details"] == "+71234567890"
        assert "Связь: +71234567890" in message.answers[0]

    run_immediate(scenario())
