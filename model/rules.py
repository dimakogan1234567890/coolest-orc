"""Независимая модель примеров из US-003…010. Номера карт и мест с нуля."""

from collections import Counter
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from random import Random
from typing import Any

Json = dict[str, Any]
RANKS = (1, 2, 4, 8, 16)


class Refusal(ValueError):
    """Код ожидаемого отказа из контракта."""


def require(ok: bool, code: str) -> None:
    if not ok:
        raise Refusal(code)


@dataclass(frozen=True)
class Card:
    id: int
    kind: str
    front: int = 0
    back: int = 0
    weapon: int = 0

    def select(self, side: int) -> int:
        if self.weapon:
            require(side == 0, "InvalidSide")
            return 0
        if side == 2 and self.back:
            return self.back
        require(side == 1, "InvalidSide")
        return self.front


def catalog() -> tuple[Card, ...]:
    result: list[Card] = []
    for size, copies in enumerate([8, 4, 2, 2, 2], 1):
        for mask in range(1, 32):
            if mask.bit_count() == size:
                for _ in range(copies):
                    result.append(Card(len(result), "orc", mask))
    for _ in range(2):
        result.append(Card(len(result), "twins", 28, 7))
    for rank in RANKS:
        for _ in range(2):
            result.append(Card(len(result), "superweapon", weapon=rank))
    return tuple(result)


CARDS = catalog()
Row = list[tuple[int, int]]


def counts(row: Row, disabled: int) -> list[int]:
    masks = [CARDS[i].select(side) & ~disabled for i, side in row]
    return [sum(bool(mask & bit) for mask in masks) for bit in RANKS]


def profile(values: Sequence[int]) -> tuple[tuple[int, ...], ...]:
    # Длина группы важнее старшинства даже при сравнении двух младших пар с одной старшей.
    return tuple(
        (values.count(n), *(r for r in range(4, -1, -1) if values[r] == n)) for n in (4, 3, 2, 1)
    )


def leaders(values: Sequence[Any]) -> list[int]:
    top = max(values)
    return [i for i, v in enumerate(values) if v == top]


class Field:
    def __init__(self, n: int):
        self.rows: list[Row] = [[] for _ in range(n)]
        self.off = 0
        self.winners: list[int] = []

    def apply(self, seat: int, card: Card, side: int) -> None:
        require(not self.winners, "TerritoryClosed")
        card.select(side)
        if card.weapon:
            self.off |= card.weapon
            return
        require(len(self.rows[seat]) < 4, "TerritoryFull")
        self.rows[seat].append((card.id, side))
        if all(len(row) == 4 for row in self.rows):
            self.winners = leaders([profile(counts(row, self.off)) for row in self.rows])

    def view(self, index: int) -> Json:
        rows: list[Json] = [
            dict(
                playerSeat=i,
                cards=[dict(card=vars(CARDS[k]).copy(), side=s) for k, s in row],
                combinationCounts=counts(row, self.off),
            )
            for i, row in enumerate(self.rows)
        ]
        rows.sort(key=lambda r: profile(r["combinationCounts"]), reverse=True)
        return dict(
            id=index,
            closed=bool(self.winners),
            disabledMask=self.off,
            winnerSeats=self.winners.copy(),
            formations=rows,
        )


