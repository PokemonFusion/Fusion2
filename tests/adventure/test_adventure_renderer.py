import contextlib
import types

import pytest

from pokemon.adventures import renderer, sessions
from tests.adventure.test_adventure_sessions import DummyRoom


@pytest.fixture(autouse=True)
def isolated_reservation_locks(monkeypatch):
    """These render doubles have no database or database row locks."""
    monkeypatch.setattr(sessions.transaction, "atomic", contextlib.nullcontext)
    monkeypatch.setattr(sessions, "_lock_object", lambda _obj: None)
    monkeypatch.setattr("pokemon.adventures.progress.ensure_participation", lambda *_args: None)


class DummyDB(types.SimpleNamespace):
    pass


class DummyPlayer:
    _next_id = 800

    def __init__(self):
        self.id = DummyPlayer._next_id
        DummyPlayer._next_id += 1
        self.key = "Player"
        self.db = DummyDB()
        self.ndb = DummyDB()
        self.location = None

    def move_to(self, destination, quiet=False):
        self.location = destination
        return True


class FakeQuerySet:
    def __init__(self, items):
        self.items = list(items)

    def first(self):
        return self.items[0] if self.items else None


class FakeSessionManager:
    def __init__(self):
        self.store = {}

    def create(self, **kwargs):
        session = FakeAdventureSession(**kwargs)
        self.store[session.pk] = session
        return session

    def select_for_update(self):
        return self

    def filter(self, **kwargs):
        items = list(self.store.values())
        for key, value in kwargs.items():
            attr = "pk" if key == "pk" else key
            items = [item for item in items if getattr(item, attr) == value]
        return FakeQuerySet(items)


class FakeAdventureSession:
    objects = FakeSessionManager()
    _next_id = 1

    def __init__(self, **kwargs):
        self.pk = FakeAdventureSession._next_id
        self.id = self.pk
        FakeAdventureSession._next_id += 1
        for key, value in kwargs.items():
            setattr(self, key, value)
        self.completed_at = kwargs.get("completed_at")

    @property
    def leader_id(self):
        return getattr(self.leader, "id", None)

    @property
    def instance_room_id(self):
        return getattr(self.instance_room, "id", None)

    def save(self, update_fields=None):
        self.__class__.objects.store[self.pk] = self


def test_render_session_shows_location_map_exits_and_objectives(monkeypatch):
    FakeAdventureSession.objects = FakeSessionManager()
    FakeAdventureSession._next_id = 1
    hall = DummyRoom("Adventure Hall", adventure_hall=True)
    instance = DummyRoom("Adventure Instance Room #1", adventure_instance=True)
    hall.post_mission(instance)
    player = DummyPlayer()
    player.location = hall
    monkeypatch.setattr(sessions, "_session_model", lambda: FakeAdventureSession)
    session = sessions.start_session(player, "alpha_meadow").session
    sessions.move_session(player, "north")

    text = renderer.render_session(session)

    assert "Alpha Meadow Survey" in text
    assert "Tall Grass Path" in text
    assert "Map:" in text
    assert "Exits: east, north, south" in text
    assert "[ ] Reach the Old Tree." in text
    assert "+adventure/choose wild\n+adventure/choose trainer" in text


@pytest.mark.parametrize("columns", [40, 80, 120])
def test_linear_adventure_includes_actions_and_spoken_progress(columns):
    """Keep fork choices, completed steps and returns legible without the map."""
    player = DummyPlayer()
    player.ndb.cols = columns
    player.db.ui_mode = "sr"
    session = types.SimpleNamespace(
        template_key="alpha_meadow", metadata={"template_version": 2},
        current_node="tall_grass", objective_progress={"reach_old_tree": 1},
    )
    text = renderer.render_session(session, player)
    assert "Map:" not in text and "[ ]" not in text and "----" not in text
    assert "Done: Reach the Old Tree." in text
    assert "Not done: Search the Old Tree." in text
    assert text.index("Exits:") < text.index("+adventure/choose wild") < text.index("Objectives:")
    assert "+adventure/choose trainer" in text
    assert max(map(len, text.splitlines())) <= columns
    session.current_node = "small_pond"
    assert "\n+adventure/search\n" in renderer.render_session(session, player)
    session.metadata["return_pending"] = True
    pending = renderer.render_session(session, player)
    assert "+adventure/search" not in pending and "+adventure/leave" in pending
    assert "Map:" in renderer.render_session(session, DummyPlayer())


def test_render_for_room_uses_matching_active_session(monkeypatch):
    FakeAdventureSession.objects = FakeSessionManager()
    FakeAdventureSession._next_id = 1
    hall = DummyRoom("Adventure Hall", adventure_hall=True)
    instance = DummyRoom("Adventure Instance Room #1", adventure_instance=True)
    hall.post_mission(instance)
    player = DummyPlayer()
    player.location = hall
    monkeypatch.setattr(sessions, "_session_model", lambda: FakeAdventureSession)
    sessions.start_session(player, "alpha_meadow")

    text = renderer.render_for_room(instance, player)

    assert text is not None
    assert "Meadow Entrance" in text


def test_render_for_room_keeps_completed_session_visible_before_leave(monkeypatch):
    import contextlib

    from pokemon.adventures import progress

    monkeypatch.setattr(sessions.transaction, "atomic", contextlib.nullcontext)
    monkeypatch.setattr(progress, "record_encounter_result", lambda *_args: None)
    monkeypatch.setattr(progress, "safe_finalize_completion", lambda _session: "")
    FakeAdventureSession.objects = FakeSessionManager()
    FakeAdventureSession._next_id = 1
    hall = DummyRoom("Adventure Hall", adventure_hall=True)
    instance = DummyRoom("Adventure Instance Room #1", adventure_instance=True)
    hall.post_mission(instance)
    player = DummyPlayer()
    player.location = hall
    monkeypatch.setattr(sessions, "_session_model", lambda: FakeAdventureSession)
    sessions.start_session(player, "alpha_meadow")
    sessions.move_session(player, "north")
    session = sessions.get_active_session_for_player(player)
    sessions.choose_session_route(player, "wild")
    sessions.resolve_encounter_result(session.pk, player, "win")
    sessions.move_session(player, "north")
    sessions.search_session(player)
    sessions.move_session(player, "south")
    sessions.move_session(player, "south")

    text = renderer.render_for_room(instance, player)

    assert text is not None
    assert "Meadow Entrance" in text
    assert "Adventure complete. Use +adventure/leave to return." in text
