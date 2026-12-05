"""Adventure session lifecycle and objective helpers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from functools import wraps
import logging
from typing import Any, Iterable

from django.db import DatabaseError, IntegrityError, transaction
from django.utils import timezone

from .constants import (
    ADVENTURE_BOARD_ATTR,
    ADVENTURE_HALL_ATTR,
    ADVENTURE_INSTANCE_ATTR,
    ADVENTURE_OFFERS_ATTR,
    ADVENTURE_SESSION_ATTR,
    DEFAULT_SESSION_MINUTES,
    STATE_ABANDONED,
    STATE_ACTIVE,
    STATE_COMPLETED,
    STATE_EXPIRED,
)
from .interlocks import inspect_adventure_battle, room_battle_ids
from .templates import (
    AdventureObjective,
    AdventureTemplate,
    get_session_template,
    get_template,
    get_template_revision,
    initial_objective_progress,
    validate_template,
)


@dataclass
class AdventureActionResult:
    """Return value for player-facing Adventure actions."""

    ok: bool
    message: str
    session: Any | None = None
    data: Any | None = None


class AdmissionError(Exception):
    """Roll back a take when the character could not enter."""


class ReturnMovementError(Exception):
    """Roll back an incomplete physical return while retaining its intent."""


def _session_model():
    from pokemon.models.adventures import AdventureSession

    return AdventureSession


def _lock_object(obj: Any) -> None:
    """Serialize writers in battle order: room, character, then session."""
    from evennia.objects.models import ObjectDB

    ObjectDB.objects.select_for_update().get(pk=_object_id(obj))


def _now():
    try:
        return timezone.now()
    except Exception:
        return datetime.now(dt_timezone.utc)


def _db_attr(obj: Any, attr: str, default: Any = None) -> Any:
    db = getattr(obj, "db", None)
    if db is None:
        return default
    try:
        value = getattr(db, attr)
    except Exception:
        return default
    return default if value is None else value


def _set_db_attr(obj: Any, attr: str, value: Any) -> None:
    db = getattr(obj, "db", None)
    if db is not None:
        setattr(db, attr, value)


def _del_db_attr(obj: Any, attr: str) -> None:
    db = getattr(obj, "db", None)
    if db is None:
        return
    try:
        if hasattr(db, attr):
            delattr(db, attr)
    except Exception:
        pass


def _del_db_attr_if_points_to(obj: Any, attr: str, session_id: Any) -> None:
    if _ids_match(_db_attr(obj, attr), session_id):
        delattr(obj.db, attr)


def _object_id(obj: Any) -> Any:
    if obj is None:
        return None
    return getattr(obj, "id", getattr(obj, "pk", None))


def _session_id(session: Any) -> Any:
    return getattr(session, "pk", getattr(session, "id", None))


def _ids_match(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return False
    return str(left) == str(right)


def _query_first(queryset: Any) -> Any | None:
    first = getattr(queryset, "first", None)
    if callable(first):
        return first()
    try:
        return next(iter(queryset))
    except StopIteration:
        return None
    except TypeError:
        return None


def _save_session(session: Any, fields: Iterable[str] | None = None) -> None:
    save = getattr(session, "save", None)
    if not callable(save):
        return
    if fields is None:
        save()
        return
    try:
        save(update_fields=list(fields))
    except TypeError:
        save()


def _search_object(query: Any) -> list[Any]:
    if query is None:
        return []
    if not isinstance(query, str):
        return [query]
    try:
        from evennia import search_object
    except Exception:
        return []
    try:
        return list(search_object(query))
    except Exception:
        return []


def get_session_by_id(session_id: Any, *, for_update: bool = False) -> Any | None:
    """Return an AdventureSession by primary key."""

    if session_id in (None, ""):
        return None
    try:
        resolved_id = int(session_id)
    except (TypeError, ValueError):
        resolved_id = session_id
    manager = _session_model().objects
    if for_update:
        manager = manager.select_for_update()
    try:
        return _query_first(manager.filter(pk=resolved_id))
    except Exception:
        return _query_first(manager.filter(id=resolved_id))


def _is_expired(session: Any) -> bool:
    expires_at = getattr(session, "expires_at", None)
    if not expires_at:
        return False
    try:
        return expires_at <= _now()
    except TypeError:
        return False


def _is_active_session(session: Any) -> bool:
    if session is None:
        return False
    if not getattr(session, "holds_instance", True):
        return False
    if getattr(session, "state", None) != STATE_ACTIVE:
        return False
    if getattr(session, "completed_at", None) is not None:
        return False
    if (getattr(session, "metadata", None) or {}).get("return_pending"):
        return False
    if _is_expired(session):
        if expire_session(session):
            return False
    return not (getattr(session, "metadata", None) or {}).get("return_pending")


def _is_current_session(session: Any, *, allow_completed: bool = False) -> bool:
    if session is None or not getattr(session, "holds_instance", True):
        return False
    if _is_active_session(session):
        return True
    return allow_completed and (getattr(session, "state", None) == STATE_COMPLETED
                                or bool((getattr(session, "metadata", None) or {}).get("return_pending")))


def _session_belongs_to_player(session: Any, player: Any) -> bool:
    return _ids_match(
        getattr(session, "leader_id", _object_id(getattr(session, "leader", None))),
        _object_id(player),
    )


def _session_uses_room(session: Any, room: Any) -> bool:
    return _ids_match(
        getattr(session, "instance_room_id", _object_id(getattr(session, "instance_room", None))),
        _object_id(room),
    )


def _player_pointer_session(player: Any, *, allow_completed: bool = False) -> tuple[Any | None, bool, bool]:
    session_id = _db_attr(player, ADVENTURE_SESSION_ATTR)
    if session_id in (None, "", False):
        return None, False, False

    session = get_session_by_id(session_id)
    if session is None:
        _del_db_attr(player, ADVENTURE_SESSION_ATTR)
        return None, True, False
    if not _session_belongs_to_player(session, player):
        _del_db_attr(player, ADVENTURE_SESSION_ATTR)
        return None, True, False
    if _is_current_session(session, allow_completed=allow_completed):
        return session, True, getattr(session, "state", None) == STATE_COMPLETED
    if getattr(session, "state", None) == STATE_COMPLETED or (getattr(session, "metadata", None) or {}).get("return_pending"):
        return None, True, True

    _del_db_attr(player, ADVENTURE_SESSION_ATTR)
    return None, True, False


def _restore_active_session_for_player(player: Any) -> Any | None:
    model = _session_model()
    try:
        session = _query_first(model.objects.filter(leader=player, holds_instance=True))
    except Exception:
        return None
    if not _is_current_session(session, allow_completed=True) or not _session_belongs_to_player(session, player):
        return None

    session_id = _session_id(session)
    _set_db_attr(player, ADVENTURE_SESSION_ATTR, session_id)
    instance_room = getattr(session, "instance_room", None)
    if instance_room is not None:
        room_session = get_session_by_id(_db_attr(instance_room, ADVENTURE_SESSION_ATTR))
        if not _is_current_session(room_session, allow_completed=True):
            _set_db_attr(instance_room, ADVENTURE_SESSION_ATTR, session_id)
    return session


def get_active_session_for_player(player: Any) -> Any | None:
    """Return the player's active solo Adventure session, if any."""

    session, had_pointer, completed_pointer = _player_pointer_session(player, allow_completed=False)
    if session is not None:
        return session
    if had_pointer and completed_pointer:
        return None
    restored = _restore_active_session_for_player(player)
    return restored if _is_active_session(restored) else None


