import subprocess

from notebooks.errors import NotebooksError


def run(arguments, directory=None):
    """Run a program and return its output, raising NotebooksError when it fails."""
    try:
        completed = subprocess.run(arguments, cwd=directory, capture_output=True, text=True)
    except FileNotFoundError as error:
        raise NotebooksError(f"program not found: {arguments[0]}") from error
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise NotebooksError(f"{' '.join(map(str, arguments))} failed:\n{detail}")
    return completed.stdout
