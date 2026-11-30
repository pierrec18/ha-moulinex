"""Build the manual-install bundle from an explicit list of public files."""

import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads(
        (ROOT / "custom_components/moulinex/manifest.json").read_text()
    )
    public = [
        ROOT / name
        for name in ("README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md")
    ]
    for folder, extensions in {
        "custom_components/moulinex": {".py", ".json", ".png"},
        "www": {".js"},
        "blueprints": {".yaml"},
        "examples": {".yaml", ".html"},
        "docs": {".md"},
    }.items():
        public.extend(
            path
            for path in (ROOT / folder).rglob("*")
            if path.is_file() and path.suffix in extensions
        )
    output = ROOT / "dist" / f"moulinex-{manifest['version']}.zip"
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(public):
            archive.write(path, path.relative_to(ROOT))
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert not any(".env" in name for name in archive.namelist())
    assets = [output]
    for source in (
        ROOT / "www/moulinex-companion-card.js",
        ROOT / "blueprints/automation/moulinex/phase_finished.yaml",
    ):
        destination = output.parent / source.name
        shutil.copyfile(source, destination)
        assets.append(destination)
    (output.parent / "SHA256SUMS").write_text(
        "".join(
            f"{hashlib.sha256(asset.read_bytes()).hexdigest()}  {asset.name}\n"
            for asset in assets
        )
    )
    print(f"Archive validée : {output.name} ({len(public)} fichiers)")


if __name__ == "__main__":
    main()
