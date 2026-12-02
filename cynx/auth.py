"""Permission checks for controller commands."""

from discord import app_commands


def nxbt_permission():
    """Require the controller permission."""

    async def predicate(interaction):
        if not interaction.client.perms_check(interaction, perm="nxbt"):
            raise app_commands.CheckFailure(
                "You need the `nxbt` permission to use this command."
            )
        return True

    return app_commands.check(predicate)
