import argparse
import sys

from notebooks.commands.audit import AuditCommand
from notebooks.commands.compare import CompareCommand
from notebooks.commands.freeze import FreezeCommand
from notebooks.commands.history import HistoryCommand
from notebooks.commands.links import LinksCommand
from notebooks.commands.publish import PublishCommand, UntrackCommand
from notebooks.commands.theme import ThemeCommand
from notebooks.commands.update import UpdateCommand
from notebooks.errors import NotebooksError
from notebooks.registry import REGISTRY_PATH_DEFAULT, Registry

COMMANDS = (
    AuditCommand,
    ThemeCommand,
    CompareCommand,
    LinksCommand,
    FreezeCommand,
    PublishCommand,
    UntrackCommand,
    UpdateCommand,
    HistoryCommand,
)


def parser_create(commands):
    parser = argparse.ArgumentParser(prog="notebooks", description="Manage the Quarto notebook sites.")
    parser.add_argument("--registry", default=REGISTRY_PATH_DEFAULT, help=f"default: {REGISTRY_PATH_DEFAULT}")
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    subparsers.add_parser("list", help="list the sites in the registry")
    for command in commands:
        subparser = subparsers.add_parser(command.name, help=command.help, description=command.help)
        subparser.add_argument("sites", nargs="+", metavar="SITE", help="a site name, or all")
        command.configure(subparser)
    return parser


def sites_list(registry):
    for site in registry.sites.values():
        print(f"{site.name:<14}{site.path}")


def command_run(command, registry, options):
    """Run a command on each selected site. A failure in one does not stop the others."""
    succeeded = True
    for site in registry.select([] if options.sites == ["all"] else options.sites):
        print(f"== {site.name}")
        try:
            site.require_exists()
            succeeded = command.run(site, options) and succeeded
        except NotebooksError as error:
            print(f"error: {error}", file=sys.stderr)
            succeeded = False
    return succeeded


def main(arguments=None):
    commands = {command.name: command for command in (create() for create in COMMANDS)}
    options = parser_create(commands.values()).parse_args(arguments)
    try:
        registry = Registry.load(options.registry)
        if options.command == "list":
            sites_list(registry)
            return 0
        return 0 if command_run(commands[options.command], registry, options) else 1
    except NotebooksError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
