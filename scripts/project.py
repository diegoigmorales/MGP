"""Rutas y utilidades compartidas por los scripts de MGP."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Carpetas que producen Quarto, Git o los propios scripts, y material archivado:
# nunca son fuentes.
DERIVED_DIRS = {".git", ".quarto", "_book", "_freeze", "_generated", "_site", "_nuevo", "archive"}


def source_files(suffix: str) -> list[Path]:
    """Devuelve, en orden estable, las fuentes del proyecto con esa extensión."""
    return sorted(
        path
        for path in ROOT.rglob(f"*{suffix}")
        if DERIVED_DIRS.isdisjoint(path.relative_to(ROOT).parts)
    )


def line_number(text: str, position: int) -> int:
    """Convierte una posición del texto en un número de línea, desde 1."""
    return text.count("\n", 0, position) + 1
