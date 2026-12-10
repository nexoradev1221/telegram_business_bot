import socket

import telegram_business_bot.simulator as simulator
from telegram_business_bot.cli import main


def run_immediate(coroutine):
    """Drive the demo's fake async transport without opening an event-loop socket."""
    try:
        coroutine.send(None)
    except StopIteration:
        return
    raise AssertionError("demo coroutine unexpectedly yielded")


def test_demo_runs_all_shared_services_without_token_or_network(monkeypatch, capsys):
    monkeypatch.setenv("BOT_MODE", "live")
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.delenv("DISPATCHER_CHAT_ID", raising=False)
    monkeypatch.delenv("DISPATCHER_USER_IDS", raising=False)

    def deny_network(*args, **kwargs):
        raise AssertionError("the offline demo must not open a network connection")

    monkeypatch.setattr(socket.socket, "connect", deny_network)
    monkeypatch.setattr(simulator.asyncio, "run", run_immediate)

    assert main(["--demo"]) == 0
    output = capsys.readouterr().out
    assert "Синтетическая заявка создана: TB-" in output
    assert "Уведомление диспетчеру" in output
    assert "Не сливает воду после стирки" in output
    assert "Проверка клиента: Закрыта" in output
