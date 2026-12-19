"""Refresh both panels from a single GitHub contribution calendar."""
import os
from pathlib import Path
from xml.etree import ElementTree
import city
import fish

def update(data):
    city.ACCENT = fish.ACCENT = "#55f4cf"
    fish.CELLS[:] = fish.palette(fish.ACCENT)
    panels = {
        "city-3d": (city.render(data), "My past year on GitHub. Each building represents a day and its height shows contributions."),
        "fish": (fish.render(data["weeks"], data["total"]), "A fish picks up food on days without contributions.")
    }
    lines = []
    Path("profile").mkdir(exist_ok=True)
    for key, (svg, label) in panels.items():
        ElementTree.fromstring(svg)
        path = Path("profile", key + ".svg")
        path.write_text(svg, encoding="utf-8")
        lines.append(f'<p align="center"><img width="100%" src="{path}" alt="{label}"></p>')
    readme = Path("README.md")
    start, end = "<!-- activity -->", "<!-- /activity -->"
    before, rest = readme.read_text().split(start)
    _, after = rest.split(end)
    readme.write_text(before + start + "\n" + "\n\n".join(lines) + "\n" + end + after)

if __name__ == "__main__":
    update(city.fetch("sairajnaikwade", os.environ["GITHUB_TOKEN"]))