def get_current_session_for_player(player: Any) -> Any | None:
    """Return the player's active or completed-but-not-left Adventure session."""

    session, _had_pointer, _completed_pointer = _player_pointer_session(player, allow_completed=True)
    if session is not None:
        return session
    return _restore_active_session_for_player(player)


def get_active_session_for_room(room: Any, looker: Any) -> Any | None:
    """Return the room session visible to ``looker``."""

    session = get_current_session_for_player(looker)
    if session is None or not _session_uses_room(session, room):
        return None
    session_id = _session_id(session)
    room_sid = _db_attr(room, ADVENTURE_SESSION_ATTR)
    if not _ids_match(room_sid, session_id):
        room_session = get_session_by_id(room_sid)
        if _is_current_session(room_session, allow_completed=True):
            return None
        _set_db_attr(room, ADVENTURE_SESSION_ATTR, session_id)
    return session


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.lower() in {"true", "yes", "1", "on"}
    return bool(value)


def _resolve_room_refs(raw_refs: Any) -> list[Any]:
    if not raw_refs:
        return []
    if isinstance(raw_refs, str):
        refs = [part.strip() for part in raw_refs.split(",") if part.strip()]
    elif isinstance(raw_refs, Iterable):
        refs = list(raw_refs)
    else:
        refs = [raw_refs]
    rooms: list[Any] = []
    for ref in refs:
        rooms.extend(_search_object(ref))
    return rooms


def find_instance_rooms(hall: Any) -> list[Any]:
    """Find candidate Adventure instance rooms for ``hall``."""

    candidates = _resolve_room_refs(_db_attr(hall, "adventure_instance_rooms"))

    seen: set[str] = set()
    rooms: list[Any] = []
    for room in candidates:
        identifier = str(_object_id(room) or id(room))
        if identifier in seen:
            continue
        seen.add(identifier)
        if _as_bool(_db_attr(room, ADVENTURE_INSTANCE_ATTR, False)):
            rooms.append(room)
    return rooms