class Game:
    def __init__(self, names: list[str], match_id: str, seed: int):
        require(2 <= len(names) <= 4, "InvalidRoster")
        self.names = names.copy()
        self.id = match_id
        self.deck = list(range(124))
        rng = Random(seed)  # фиксированная учебная раздача, не генератор секретов
        rng.shuffle(self.deck)
        self.hands = [[] for _ in names]  # type: list[list[int]]
        self.fields = [Field(len(names)) for _ in range(5)]
        self.discard: list[int] = []
        self.waiting: set[int] = set()
        self.turn = rng.randrange(len(names))
        self.version = 0
        for _ in range(5):
            for hand in self.hands:
                hand.append(self.deck.pop())
        self.hands[self.turn].append(self.deck.pop())

    def available(self) -> list[tuple[int, int, int]]:
        if self.turn < 0:
            return []
        return [
            (card, t, side)
            for card in self.hands[self.turn]
            for t, field in enumerate(self.fields)
            if not field.winners and (CARDS[card].weapon or len(field.rows[self.turn]) < 4)
            for side in ([0] if CARDS[card].weapon else [1, 2] if CARDS[card].back else [1])
        ]

    def advance(self) -> None:
        if all(t.winners for t in self.fields):
            self.turn = -1
            return
        for _ in self.names:
            self.turn = (self.turn + 1) % len(self.names)
            if self.turn in self.waiting:
                continue
            hand = self.hands[self.turn]
            require(len(hand) == 5, "BrokenHand")
            hand.append(self.deck.pop())
            if self.available():
                return
            self.waiting.add(self.turn)
        raise AssertionError("Открытая территория означает хотя бы одно свободное место")

    def move(self, seat: int, version: int, card: int, territory: int, side: int) -> None:
        require(self.version == version, "StaleVersion")
        require(self.turn >= 0, "MatchFinished")
        require(seat == self.turn, "WrongPlayer")
        require(0 <= territory < 5, "InvalidRequest")
        require(card in self.hands[seat], "CardNotInHand")
        chosen = CARDS[card]
        self.fields[territory].apply(seat, chosen, side)
        self.hands[seat].remove(card)
        if chosen.weapon:
            self.discard.append(card)
        self.version += 1
        self.advance()

    def view(self) -> Json:
        points = Counter(i for t in self.fields for i in t.winners)
        players = [
            dict(
                seat=i,
                displayName=name,
                score=points[i],
                waitingForEnd=i in self.waiting,
                hand=[vars(CARDS[k]).copy() for k in self.hands[i]],
            )
            for i, name in enumerate(self.names)
        ]
        return dict(
            matchId=self.id,
            version=self.version,
            finished=self.turn < 0,
            activePlayerSeat=self.turn if self.turn >= 0 else None,
            deckCount=len(self.deck),
            discardCount=len(self.discard),
            players=players,
            territories=[t.view(i) for i, t in enumerate(self.fields)],
            winnerSeats=leaders([points[i] for i in range(len(players))]) if self.turn < 0 else [],
        )


class Room:
    """Изолированная комната для одного примера. Место игрока передаёт тест."""

    def __init__(self, code: str = "ABC234", seed: int = 42):
        self.code = code
        self.seed = seed
        self.names: list[str] = []
        self.game: Game | None = None
        self.receipts: dict[tuple[int, str], tuple[Json, Json]] = {}

    def join(self, code: str, name: str) -> int:
        require(self.code == code, "RoomNotFound")
        require(self.game is None, "MatchAlreadyStarted")
        require(0 < len(name.strip()) <= 24, "InvalidName")
        require(len(self.names) < 4, "RoomFull")
        self.names.append(name.strip())
        return len(self.names) - 1

    def start(self, seat: int, version: int) -> Game:
        require(seat == 0, "Forbidden")
        require(self.game is None, "MatchAlreadyStarted")
        require(version == len(self.names) - 1, "StaleVersion")
        require(len(self.names) >= 2, "NotEnoughPlayers")
        self.game = Game(self.names, "a88fb306-5e1d-4479-a5c6-551ec3da43fa", self.seed)
        return self.game

    def submit(self, seat: int, data: Json) -> Json:
        if self.game is None or not 0 <= seat < len(self.names):
            raise Refusal("MatchNotFound")
        key = (seat, data["commandId"])
        if key in self.receipts:
            body, answer = self.receipts[key]
            require(body == data, "IdempotencyConflict")
            return deepcopy(answer)
        self.game.move(
            seat, data["expectedVersion"], data["cardId"], data["territoryId"], data["side"]
        )
        result = self.game.view()
        self.receipts[key] = (data.copy(), deepcopy(result))
        return result
