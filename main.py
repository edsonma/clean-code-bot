"""Entry point for the Clean Code Bot CLI.

Run with::

    python main.py optimize <file>
    python main.py --help
"""

from app.cli import cli

if __name__ == "__main__":
    cli()