def _room_has_active_battle(room: Any) -> bool:
    battles = _db_attr(room, "battles", [])
    return bool(battles)


def room_is_available(room: Any) -> bool:
    """Return whether an Adventure instance room can be reserved."""

    if not _as_bool(_db_attr(room, ADVENTURE_INSTANCE_ATTR, False)):
        return False
    if _room_has_active_battle(room) or room_battle_ids(room):
        return False
    contents_get = getattr(room, "contents_get", None)
    if callable(contents_get) and contents_get(content_type="character"):
        return False
    if _query_first(_session_model().objects.filter(instance_room=room, holds_instance=True)):
        return False
    session_id = _db_attr(room, ADVENTURE_SESSION_ATTR)
    if not session_id:
        return True
    session = get_session_by_id(session_id)
    if _is_current_session(session, allow_completed=True):
        return False
    _del_db_attr(room, ADVENTURE_SESSION_ATTR)
    return True


def find_available_instance_room(hall: Any) -> Any | None:
    """Return the first unused Adventure instance room for ``hall``."""

    for room in find_instance_rooms(hall):
        if room_is_available(room):
            return room
    return None


def _objective_done(progress: dict[str, int], objective: AdventureObjective) -> bool:
    return int(progress.get(objective.key, 0) or 0) >= 1


def _set_objective_done(progress: dict[str, int], objective: AdventureObjective) -> bool:
    if _objective_done(progress, objective):
        return False
    progress[objective.key] = 1
    return True


def _required_before_return_complete(
    template: AdventureTemplate,
    progress: dict[str, int],
    return_objective: AdventureObjective,
) -> bool:
    for objective in template.objectives:
        if objective is return_objective:
            continue
        if objective.required and not _objective_done(progress, objective):
            return False
    return True


def _all_required_complete(template: AdventureTemplate, progress: dict[str, int]) -> bool:
    return all(not objective.required or _objective_done(progress, objective) for objective in template.objectives)


def _mark_completed(session: Any) -> None:
    """Mark objectives complete; reward delivery follows the session save."""

    if getattr(session, "state", None) == STATE_COMPLETED:
        return
    session.state = STATE_COMPLETED
    session.completed_at = _now()


def _completion_reward_message(session: Any) -> str:
    """Attempt rewards only after completion has been persisted."""

    if getattr(session, "state", None) != STATE_COMPLETED:
        return ""
    from .progress import safe_finalize_completion

    return safe_finalize_completion(session)


def update_location_objectives(session: Any) -> bool:
    """Apply objectives caused by the session's current virtual node."""

    template = get_session_template(session)
    if template is None:
        return False
    progress = dict(getattr(session, "objective_progress", None) or {})
    changed = False
    for objective in template.objectives:
        if objective.target_node != getattr(session, "current_node", ""):
            continue
        if objective.type == "reach":
            changed = _set_objective_done(progress, objective) or changed
        elif objective.type == "return" and _required_before_return_complete(template, progress, objective):
            changed = _set_objective_done(progress, objective) or changed
    # The survey needs no encounter, but a chosen route must finish first.
    # In particular, a failed result save cannot be bypassed by walking home.
    encounter_pending = (getattr(session, "metadata", None) or {}).get("encounter_state") == "pending"
    if _all_required_complete(template, progress) and not encounter_pending:
        _mark_completed(session)
        changed = True
    session.objective_progress = progress
    return changed


def board_offers(hall: Any) -> list[AdventureTemplate]:
    """Read published revisions from the mission board in this Hall."""

    if not _as_bool(_db_attr(hall, ADVENTURE_HALL_ATTR, False)):
        return []
    board = _db_attr(hall, ADVENTURE_BOARD_ATTR)
    if not _ids_match(_object_id(getattr(board, "location", None)), _object_id(hall)):
        return []
    offers = _db_attr(board, ADVENTURE_OFFERS_ATTR, {})
    if not isinstance(offers, Mapping):
        return []
    return [
        template for key, version in offers.items()
        if type(version) is int
        and (template := get_template_revision(key, version)) is not None
        and template.status == "active"
    ]


def _offered_template(hall: Any, requested: AdventureTemplate) -> AdventureTemplate | None:
    """Match a mission's stable key against the current board offers."""

    return next((template for template in board_offers(hall) if template.key == requested.key), None)


