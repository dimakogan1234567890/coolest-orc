import json
import unittest
from pathlib import Path

from openapi_schema_validator import OAS30Validator
from openapi_spec_validator import validate

from model.demo import command
from model.rules import Room

api = json.loads(Path("api/openapi.json").read_text(encoding="utf-8"))


def model_schema(name):
    schema = api["components"]["schemas"][name]
    return OAS30Validator(
        dict(schema, components=api["components"]), format_checker=OAS30Validator.FORMAT_CHECKER
    )


class Contract(unittest.TestCase):
    def test_openapi(self):
        validate(api)
        self.assertEqual(len(api["paths"]), 8)
        for item in api["paths"].values():
            for operation in item.values():
                for reply in operation["responses"].values():
                    self.assertIn("X-Request-Id", reply["headers"])

    def test_shapes(self):
        room = Room()
        room.join(room.code, "А")
        room.join(room.code, "Б")
        g = room.start(0, 1)
        view = model_schema("MatchView")
        move = model_schema("PlayMove")
        view.validate(g.view())
        while g.turn >= 0:
            req = command(g)
            move.validate(req)
            view.validate(room.submit(g.turn, req))
        self.assertFalse(view.is_valid(dict(g.view(), seed=42)))
        self.assertFalse(view.is_valid(dict(g.view(), token="private")))

    def test_invalid_payloads(self):
        body = dict(
            commandId="7713ca38-34fa-4fb9-9031-2328a768f0ee",
            expectedVersion=0,
            cardId=0,
            territoryId=0,
            side=1,
        )
        schema = model_schema("PlayMove")
        self.assertTrue(schema.is_valid(body))
        for bad in (
            dict(cardId=124),
            dict(side=3),
            dict(expectedVersion=-1),
            dict(territoryId=5),
            dict(playerId=1),
        ):
            self.assertFalse(schema.is_valid({**body, **bad}))
        join = model_schema("JoinRoom")
        for code, ok in (("ABC234", True), ("abc234", False), ("ABC123", False), ("", False)):
            self.assertEqual(
                join.is_valid(dict(roomCode=code, displayName="А", commandId=body["commandId"])), ok
            )
