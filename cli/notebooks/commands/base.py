from notebooks.change_set import ChangeSet


class Command:
    """A subcommand that runs against one site at a time."""

    name = ""
    help = ""

    def configure(self, parser):
        """Add arguments of its own."""

    def run(self, site, options):
        """Print a report for the site and return False if it found a problem."""
        raise NotImplementedError


class ChangeCommand(Command):
    """A subcommand that edits a site: it prints a diff, and writes only with --apply."""

    def configure(self, parser):
        parser.add_argument("--apply", action="store_true", help="make the changes instead of only showing them")

    def collect(self, site, changes):
        """Add this command's edits for the site to the change set."""
        raise NotImplementedError

    def run(self, site, options):
        changes = ChangeSet(site)
        self.collect(site, changes)
        description = changes.describe()
        print(description or "nothing to change\n", end="")
        if options.apply and not changes.is_empty:
            changes.apply()
            print("applied")
        return True