def start_session(player: Any, template_key: str) -> AdventureActionResult:
    """Take a mission and enter in one transaction with its participation receipt."""

    gate = inspect_adventure_battle(player)
    if gate.active_battle or gate.pending_result:
        return AdventureActionResult(False, gate.message)
    if get_current_session_for_player(player):
        return AdventureActionResult(False, "You are already in an adventure.")

    template = get_template(template_key)
    if template is None:
        return AdventureActionResult(False, "No adventure by that name was found.")
    hall = getattr(player, "location", None)
    if not hall or not _as_bool(_db_attr(hall, ADVENTURE_HALL_ATTR, False)):
        return AdventureActionResult(False, "You need to start adventures from the Adventure Hall.")
    _refresh_board(hall)
    if _offered_template(hall, template) is None:
        return AdventureActionResult(False, "That mission is unavailable at this board. Use +adventure/board for current offers.")

    for room in sorted(find_instance_rooms(hall), key=lambda candidate: _object_id(candidate)):
        try:
            with transaction.atomic():
                _lock_object(room)
                _lock_object(player)
                _lock_object(hall)
                if get_current_session_for_player(player):
                    return AdventureActionResult(False, "You are already in an adventure.")
                gate = inspect_adventure_battle(player)
                if gate.active_battle or gate.pending_result:
                    return AdventureActionResult(False, gate.message)
                if not _ids_match(_object_id(getattr(player, "location", None)), _object_id(hall)):
                    return AdventureActionResult(False, "You need to start adventures from the Adventure Hall.")
                _refresh_board(hall)
                offered = _offered_template(hall, template)
                if offered is None:
                    return AdventureActionResult(False, "That mission is unavailable at this board. Use +adventure/board for current offers.")
                errors = validate_template(offered)
                if errors:
                    return AdventureActionResult(False, "Adventure template is not valid: " + "; ".join(errors))
                if room in find_instance_rooms(hall) and room_is_available(room):
                    return _create_reserved_session(player, hall, room, offered)
        except AdmissionError:
            _restore_admission_cache(player, room, hall)
            return AdventureActionResult(False, "The adventure room could not be entered. Use +adventure/take to try again.")
        except IntegrityError:
            _restore_admission_cache(player, room, hall)
            return AdventureActionResult(False, "An adventure reservation changed. Please try again.")
        except DatabaseError:
            _restore_admission_cache(player, room, hall)
            raise
    return AdventureActionResult(False, "No adventure instance rooms are available right now. Please try again shortly.")


def _refresh_board(hall: Any) -> None:
    """Refresh cached offers after acquiring the installation's Hall lock."""

    attributes = getattr(hall, "attributes", None)
    if attributes is not None:
        attributes.reset_cache()
    board = _db_attr(hall, ADVENTURE_BOARD_ATTR)
    if getattr(board, "attributes", None) is not None:
        board.attributes.reset_cache()


def _create_reserved_session(player: Any, hall: Any, instance_room: Any,
                             template: AdventureTemplate) -> AdventureActionResult:
    """Create and enter the run while its character and room locks are held."""
    now = _now()
    session = _session_model().objects.create(
        template_key=template.key,
        state=STATE_ACTIVE,
        leader=player,
        instance_room=instance_room,
        return_location=hall,
        current_node=template.start_node,
        visited_nodes=[template.start_node],
        objective_progress=initial_objective_progress(template),
        started_at=now,
        expires_at=now + timedelta(minutes=DEFAULT_SESSION_MINUTES),
        metadata={"template_version": template.version},
        holds_instance=True,
    )

    from .progress import ensure_participation

    ensure_participation(session, player)

    _set_db_attr(player, ADVENTURE_SESSION_ATTR, getattr(session, "pk", getattr(session, "id", None)))
    _set_db_attr(instance_room, ADVENTURE_SESSION_ATTR, getattr(session, "pk", getattr(session, "id", None)))
    move_to = getattr(player, "move_to", None)
    try:
        entered = callable(move_to) and move_to(instance_room, quiet=True)
    except Exception as error:
        logging.getLogger(__name__).exception("Adventure %s entry move failed", _session_id(session))
        raise AdmissionError from error
    if not entered or not _session_uses_room(session, getattr(player, "location", None)):
        raise AdmissionError

    return AdventureActionResult(
        True,
        f"Started {template.name}.",
        session=session,
    )


def _restore_admission_cache(player: Any, room: Any, hall: Any) -> None:
    """Discard cached markers and movement rolled back by the database."""

    if hasattr(player, "refresh_from_db"):
        # Evennia's identity map can resolve a model refresh to the same
        # rolled-back Python instance. Fetch the scalar FK directly instead.
        from evennia.objects.models import ObjectDB

        player.db_location_id = ObjectDB.objects.values_list("db_location_id", flat=True).get(pk=player.pk)
    for obj in (player, room):
        if getattr(obj, "attributes", None) is not None:
            obj.attributes.reset_cache()
    for location in (hall, room):
        if getattr(location, "contents_cache", None) is not None:
            location.contents_cache.init()


