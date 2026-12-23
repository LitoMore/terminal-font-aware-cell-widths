"""Package local review artifacts without accessing GitHub."""

import shutil
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
NAME = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["name"]


def source_files():
    # Include only project sources and review assets, even before the first commit.
    for name in (
        ".gitignore",
        "LICENSE",
        "README.md",
        "CONTRIBUTING.md",
        "Makefile",
        "demo.command",
        "pyproject.toml",
        "uv.lock",
    ):
        yield ROOT / name
    for folder in (
        ".github/workflows",
        "Resources",
        "Sources",
        "Tests",
        "Vendor/libvterm",
        "demo",
        "docs",
        "font",
        "patches",
        "scripts",
        "ratatui",
        "ratatui/src",
        "ratatui/examples",
        "web",
        "web/site",
        "web/site/music",
        "web/site/public",
        "web/src",
        "web/tests",
    ):
        base = ROOT / folder
        files = base.rglob("*") if folder == "Vendor/libvterm" else base.iterdir()
        for path in files:
            if (
                path.is_file()
                and not path.is_symlink()
                and not path.name.startswith(".")
            ):
                yield path


def package():
    shutil.copyfile(BUILD / "offline/index.html", BUILD / f"{NAME}.html")
    site = BUILD / "pages"
    with ZipFile(BUILD / f"{NAME}-pages.zip", "w", ZIP_DEFLATED) as archive:
        for path in sorted(site.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(site))
    with ZipFile(BUILD / f"{NAME}.zip", "w", ZIP_DEFLATED) as archive:
        for path in sorted(source_files()):
            archive.write(path, Path(NAME) / path.relative_to(ROOT))


if __name__ == "__main__":
    package()
