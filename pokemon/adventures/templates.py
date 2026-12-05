"""Code-defined Adventure templates for the MVP."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Mapping


@dataclass(frozen=True)
class AdventureObjective:
    """Template description for one objective."""

    key: str
    type: str
    description: str
    target_node: str = ""
    required: bool = True


@dataclass(frozen=True)
class AdventureChoice:
    """One authored route decision available at a virtual node."""

    key: str
    label: str
    description: str
    encounter_kind: str
    species: str
    level: int
    opponent_name: str = ""
    outcome_key: str = ""


@dataclass(frozen=True)
class AdventureNode:
    """A virtual location inside an Adventure."""

    key: str
    name: str
    description: str
    exits: Mapping[str, str] = field(default_factory=dict)
    search_text: str = ""
    search_objective: str = ""
    coordinates: tuple[int, int] | None = None
    choices: tuple[AdventureChoice, ...] = ()


@dataclass(frozen=True)
class AdventureTemplate:
    """Reusable Adventure definition."""

    key: str
    name: str
    description: str
    category: str
    region: str
    biome: str
    start_node: str
    nodes: Mapping[str, AdventureNode]
    objectives: tuple[AdventureObjective, ...]
    max_party_size: int = 1
    recommended_level: str = "Any"
    status: str = "active"
    first_clear_item: str = "Potion"
    first_clear_amount: int = 1
    version: int = 1


ALPHA_MEADOW_V1 = AdventureTemplate(
    key="alpha_meadow",
    name="Alpha Meadow Survey",
    description=(
        "A short authored survey with an optional route encounter, "
        "field objectives, and a clean return to Adventure Hall."
    ),
    category="hunt/tutorial",
    region="Alpha",
    biome="meadow",
    start_node="entrance",
    nodes={
        "entrance": AdventureNode(
            key="entrance",
            name="Meadow Entrance",
            description=(
                "A short grass trail opens into a quiet meadow. The Adventure "
                "Hall exit shimmers behind you."
            ),
            exits={"north": "tall_grass"},
            coordinates=(0, 0),
        ),
        "tall_grass": AdventureNode(
            key="tall_grass",
            name="Tall Grass Path",
            description=(
                "Tall grass bends in the breeze. Fresh tracks lead deeper into "
                "the meadow while a field surveyor waits nearby."
            ),
            exits={"south": "entrance", "east": "small_pond", "north": "old_tree"},
            coordinates=(0, 1),
            choices=(
                AdventureChoice(
                    key="wild",
                    label="Follow the fresh tracks",
                    description="Follow the tracks toward a catchable wild encounter.",
                    encounter_kind="wild",
                    species="Rattata",
                    level=5,
                    outcome_key="wild_route",
                ),
                AdventureChoice(
                    key="trainer",
                    label="Answer the surveyor's challenge",
                    description="Take a friendly battle against a field surveyor.",
                    encounter_kind="trainer",
                    species="Pidgey",
                    level=5,
                    opponent_name="Surveyor Mina",
                    outcome_key="trainer_route",
                ),
            ),
        ),
        "small_pond": AdventureNode(
            key="small_pond",
            name="Small Pond",
            description=(
                "Clear water gathers beside smooth stones. Ripple marks show "
                "where Pokemon gather at the meadow's edge."
            ),
            exits={"west": "tall_grass"},
            coordinates=(1, 1),
        ),
        "old_tree": AdventureNode(
            key="old_tree",
            name="Old Tree",
            description=(
                "An old tree leans over the meadow, its roots circling a patch "
                "of disturbed soil."
            ),
            exits={"south": "tall_grass"},
            search_text="You find fresh tracks and mark the Old Tree survey point.",
            search_objective="search_old_tree",
            coordinates=(0, 2),
        ),
    },
    objectives=(
        AdventureObjective(
            key="resolve_encounter",
            type="encounter",
            description="Choose a route and resolve its encounter (optional).",
            target_node="tall_grass",
            required=False,
        ),
        AdventureObjective(
            key="reach_old_tree",
            type="reach",
            description="Reach the Old Tree.",
            target_node="old_tree",
        ),
        AdventureObjective(
            key="search_old_tree",
            type="search",
            description="Search the Old Tree.",
            target_node="old_tree",
        ),
        AdventureObjective(
            key="return_entrance",
            type="return",
            description="Return to the Meadow Entrance.",
            target_node="entrance",
        ),
    ),
)


# Keep published revisions here for stored runs and unpaid rewards. Add a new
# revision instead of editing a published definition in place.
ALPHA_MEADOW = replace(
    ALPHA_MEADOW_V1,
    version=2,
    description=(
        "Last night's flood washed out the meadow trail. Surveyor Mina needs to know "
        "whether small Pokemon have found dry ground. Check the tracks at the Old Tree "
        "and bring your field notes back to the entrance."
    ),
    recommended_level="Any for the survey; level 5 or higher for the optional battles",
    nodes={
        "entrance": replace(ALPHA_MEADOW_V1.nodes["entrance"], description=(
            "A strip of red cloth on the gatepost marks last night's high water. "
            "Mina has left a dry field notebook here. Take the north path to the fork, "
            "then look for tracks beneath the Old Tree. Bring your notes back here."
        )),
        "tall_grass": replace(ALPHA_MEADOW_V1.nodes["tall_grass"], description=(
            "Mud cakes the grass to the east, where the pond spilled its banks. "
            "Small prints climb north toward the Old Tree. You can follow them north "
            "at once, choose wild to approach a Rattata, or choose trainer to practice "
            "with Mina and her Pidgey."
        )),
        "small_pond": replace(ALPHA_MEADOW_V1.nodes["small_pond"], description=(
            "Grass seeds cling to a willow above the pond's receding waterline. "
            "Search the bank for signs of where the Pokemon went."
        ), search_text=(
            "The burrow mouths are flooded, but tiny pawprints lead west to the fork "
            "and then uphill. The Old Tree stands on that rise."
        )),
        "old_tree": replace(ALPHA_MEADOW_V1.nodes["old_tree"], description=(
            "The Old Tree's exposed roots form a dry ledge above the silt. "
            "Something has carried grass seeds up here. Use +adventure/search to inspect the ledge."
        ), search_text=(
            "You find fresh tracks beside a cache of dry seeds. The Rattata reached high ground. "
            "You sketch the prints for Mina. Go south twice to file your notes at the entrance."
        )),
    },
)
_REVISIONS = {(mission.key, mission.version): mission for mission in (ALPHA_MEADOW_V1, ALPHA_MEADOW)}
_TEMPLATES = {ALPHA_MEADOW.key: ALPHA_MEADOW}


def list_templates() -> list[AdventureTemplate]:
    """Return all player-visible Adventure templates."""

    return sorted(_TEMPLATES.values(), key=lambda template: template.name)


def get_template(key_or_name: str) -> AdventureTemplate | None:
    """Resolve an Adventure template by key or case-insensitive name."""

    query = (key_or_name or "").strip().lower()
    if not query:
        return None
    if query in _TEMPLATES:
        return _TEMPLATES[query]
    for template in _TEMPLATES.values():
        if query == template.name.lower():
            return template
    return None


def get_template_revision(key: str, version: int) -> AdventureTemplate | None:
    """Resolve an exact published revision, including withdrawn missions."""

    return _REVISIONS.get((key, version))


def get_session_template(session) -> AdventureTemplate | None:
    """Resolve a run's original content, including runs predating version pins."""

    version = (getattr(session, "metadata", None) or {}).get("template_version", 1)
    if type(version) is int:
        return get_template_revision(getattr(session, "template_key", ""), version)
    return None