def _locked_run(player, session):
    """Refresh the reserved run while holding the room and character locks."""
    if session.instance_room is not None:
        _lock_object(session.instance_room)
    _lock_object(player)
    return get_session_by_id(_session_id(session), for_update=True)


def _active_action(action):
    """Serialize objective and route writes with terminal return intents."""
    @wraps(action)
    def run(player, *args, **kwargs):
        session = get_current_session_for_player(player)
        if session:
            with transaction.atomic():
                current = _locked_run(player, session)
                if current and current.holds_instance:
                    if (current.metadata or {}).get("return_pending"):
                        return AdventureActionResult(False, "Your return is pending. Use +adventure/leave.", current)
                    if current.state == STATE_ACTIVE:
                        return action(player, current, *args, **kwargs)
        return AdventureActionResult(False, "You are not in an adventure.")
    return run


@_active_action
def choose_session_route(player: Any, session: Any, choice_key: str) -> AdventureActionResult:
    """Lock an authored route choice and return its encounter definition."""

    gate = inspect_adventure_battle(player, session)
    if gate.blocks_route_retry:
        return AdventureActionResult(False, gate.message, session=session)
    template = get_session_template(session)
    node = template.nodes.get(getattr(session, "current_node", "")) if template else None
    if node is None:
        return AdventureActionResult(False, "This adventure location is missing.", session=session)
    if not node.choices:
        return AdventureActionResult(False, "There is no route choice here.", session=session)

    metadata = dict(getattr(session, "metadata", None) or {})
    if metadata.get("route_key"):
        existing = next(
            (item for item in node.choices if item.key.lower() == (choice_key or "").strip().lower()),
            None,
        )
        if (
            metadata.get("encounter_state") == "pending"
            and existing is not None
            and existing.key == metadata.get("route_key")
        ):
            return AdventureActionResult(
                True,
                f"Retrying route encounter: {existing.label}.",
                session=session,
                data=existing,
            )
        return AdventureActionResult(False, "You have already chosen a route.", session=session)
    query = (choice_key or "").strip().lower()
    choice = next((item for item in node.choices if item.key.lower() == query), None)
    if choice is None:
        available = ", ".join(item.key for item in node.choices)
        return AdventureActionResult(False, f"Choose one of: {available}.", session=session)

    metadata.update(
        {
            "route_key": choice.key,
            "outcome_key": choice.outcome_key or choice.key,
            "encounter_state": "pending",
            "encounter_result": "",
        }
    )
    session.metadata = metadata
    _save_session(session, fields=("metadata", "updated_at"))
    try:
        from .progress import record_choice

        record_choice(
            session,
            player,
            route_key=choice.key,
            outcome_key=choice.outcome_key or choice.key,
        )
    except Exception:
        pass
    return AdventureActionResult(True, f"Route chosen: {choice.label}.", session=session, data=choice)


def queue_encounter_result(session_id: Any, player: Any, result: str) -> str:
    """Keep the original terminal outcome through battle cleanup and reconnect."""

    if getattr(player, "db", None) is None:
        raise RuntimeError("Adventure result recovery requires character storage.")
    pending = dict(_db_attr(player, "pending_adventure_results", {}) or {})
    result = pending.setdefault(str(session_id), result)
    _set_db_attr(player, "pending_adventure_results", pending)
    return result


def clear_encounter_result(session_id: Any, player: Any) -> None:
    """Remove a saved outcome only after its Adventure records are committed."""

    pending = dict(_db_attr(player, "pending_adventure_results", {}) or {})
    pending.pop(str(session_id), None)
    _set_db_attr(player, "pending_adventure_results", pending)


def retry_encounter_results(player: Any) -> str:
    """Retry this character's saved outcomes without starting another battle."""

    pending = dict(_db_attr(player, "pending_adventure_results", {}) or {})
    if not pending:
        return "No Adventure encounter results are waiting to be retried."
    messages = []
    for session_id, outcome in pending.items():
        try:
            result = resolve_encounter_result(session_id, player, outcome)
            if result.ok:
                clear_encounter_result(session_id, player)
            messages.append(result.message)
        except Exception:
            messages.append("The encounter result is still pending. Use +adventure/retry again later.")
    return "\n".join(messages)


