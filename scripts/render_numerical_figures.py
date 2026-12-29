"""Genera las figuras originales de los capítulos numéricos de MGP.

Uso (requiere matplotlib y numpy):
    python scripts/render_numerical_figures.py                        todas las figuras
    python scripts/render_numerical_figures.py --proportionality-only solo las del capítulo 6
    python scripts/render_numerical_figures.py --previews CARPETA     añade copias PNG
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter

from project import ROOT

OUT = ROOT / "contenidos/libro/numeros/figuras"
BLUE, ORANGE, LIGHT, GUIDE = "#2563a6", "#c05621", "#e7edf3", "#667788"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "svg.fonttype": "none",
    "svg.hashsalt": "mgp-numeros",  # identificadores estables entre ejecuciones
})


def save(fig, name: str, previews: Path | None = None) -> None:
    """Guarda la figura en SVG y, si se pide, una vista previa en PNG."""
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", facecolor="white", metadata={"Date": None})
    if previews:
        previews.mkdir(parents=True, exist_ok=True)
        fig.savefig(previews / f"{name}.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# --- Capítulo 6: lectura de gráficos de proporcionalidad -------------------


@dataclass
class ProportionalityFigure:
    """Datos de un ejemplo en el que el lector debe encontrar c y d."""

    name: str
    title: str
    x: np.ndarray
    y: np.ndarray
    points: list[tuple[float, float]]
    point_labels: list[str]
    xticks: dict[float, str]
    yticks: dict[float, str]
    label_offset: tuple[int, int]
    label_align: str


def proportionality_figures() -> list[ProportionalityFigure]:
    x_direct = np.linspace(0, 10, 300)
    x_inverse = np.linspace(1.55, 10, 500)
    return [
        ProportionalityFigure(
            name="proporcionalidad-directa",
            title="Directa: y = (4/3)x",
            x=x_direct,
            y=4 * x_direct / 3,
            points=[(3, 4), (6, 8), (9, 12)],
            point_labels=["(3, 4)", "(c, 8)", "(9, d)"],
            xticks={0: "0", 3: "3", 6: "c", 9: "9"},
            yticks={0: "0", 4: "4", 8: "8", 12: "d"},
            label_offset=(-8, 12),
            label_align="right",
        ),
        ProportionalityFigure(
            name="proporcionalidad-inversa",
            title="Inversa: y = 24/x (x > 0)",
            x=x_inverse,
            y=24 / x_inverse,
            points=[(2, 12), (4, 6), (8, 3)],
            point_labels=["(2, 12)", "(c, 6)", "(8, d)"],
            xticks={0: "0", 2: "2", 4: "c", 8: "8"},
            yticks={0: "0", 3: "d", 6: "6", 12: "12"},
            label_offset=(8, 9),
            label_align="left",
        ),
    ]


def render_proportionality(previews: Path | None = None) -> None:
    for figure in proportionality_figures():
        fig, ax = plt.subplots(figsize=(6.5, 4.3), constrained_layout=True)
        ax.plot(figure.x, figure.y, color=BLUE, lw=2.5)
        for (px, py), label in zip(figure.points, figure.point_labels):
            ax.plot([px, px, 0], [0, py, py], color=GUIDE, ls="--", lw=1)
            ax.scatter([px], [py], color=ORANGE, zorder=3)
            ax.annotate(
                label, (px, py), xytext=figure.label_offset, ha=figure.label_align,
                textcoords="offset points", fontsize=11,
            )
        ax.set(xlim=(0, 10.5), ylim=(0, 16), xlabel="x", ylabel="y", title=figure.title)
        ax.set_xticks(list(figure.xticks), list(figure.xticks.values()))
        ax.set_yticks(list(figure.yticks), list(figure.yticks.values()))
        ax.spines[["top", "right"]].set_visible(False)
        save(fig, figure.name, previews)


# --- Resto de los capítulos numéricos --------------------------------------


def render_equivalent_fractions(previews: Path | None = None) -> None:
    """Capítulo 4: 3/4 y 6/8 cubren la misma parte de la unidad."""
    fig, ax = plt.subplots(figsize=(8, 2.6))
    for y, denominator, numerator in [(1.2, 4, 3), (0.2, 8, 6)]:
        width = 1 / denominator
        for i in range(denominator):
            ax.add_patch(Rectangle(
                (i / denominator, y), width, 0.55,
                facecolor=BLUE if i < numerator else LIGHT, edgecolor="white", linewidth=2,
            ))
        ax.text(-0.06, y + 0.27, f"{numerator}/{denominator}", ha="right", va="center", fontsize=13)
        ax.text(1.04, y + 0.27, "misma unidad", va="center")
    ax.set_xlim(-0.18, 1.45)
    ax.set_ylim(0, 2)
    ax.axis("off")
    ax.set_title("Una cantidad, dos particiones", loc="left", pad=12)
    save(fig, "fracciones-equivalentes", previews)


def render_proportionality_models(previews: Path | None = None) -> None:
    """Capítulo 6: compara los modelos directo, inverso y afín."""
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), constrained_layout=True)
    titles = ["Directa: y = 3x", "Inversa: y = 12/x", "Afín: y = 3x + 2"]
    for ax, title in zip(axes, titles):
        ax.set(xlim=(0, 5), ylim=(0, 18), xlabel="x", ylabel="y", title=title)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        ax.set_xticks(range(6))
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)

    direct, inverse, affine = axes
    x = np.linspace(0, 5, 200)
    x_inverse = np.linspace(0.7, 5, 200)  # evita la asíntota en x = 0
    direct.plot(x, 3 * x, color=BLUE, lw=2.5)
    inverse.plot(x_inverse, 12 / x_inverse, color=BLUE, lw=2.5)
    affine.plot(x, 3 * x + 2, color=ORANGE, lw=2.5)
    direct.scatter([1, 2, 4], [3, 6, 12], color=BLUE, zorder=3)
    inverse.scatter([1, 2, 4], [12, 6, 3], color=BLUE, zorder=3)
    affine.scatter([1, 2, 4], [5, 8, 14], color=ORANGE, zorder=3)
    save(fig, "modelos-proporcionalidad", previews)


def render_successive_percentages(previews: Path | None = None) -> None:
    """Capítulo 7: dos descuentos sucesivos, del 20 % y del 10 %."""
    fig, ax = plt.subplots(figsize=(8, 3.2))
    labels = ["Referencia inicial", "Después de −20 %", "Después de −10 %"]
    values = [100, 80, 72]
    rows = [2, 1, 0]  # de arriba hacia abajo
    for row, value in zip(rows, values):
        ax.barh(row, value, height=0.5, color=BLUE)
        ax.barh(row, 100 - value, left=value, height=0.5, color=LIGHT)
        ax.text(value + 1, row, f"{value} de 100", va="center", fontsize=11)
    ax.set_yticks(rows, labels)
    ax.set_xlim(0, 120)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("Cantidad, expresada respecto del valor inicial 100")
    ax.set_title("Cambios sucesivos: 100 · 0.8 · 0.9 = 72", loc="left", pad=14)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    save(fig, "porcentajes-sucesivos", previews)


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera las figuras de los capítulos numéricos.")
    parser.add_argument("--previews", type=Path, help="carpeta para copias PNG")
    parser.add_argument(
        "--proportionality-only", action="store_true",
        help="genera solo los ejemplos de lectura de gráficos del capítulo 6",
    )
    args = parser.parse_args()

    render_proportionality(args.previews)
    if not args.proportionality_only:
        render_equivalent_fractions(args.previews)
        render_proportionality_models(args.previews)
        render_successive_percentages(args.previews)


if __name__ == "__main__":
    main()
