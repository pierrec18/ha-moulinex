"""Render bundled SVG brand artwork as HA PNG assets (requires rsvg-convert)."""

import copy
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def main():
    source = ET.parse(ROOT / "assets/branding/moulinex-wordmark.svg").getroot()
    source.set("viewBox", "0 0 400 69")
    destination = ROOT / "custom_components/moulinex/brand"
    destination.mkdir(exist_ok=True)
    for scale, suffix in ((1, ""), (2, "@2x")):
        for dark in (False, True):
            logo = copy.deepcopy(source)
            logo.set("fill", "#ffffff" if dark else "#e30613")
            name = f"{'dark_' if dark else ''}logo{suffix}.png"
            render(logo, destination / name, height=128 * scale)

        icon = ET.Element(
            f"{{{SVG_NS}}}svg",
            {"viewBox": "0 0 256 256", "width": "256", "height": "256"},
        )
        ET.SubElement(
            icon,
            f"{{{SVG_NS}}}rect",
            {"width": "256", "height": "256", "rx": "48", "fill": "#e30613"},
        )
        wordmark = copy.deepcopy(source)
        wordmark.attrib.update(
            {
                "x": "14",
                "y": "108.335",
                "width": "228",
                "height": "39.33",
                "fill": "#ffffff",
            }
        )
        icon.append(wordmark)
        render(icon, destination / f"icon{suffix}.png", height=256 * scale)


def render(svg, output, *, height):
    subprocess.run(
        ["rsvg-convert", "--height", str(height), "--output", str(output)],
        input=ET.tostring(svg),
        check=True,
    )


if __name__ == "__main__":
    main()