def resolve_encounter_result(session_id: Any, player: Any, result: str) -> AdventureActionResult:
    """Commit the objective and participation result together, once."""

    from .progress import record_encounter_result

    with transaction.atomic():
        candidate = get_session_by_id(session_id)
        if candidate is None or not _session_belongs_to_player(candidate, player):
            return AdventureActionResult(False, "Adventure session could not be matched.")
        room = getattr(candidate, "instance_room", None)
        if room is not None:
            _lock_object(room)
        _lock_object(player)
        session = get_session_by_id(session_id, for_update=True)
        if session is None or not _session_belongs_to_player(session, player):
            return AdventureActionResult(False, "Adventure session could not be matched.")
        metadata = dict(getattr(session, "metadata", None) or {})
        if metadata.get("encounter_state") == "resolved":
            # Repair participation rows missed by an older, partially applied result.
            record_encounter_result(session, player, metadata["encounter_result"])
            return AdventureActionResult(True, "This encounter was already resolved.", session=session)
        if metadata.get("encounter_state") != "pending":
            return AdventureActionResult(False, "No Adventure encounter is pending.", session=session)

        normalized = (result or "loss").strip().lower()
        if normalized not in {"win", "loss", "flee", "capture"}:
            normalized = "loss"
        record_encounter_result(session, player, normalized)
        metadata["encounter_state"] = "resolved"
        metadata["encounter_result"] = normalized
        session.metadata = metadata
        progress = dict(getattr(session, "objective_progress", None) or {})
        progress["resolve_encounter"] = 1
        session.objective_progress = progress
        if session.state == STATE_ACTIVE:
            update_location_objectives(session)
        _save_session(
            session,
            fields=("metadata", "objective_progress", "state", "completed_at", "updated_at"),
        )
    reward_message = _completion_reward_message(session)
    return AdventureActionResult(
        True,
        f"Encounter resolved ({normalized}). Continue the survey and return to the entrance. {reward_message}".strip(),
        session=session,
    )


@_active_action
def move_session(player: Any, session: Any, direction: str) -> AdventureActionResult:
    """Move the player's active Adventure session in a virtual direction."""

    normalized = _normalize_direction(direction)
    gate = inspect_adventure_battle(player, session)
    if gate.blocked:
        return AdventureActionResult(False, gate.message, session=session)
    template = get_session_template(session)
    if template is None:
        return AdventureActionResult(False, "This adventure template is missing.", session=session)
    node = template.nodes.get(getattr(session, "current_node", ""))
    if node is None:
        return AdventureActionResult(False, "This adventure location is missing.", session=session)
    target_key = node.exits.get(normalized)
    if not target_key:
        return AdventureActionResult(False, "You can't go that way.", session=session)

    session.current_node = target_key
    visited = list(getattr(session, "visited_nodes", None) or [])
    if target_key not in visited:
        visited.append(target_key)
    session.visited_nodes = visited
    update_location_objectives(session)
    _save_session(
        session,
        fields=("current_node", "visited_nodes", "objective_progress", "metadata", "state", "completed_at", "updated_at"),
    )
    target_node = template.nodes[target_key]
    message = f"You move {normalized} to {target_node.name}."
    if getattr(session, "state", None) == STATE_COMPLETED:
        message += " Adventure complete. Use +adventure/leave to return."
        reward_message = _completion_reward_message(session)
        if reward_message:
            message += f" {reward_message}"
    return AdventureActionResult(True, message, session=session)


@_active_action
def search_session(player: Any, session: Any) -> AdventureActionResult:
    """Resolve a search action in the player's current Adventure node."""

    gate = inspect_adventure_battle(player, session)
    if gate.blocked:
        return AdventureActionResult(False, gate.message, session=session)
    template = get_session_template(session)
    if template is None:
        return AdventureActionResult(False, "This adventure template is missing.", session=session)
    node = template.nodes.get(getattr(session, "current_node", ""))
    if node is None:
        return AdventureActionResult(False, "This adventure location is missing.", session=session)

    progress = dict(getattr(session, "objective_progress", None) or {})
    objective_key = node.search_objective
    objective = next((obj for obj in template.objectives if obj.key == objective_key), None)
    if objective is not None:
        if _objective_done(progress, objective):
            return AdventureActionResult(True, "You have already completed this search.", session=session)
        progress[objective.key] = 1
        session.objective_progress = progress
        update_location_objectives(session)
        _save_session(session, fields=("objective_progress", "metadata", "state", "completed_at", "updated_at"))
        message = node.search_text or "You find what you were looking for."
        reward_message = _completion_reward_message(session)
        if reward_message:
            message += f" {reward_message}"
        return AdventureActionResult(True, message, session=session)

    if node.search_text:
        return AdventureActionResult(True, node.search_text, session=session)
    return AdventureActionResult(True, "You search the area but find no objective clues.", session=session)


