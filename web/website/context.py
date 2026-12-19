"""Build website navigation from saved ownership without triggering roster cleanup."""

from types import SimpleNamespace

from evennia.web.utils.general_context import general_context

from utils.character_reads import owned_characters


def navigation_context(request):
    """Keep Evennia's shared settings and resolve menu and puppet from one read."""
    # Evennia's default puppet lookup iterates account.characters, which saves
    # _playable_characters during a GET. Keep the real session intact and resolve
    # this one field ourselves, using the same authority as the Player Hub.
    context = general_context(SimpleNamespace(user=request.user, session={}))
    account = context["account"]
    roster = owned_characters(account) if account is not None else []
    selected = str(request.session.get("puppet", ""))
    context["menu_characters"] = roster
    context["puppet"] = next((char for char in roster if str(char.pk) == selected), None)
    return context
