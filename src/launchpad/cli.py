import typer
from rich.console import Console

app = typer.Typer(name="launchpad", help="The Enterprise AI Capability SDK")
console = Console()


@app.command()
def version() -> None:
    """Print the installed launchpad-ai version."""
    from launchpad import __version__

    console.print(__version__)


if __name__ == "__main__":
    app()
