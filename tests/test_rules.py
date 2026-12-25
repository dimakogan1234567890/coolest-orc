import unittest
from contextlib import redirect_stdout
from io import StringIO

from model.demo import command, demo
from model.rules import CARDS, Field, Game, Refusal, Room, counts, leaders, profile


class Rules(unittest.TestCase):
    def setUp(self):
        self.room = Room()
        self.room.join("ABC234", "Анна")
        self.room.join("ABC234", "Борис")

    def test_room(self):
        with self.assertRaisesRegex(Refusal, "InvalidName"):
            self.room.join("ABC234", " " * 5)
        with self.assertRaisesRegex(Refusal, "InvalidName"):
            self.room.join("ABC234", "a" * 25)
        with self.assertRaisesRegex(Refusal, "RoomNotFound"):
            self.room.join("ABC222", "В")
        for i in (2, 3):
            self.assertEqual(self.room.join("ABC234", str(i)), i)
        with self.assertRaisesRegex(Refusal, "RoomFull"):
            self.room.join("ABC234", "Д")
        self.assertEqual(len(self.room.names), 4)

    def test_start(self):
        solo = Room()
        solo.join(solo.code, "А")
        with self.assertRaisesRegex(Refusal, "NotEnoughPlayers"):
            solo.start(0, 0)
        with self.assertRaisesRegex(Refusal, "Forbidden"):
            self.room.start(1, 1)
        with self.assertRaisesRegex(Refusal, "StaleVersion"):
            self.room.start(0, 0)
        with self.assertRaisesRegex(Refusal, "MatchNotFound"):
            self.room.submit(0, {})
        self.room.start(0, 1)
        with self.assertRaisesRegex(Refusal, "MatchAlreadyStarted"):
            self.room.join("ABC234", "В")
        with self.assertRaisesRegex(Refusal, "MatchAlreadyStarted"):
            self.room.start(0, 1)

    def test_deal(self):
        self.assertEqual(len(CARDS), 124)
        self.assertEqual(
            [sum(c.kind == "orc" and c.front.bit_count() == n for c in CARDS) for n in range(1, 6)],
            [40, 40, 20, 10, 2],
        )
        g = Game(["A", "B", "C", "D"], "test", 5)
        self.assertEqual(sorted(map(len, g.hands)), [5, 5, 5, 6])
        self.assertEqual(len(g.deck), 103)
        self.assertEqual(len(g.fields), 5)
        self.conservation(g)

    def conservation(self, g):
        all_cards = (
            g.deck
            + g.discard
            + sum(g.hands, [])
            + [k for t in g.fields for row in t.rows for k, _ in row]
        )
        self.assertEqual(sorted(all_cards), list(range(124)))
        self.assertGreaterEqual(len(g.deck), 10)

    def test_invalid_moves_are_atomic(self):
        g = self.room.start(0, 1)
        initial = g.view()
        for seat, c, v, t, e in [
            (1 - g.turn, 0, 0, 0, "WrongPlayer"),
            (g.turn, g.deck[0], 0, 0, "CardNotInHand"),
            (g.turn, 1, 1, 0, "StaleVersion"),
            (g.turn, 1, 0, -1, "InvalidRequest"),
        ]:
            with self.assertRaisesRegex(Refusal, e):
                g.move(seat, v, c, t, 1)
            self.assertEqual(initial, g.view())

    def test_twins(self):
        t = Field(2)
        with self.assertRaisesRegex(Refusal, "InvalidSide"):
            t.apply(0, CARDS[112], 0)
        t.apply(0, CARDS[112], 2)
        t.apply(1, CARDS[113], 1)
        self.assertEqual(counts(t.rows[0], 0), [1, 1, 1, 0, 0])
        self.assertEqual(counts(t.rows[1], 0), [0, 0, 1, 1, 1])

    def test_full_and_weapon(self):
        t = Field(2)
        for i in range(4):
            t.apply(0, CARDS[i], 1)
        with self.assertRaisesRegex(Refusal, "TerritoryFull"):
            t.apply(0, CARDS[5], 1)
        with self.assertRaisesRegex(Refusal, "InvalidSide"):
            t.apply(0, CARDS[114], 1)
        for i in [114, 115]:
            t.apply(0, CARDS[i], 0)
        self.assertEqual(counts(t.rows[0], t.off), [0] * 5)
        for i in (4, 5, 6, 8):
            t.apply(1, CARDS[i], 1)
        self.assertEqual(t.winners, [1])
        with self.assertRaisesRegex(Refusal, "TerritoryClosed"):
            t.apply(1, CARDS[116], 0)

    def test_rank(self):
        self.assertGreater(profile([2, 2, 0, 0, 0]), profile([0, 0, 0, 0, 2]))
        self.assertGreater(profile([3, 0, 0, 0, 0]), profile([2, 2, 2, 2, 2]))
        self.assertGreater(profile([0, 0, 0, 0, 4]), profile([4, 0, 0, 0, 0]))
        self.assertEqual(leaders([3, 2, 1, 0]), [0])
        self.assertEqual(leaders([2, 2, 1, 0]), [0, 1])

    def test_shared_territory(self):
        t = Field(3)
        for seat, ids in enumerate([[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 16]]):
            for i in ids:
                t.apply(seat, CARDS[i], 1)
        self.assertEqual(t.winners, [0, 1])

    def test_replay(self):
        g = self.room.start(0, 1)
        seat = g.turn
        req = command(g)
        result = self.room.submit(seat, req)
        self.assertEqual([len(g.hands[seat]), len(g.hands[g.turn])], [5, 6])
        self.room.submit(g.turn, command(g))
        self.assertEqual(self.room.submit(seat, req), result)
        self.assertEqual(g.version, 2)
        with self.assertRaisesRegex(Refusal, "IdempotencyConflict"):
            self.room.submit(seat, dict(req, territoryId=4))
        with self.assertRaisesRegex(Refusal, "MatchNotFound"):
            self.room.submit(8, req)

    def test_waiting_and_finish(self):
        waited = 0
        for n in (2, 3, 4):
            for seed in range(10):
                g = Game(list("ABCD")[:n], "test", seed)
                while g.turn >= 0:
                    g.move(g.turn, g.version, *g.available()[0])
                    self.conservation(g)
                    for seat in g.waiting:
                        self.assertEqual(len(g.hands[seat]), 6)
                        self.assertNotEqual(seat, g.turn)
                        waited += 1
                self.assertEqual(g.available(), [])
                end = g.view()
                self.assertTrue(end["winnerSeats"])
                self.assertEqual(end, g.view())
                self.assertTrue(all(t.winners for t in g.fields))
                with self.assertRaisesRegex(Refusal, "MatchFinished"):
                    g.move(0, g.version, 0, 0, 1)
        self.assertGreater(waited, 0)

    def test_demo(self):
        output = StringIO()
        with redirect_stdout(output):
            demo()
        self.assertIn("46. Закрыты 5 территорий. Очки: [3, 2]", output.getvalue())