def leave_session(
    player: Any,
    *,
    session: Any | None = None,
    reason: str = STATE_ABANDONED,
    move_player: bool = True,
    return_location: Any | None = None,
) -> AdventureActionResult:
    """Leave and clean up the player's active Adventure session."""

    if session is None:
        session = _query_first(_session_model().objects.filter(leader_id=_object_id(player), holds_instance=True))
    if session is None:
        return AdventureActionResult(False, "You are not in an adventure.")

    if not _session_belongs_to_player(session, player):
        return AdventureActionResult(False, "This adventure belongs to another character.")
    room = session.instance_room
    destination = None
    current = session
    try:
        with transaction.atomic():
            current = _locked_run(player, session)
            if current is None or not current.holds_instance:
                return AdventureActionResult(False, "This adventure has already been released.", session)
            gate = inspect_adventure_battle(player, current)
            if gate.blocked:
                return AdventureActionResult(False, gate.message, current)
            metadata = dict(current.metadata or {})
            if not metadata.get("return_pending"):
                outcome = STATE_EXPIRED if _is_expired(current) else reason
                metadata["return_pending"] = STATE_COMPLETED if current.state == STATE_COMPLETED else outcome
                current.metadata = metadata
                _save_session(current, fields=("metadata", "updated_at"))

        with transaction.atomic():
            current = _locked_run(player, session)
            if current is None or not current.holds_instance:
                return AdventureActionResult(False, "This adventure has already been released.", session)
            gate = inspect_adventure_battle(player, current)
            if gate.blocked:
                return AdventureActionResult(False, gate.message, current)
            destination = _return_destination(player, current, return_location)
            result = _leave_reserved_session(player, current, move_player, destination)
    except (ReturnMovementError, DatabaseError):
        _restore_admission_cache(player, room, destination)
        return AdventureActionResult(False, "Your Adventure return was blocked. "
                                     "Your room is reserved. Use +adventure/leave to retry.", current or session)
    if result.ok:
        from .cmdsets import detach_movement_cmdset

        detach_movement_cmdset(player)
    return result


def _return_destination(player, session, override):
    """Prefer the original Hall, then the character home and world default home."""
    def usable(room):
        return (_object_id(room) is not None and not _session_uses_room(session, room)
                and not _as_bool(_db_attr(room, ADVENTURE_INSTANCE_ATTR))
                and "room" in getattr(room, "_content_types", ("room",)))

    for room in (override, session.return_location, getattr(player, "home", None)):
        if usable(room):
            return room
    from django.conf import settings

    return next((room for room in _search_object(settings.DEFAULT_HOME) if usable(room)), None)


def _leave_reserved_session(player, session, move_player, destination):
    """Commit physical return (or the offline login destination) and release together."""
    instance_room = session.instance_room
    location = getattr(player, "location", None)
    if not move_player and _session_uses_room(session, location):
        return AdventureActionResult(False, "The adventure room is still occupied.", session=session)
    if move_player:
        if destination is None:
            raise ReturnMovementError
        if location is None:
            _set_db_attr(player, "prelogout_location", destination)
        elif not _ids_match(_object_id(location), _object_id(destination)):
            try:
                moved = player.move_to(destination, quiet=True)
            except Exception as error:
                logging.getLogger(__name__).exception("Adventure %s return move failed", _session_id(session))
                raise ReturnMovementError from error
            if not moved or not _ids_match(_object_id(player.location), _object_id(destination)):
                raise ReturnMovementError
    _del_db_attr_if_points_to(player, ADVENTURE_SESSION_ATTR, _session_id(session))
    _del_db_attr_if_points_to(instance_room, ADVENTURE_SESSION_ATTR, _session_id(session))

    metadata = dict(session.metadata)
    session.state = metadata.pop("return_pending")
    session.metadata = metadata
    session.holds_instance = False
    _save_session(session, fields=("state", "metadata", "holds_instance", "updated_at"))

    template = get_session_template(session)
    session_name = template.name if template else session.template_key
    if session.state == STATE_COMPLETED:
        return AdventureActionResult(True, f"You complete {session_name} and return.", session=session)
    if session.state == STATE_EXPIRED:
        return AdventureActionResult(True, f"{session_name} expired. You return without a clear reward.", session)
    return AdventureActionResult(True, f"You leave {session_name}.", session=session)


def expire_session(session: Any) -> bool:
    """Expire only after combat, route and result recovery have finished."""

    leader = getattr(session, "leader", None)
    if leader is None:
        return False
    result = leave_session(leader, session=session, reason=STATE_EXPIRED)
    if result.session is not None:
        session.metadata = result.session.metadata
    if result.ok:
        session.state = result.session.state
        session.holds_instance = result.session.holds_instance
        if callable(getattr(leader, "msg", None)):
            leader.msg(result.message)
    return result.ok


