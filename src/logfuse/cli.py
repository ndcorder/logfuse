from __future__ import annotations

import glob as globlib
from pathlib import Path

import click

from .app import LogFuseApp


@click.group()
def main() -> None:
    """logfuse - DataDog-like structured log explorer for your terminal."""
    pass


@main.command()
@click.argument("files", nargs=-1, required=True)
@click.option("--filter", "filter_expr", default=None, help="Initial filter expression (e.g. level=ERROR)")
@click.option("--format", "fmt", type=click.Choice(["json", "logfmt", "clf", "auto"]), default="auto", help="Log format")
@click.option("--no-follow", is_flag=True, default=False, help="Don't tail, just display existing content")
@click.option("--lines", default=1000, help="Initial lines to load per file")
def tail(files: tuple[str, ...], filter_expr: str | None, fmt: str, no_follow: bool, lines: int) -> None:
    """Tail and explore log files interactively."""
    resolved: list[Path] = []
    for pattern in files:
        matches = globlib.glob(pattern, recursive=True)
        if matches:
            resolved.extend(Path(m) for m in matches)
        else:
            resolved.append(Path(pattern))

    app = LogFuseApp(
        files=resolved,
        initial_filter=filter_expr,
        follow=not no_follow,
        initial_lines=lines,
    )
    app.run()
