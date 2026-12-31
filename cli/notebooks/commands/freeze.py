from notebooks.commands.base import ChangeCommand


class FreezeCommand(ChangeCommand):
    name = "freeze"
    help = "set execute: freeze: auto"

    def collect(self, site, changes):
        config = site.config
        freeze = config.value("execute", "freeze")
        if freeze == "auto":
            return
        if freeze is not None:
            changes.note(f"replaces freeze: {str(freeze).lower()}")
        if config.has("execute"):
            config = config.put(("execute", "freeze"), "auto")
        elif config.has("website"):
            config = config.insert_before("website", "execute", {"freeze": "auto"})
        else:
            config = config.put(("execute",), {"freeze": "auto"})
        changes.write("_quarto.yml", config.text)