def restore_session_battle(player: Any) -> Any | None:
    """Rebind the original owned Adventure battle without moving its controller.

    Recovery must use the session's reserved room, which may differ from the
    character's reconnect location. Ambiguous or foreign storage stays locked
    for recovery rather than being attached to another controller.
    """
    try:
        session = get_session_by_id(_db_attr(player, ADVENTURE_SESSION_ATTR))
        if (session is None or not _session_belongs_to_player(session, player)
                or getattr(session, "state", None) not in {STATE_ACTIVE, STATE_COMPLETED}):
            session = _query_first(_session_model().objects.filter(
                leader_id=_object_id(player), state=STATE_ACTIVE,
            ))
    except Exception:
        # Battle commands also call this optional fallback outside Adventures.
        return None
    if session is None or not _session_belongs_to_player(session, player):
        return None
    room = getattr(session, "instance_room", None)
    if room is None:
        return None
    room_sid = _db_attr(room, ADVENTURE_SESSION_ATTR)
    if not _ids_match(room_sid, _session_id(session)):
        other = get_session_by_id(room_sid)
        if _is_current_session(other, allow_completed=True):
            return None

    identities = {
        str(value) for name in ("battle_id", "battle_lock")
        if (value := _db_attr(player, name)) not in (None, "", False)
    }
    candidates = []
    for battle_id in room_battle_ids(room):
        if identities and identities != {str(battle_id)}:
            continue
        encounter = _db_attr(room, f"battle_{battle_id}_encounter", {})
        if not isinstance(encounter, Mapping):
            continue
        if (encounter.get("source_type") != "adventure"
                or not _ids_match(encounter.get("adventure_session_id"), _session_id(session))):
            continue
        trainers = _db_attr(room, f"battle_{battle_id}_trainers", {})
        controllers = trainers.get("teamA", []) if isinstance(trainers, Mapping) else []
        if isinstance(controllers, (str, bytes, Mapping)) or not isinstance(controllers, Iterable):
            continue
        controllers = list(controllers)
        if len(controllers) == 1 and _ids_match(controllers[0], _object_id(player)):
            candidates.append(battle_id)
    if len(candidates) != 1:
        return None

    from pokemon.battle.battleinstance import BattleSession
    from pokemon.battle.handler import battle_handler

    battle_id = candidates[0]
    battle = battle_handler.get(battle_id)
    if battle is not None:
        metadata = getattr(battle, "encounter_metadata", {}) or {}
        if (getattr(battle, "_ended", False)
                or not _ids_match(_object_id(getattr(battle, "room", None)), _object_id(room))
                or not _ids_match(_object_id(getattr(battle, "captainA", None)), _object_id(player))
                or not isinstance(metadata, Mapping)
                or metadata.get("source_type") != "adventure"
                or not _ids_match(metadata.get("adventure_session_id"), _session_id(session))):
            return None
    else:
        battle = BattleSession.restore(room, battle_id)
    if battle is not None:
        register = getattr(battle, "_register_trainer", None)
        if callable(register):
            register(player)
        player.ndb.battle_instance = battle
    return battle


def sync_player_to_active_session(player: Any) -> Any | None:
    """Return a valid current session for reconnect/reload recovery."""

    session = get_current_session_for_player(player)
    if session is None:
        return None
    if (session.metadata or {}).get("return_pending"):
        result = leave_session(player, session=session)
        if callable(getattr(player, "msg", None)):
            player.msg(result.message)
        return None if result.ok else session
    instance_room = getattr(session, "instance_room", None)
    if instance_room is not None:
        session_id = _session_id(session)
        room_session_id = _db_attr(instance_room, ADVENTURE_SESSION_ATTR)
        if not _ids_match(room_session_id, session_id):
            room_session = get_session_by_id(room_session_id)
            if _is_current_session(room_session, allow_completed=True):
                return None
            _set_db_attr(instance_room, ADVENTURE_SESSION_ATTR, session_id)

        if inspect_adventure_battle(player, session).blocked:
            restore_session_battle(player)
            return session
        move_to = getattr(player, "move_to", None)
        player_location = getattr(player, "location", None)
        if callable(move_to) and not _ids_match(_object_id(player_location), _object_id(instance_room)):
            move_to(instance_room, quiet=True)
    return session


def _normalize_direction(direction: str) -> str:
    value = (direction or "").strip().lower()
    aliases = {
        "n": "north",
        "s": "south",
        "e": "east",
        "w": "west",
    }
    return aliases.get(value, value)
