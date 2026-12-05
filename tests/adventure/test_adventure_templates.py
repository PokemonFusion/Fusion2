from dataclasses import replace

from pokemon.adventures.templates import ALPHA_MEADOW, get_template, list_templates, validate_template


def test_alpha_meadow_template_validates():
    assert validate_template(ALPHA_MEADOW) == []
    assert get_template("alpha_meadow") is ALPHA_MEADOW
    assert get_template("Alpha Meadow Survey") is ALPHA_MEADOW
    assert ALPHA_MEADOW.start_node == "entrance"
    assert "old_tree" in ALPHA_MEADOW.nodes


def test_list_templates_includes_alpha_meadow():
    templates = list_templates()
    assert ALPHA_MEADOW in templates


def test_unreachable_nodes_and_unknown_search_references_fail_validation():
    """Reject an isolated survey site and a search with no matching objective."""
    nodes = dict(ALPHA_MEADOW.nodes)
    nodes["tall_grass"] = replace(nodes["tall_grass"], exits={"south": "entrance", "east": "small_pond"})
    nodes["old_tree"] = replace(nodes["old_tree"], search_objective="missing")
    errors = validate_template(replace(ALPHA_MEADOW, nodes=nodes))
    assert "Node 'old_tree' is unreachable from the start." in errors
    assert "Node 'old_tree' names an unknown search objective 'missing'." in errors
    assert "Search objective 'search_old_tree' has no matching search at its target." in errors