def validate_template(template: AdventureTemplate) -> list[str]:
    """Return validation errors for ``template``."""

    errors: list[str] = []
    if not template.key:
        errors.append("Template key is required.")
    if template.start_node not in template.nodes:
        errors.append(f"Start node '{template.start_node}' is missing.")
    else:
        reachable = set()
        frontier = [template.start_node]
        while frontier:
            key = frontier.pop()
            if key in reachable or key not in template.nodes:
                continue
            reachable.add(key)
            frontier.extend(template.nodes[key].exits.values())
        for key in sorted(template.nodes.keys() - reachable):
            errors.append(f"Node '{key}' is unreachable from the start.")
    objective_keys = {objective.key for objective in template.objectives}
    if len(objective_keys) != len(template.objectives):
        errors.append("Objective keys must be unique.")
    for key, node in template.nodes.items():
        if key != node.key:
            errors.append(f"Node '{key}' declares a different key '{node.key}'.")
        if node.search_objective and node.search_objective not in objective_keys:
            errors.append(f"Node '{key}' names an unknown search objective '{node.search_objective}'.")
        if not node.key:
            errors.append("Node key is required.")
        for direction, target in node.exits.items():
            if target not in template.nodes:
                errors.append(f"Node '{node.key}' exit '{direction}' points to missing node '{target}'.")
        seen_choices: set[str] = set()
        for choice in node.choices:
            if not choice.key:
                errors.append(f"Node '{node.key}' has a choice without a key.")
            elif choice.key in seen_choices:
                errors.append(f"Node '{node.key}' repeats choice '{choice.key}'.")
            seen_choices.add(choice.key)
            if choice.encounter_kind not in {"wild", "trainer"}:
                errors.append(
                    f"Choice '{choice.key}' has unsupported encounter kind "
                    f"'{choice.encounter_kind}'."
                )
            if not choice.species or choice.level < 1:
                errors.append(f"Choice '{choice.key}' needs a species and positive level.")
    for objective in template.objectives:
        if not objective.key:
            errors.append("Objective key is required.")
        if objective.target_node and objective.target_node not in template.nodes:
            errors.append(
                f"Objective '{objective.key}' target node '{objective.target_node}' is missing."
            )
        elif objective.type == "search":
            node = template.nodes.get(objective.target_node)
            if node is None or node.search_objective != objective.key:
                errors.append(f"Search objective '{objective.key}' has no matching search at its target.")
    return errors


def initial_objective_progress(template: AdventureTemplate) -> dict[str, int]:
    """Return the default progress map for a new session."""

    return {objective.key: 0 for objective in template.objectives}
