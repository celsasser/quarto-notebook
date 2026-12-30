from notebooks.commands.base import ChangeCommand


class FreezeCommand(ChangeCommand):
    name = "freeze"
    help = "set execute: freeze: auto"

    def collect(self, site, changes):
        config = site.config
        execute = config.data().get("execute")
        if execute is None:
            config = config.block_insert_before("website", "execute", {"freeze": "auto"})
        elif execute.get("freeze") != "auto":
            if "freeze" in execute:
                changes.note(f"replaces freeze: {str(execute['freeze']).lower()}")
                del execute["freeze"]
            config = config.block_replace("execute", {"freeze": "auto", **execute})
        changes.write("_quarto.yml", config.text)
