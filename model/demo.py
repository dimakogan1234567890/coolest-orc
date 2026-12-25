"""Две воспроизводимые истории для приёмки. Не открывает сокеты."""

from uuid import UUID

from .rules import Game, Json, Refusal, Room


def command(game: Game) -> Json:
    card, target, side = game.available()[0]
    return dict(
        commandId=str(UUID(int=game.version + 1, version=4)),
        expectedVersion=game.version,
        cardId=card,
        territoryId=target,
        side=side,
    )


def demo() -> None:
    print("САМЫЙ КРУТОЙ ОРК   /   Локальная модель контракта")
    room = Room()
    print("1. Создать комнату и начать партию")
    room.join(room.code, "Анна")
    room.join(room.code, "Борис")
    print(f"Код {room.code}, участники: {', '.join(room.names)}")
    try:
        room.start(1, 1)
    except Refusal as error:
        print(f"Старт гостем: {error}. Состав сохранён.")
    game = room.start(0, 1)
    print(f"Старт хозяином. Руки: {[len(h) for h in game.hands]}. В колоде {len(game.deck)}.")
    print("2. Сделать ход, повторить команду и получить итог")
    seat = game.turn
    first = command(game)
    print(f"{game.names[seat]}: карта {first['cardId']}, территория {first['territoryId'] + 1}.")
    saved = room.submit(seat, first)
    if room.submit(seat, first) != saved or game.version != 1:
        raise AssertionError("Повтор изменил партию")
    print("Повтор принятой команды вернул тот же ответ. Версия осталась 1.")
    while game.turn >= 0:
        state = room.submit(game.turn, command(game))
    scores = [p["score"] for p in state["players"]]
    print(f"Ходов: {game.version}. Закрыты 5 территорий. Очки: {scores}.")
    print("Победители: " + ", ".join(game.names[i] for i in state["winnerSeats"]))
    print("Результат сохранён в памяти до выхода. Сеть и база данных не используются.")


if __name__ == "__main__":
    demo()
