"""Text renderers for Adventure sessions."""

from __future__ import annotations

from textwrap import fill
from typing import Any

from pokemon.ui.compact_battle import screen_reader

from .constants import DEFAULT_SESSION_MINUTES, STATE_COMPLETED
from .templates import AdventureTemplate, get_session_template


def render_for_room(room: Any, looker: Any) -> str | None:
    """Return Adventure room text for ``looker`` or ``None`` for normal room look."""

    from .privacy import PRIVATE_MESSAGE, AdventurePrivacy

    if not AdventurePrivacy.room_access(room, looker):
        return PRIVATE_MESSAGE
    try:
        from .sessions import get_active_session_for_room

        session = get_active_session_for_room(room, looker)
    except Exception:
        return None
    if session is None:
        return None
    return render_session(session, looker)


def _format_lines(lines: list[str], viewer: Any) -> str:
    """Wrap authored prose without splitting commands or changing map spacing."""
    from pokemon.battle.interface import get_battle_ui_width

    width = get_battle_ui_width(viewer)
    return "\n".join(
        fill(line, width, break_long_words=False, break_on_hyphens=False)
        if len(line) > width else line
        for block in lines for line in block.split("\n")
    )


def render_session(session: Any, viewer: Any = None) -> str:
    """Render the current virtual Adventure location."""

    template = get_session_template(session)
    if template is None:
        return "Adventure data is missing."
    node = template.nodes.get(getattr(session, "current_node", ""))
    if node is None:
        return "Adventure location data is missing."

    linear = screen_reader(viewer)
    lines = [template.name]
    if not linear:
        lines.append("-" * min(72, max(24, len(template.name))))
    lines.extend([node.name, "", node.description, ""])
    map_text = "" if linear else render_map(template, session)
    if map_text:
        lines.extend(["Map:", map_text, ""])
    exits = ", ".join(sorted(node.exits)) or "none"
    actions = _actions_for_node(node, session)
    lines.append(f"Exits: {exits}")
    lines.extend(["Actions:", *actions])
    lines.extend(["", "Objectives:", render_objectives(session, viewer)])
    if (getattr(session, "metadata", None) or {}).get("return_pending"):
        lines.append("Your return is pending. Use +adventure/leave to finish returning.")
    if getattr(session, "state", None) == STATE_COMPLETED:
        lines.extend(["", "Adventure complete. Use +adventure/leave to return."])
        reward_message = dict(getattr(session, "metadata", None) or {}).get("reward_message")
        if reward_message:
            lines.append(str(reward_message))
    return _format_lines(lines, viewer)


def render_objectives(session: Any, viewer: Any = None) -> str:
    """Render objective progress for an Adventure session."""

    template = get_session_template(session)
    if template is None:
        return "  Adventure data is missing."
    progress = dict(getattr(session, "objective_progress", None) or {})
    lines = []
    linear = screen_reader(viewer)
    for objective in template.objectives:
        done = int(progress.get(objective.key, 0) or 0) >= 1
        if linear:
            label = "Done" if done else "Not done"
            lines.append(f"{label}: {objective.description}")
        else:
            mark = "x" if done else " "
            lines.append(f"  [{mark}] {objective.description}")
    return _format_lines(lines, viewer)


def render_template_info(template: AdventureTemplate, viewer: Any = None) -> str:
    """Render player-facing summary text for a template."""

    lines = [template.name]
    if not screen_reader(viewer):
        lines.append("-" * min(72, max(24, len(template.name))))
    lines.extend([
        template.description,
        "",
        f"Category: {template.category}",
        f"Region: {template.region}",
        f"Biome: {template.biome}",
        f"Recommended level: {template.recommended_level}",
        f"Party size: solo, max {template.max_party_size}",
        "",
        "Objectives:",
    ])
    lines.extend(f"  - {objective.description}" for objective in template.objectives)
    lines.extend((
        "",
        f"First clear: {template.first_clear_item} x{template.first_clear_amount} per character.",
        "Replay: no entry fee, cooldown or repeat clear reward. Explore, roleplay, or catch a wild Pokemon.",
        "Encounters are optional. Bring a usable Pokemon to battle.",
        "Win, loss, flee and capture all resolve the route. Encounters grant no EXP, EVs, Trainer XP, money or prize items.",
        f"Leaving early or reaching the {DEFAULT_SESSION_MINUTES}-minute expiry ends the run without a clear reward.",
        "Use +adventure/retry for a pending encounter result and +adventure/claim for an unpaid clear.",
    ))
    return _format_lines(lines, viewer)


def render_map(template: AdventureTemplate, session: Any) -> str:
    """Render a compact ASCII node map."""

    coords = {
        key: node.coordinates
        for key, node in template.nodes.items()
        if node.coordinates is not None
    }
    if not coords:
        return ""
    xs = [coord[0] for coord in coords.values() if coord is not None]
    ys = [coord[1] for coord in coords.values() if coord is not None]
    if not xs or not ys:
        return ""
    current = getattr(session, "current_node", "")
    visited = set(getattr(session, "visited_nodes", None) or [])
    rows = []
    for y in range(max(ys), min(ys) - 1, -1):
        cells = []
        for x in range(min(xs), max(xs) + 1):
            key = next((node_key for node_key, coord in coords.items() if coord == (x, y)), None)
            if key is None:
                cells.append(" ")
            elif key == current:
                cells.append("@")
            elif key == template.start_node:
                cells.append("E")
            elif key in visited:
                cells.append(".")
            else:
                cells.append("?")
        rows.append("  " + " ".join(cells).rstrip())
    return "\n".join(rows)


def _actions_for_node(node: Any, session: Any) -> list[str]:
    """Offer commands players can type verbatim, including both optional routes."""
    metadata = getattr(session, "metadata", None) or {}
    if metadata.get("return_pending") or getattr(session, "state", None) == STATE_COMPLETED:
        return ["+adventure/leave"]
    actions = []
    if getattr(node, "choices", ()) and not metadata.get("route_key"):
        actions.extend(f"+adventure/choose {choice.key}" for choice in node.choices)
    if getattr(node, "search_text", "") or getattr(node, "search_objective", ""):
        actions.append("+adventure/search")
    return [*actions, "+adventure/objectives", "+adventure/leave"]
