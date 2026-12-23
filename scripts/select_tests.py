"""Select CI jobs from the files changed by a push or a PR merge."""

import os
import subprocess
from fnmatch import fnmatchcase

# Only inputs to the published site should trigger automatic deployment.
SITE = (
    ".github/workflows/pages.yml",
    "ratatui/src/*",
    "ratatui/Cargo.toml",
    "ratatui/code7.ttf",
    "web/site/*",
    "web/src/*",
    "web/Cargo.toml",
    "web/Cargo.lock",
    "web/package.json",
    "web/package-lock.json",
    "web/vite.config.js",
    "web/build.py",
    "web/scenes.py",
    "pyproject.toml",
    "uv.lock",
    "demo/gallery.py",
    "demo/grid.json",
    "font/OrnamentGrid-Regular.ttf",
    "font/OrnamentMono-Regular.ttf",
    "font/SimpleIconsCaps-Regular.ttf",
    "font/SimpleIconsGrid-Regular.ttf",
    "font/PromptSymbols-Regular.ttf",
    "font/StarfallMono-Regular.ttf",
    "Resources/SimpleIcons-Fit.otf",
    "LICENSE",
    "web/ttf-parser-LICENSE.txt",
    "font/OFL.txt",
    "Resources/SimpleIcons-LICENSE.md",
    "Resources/DISCLAIMER.md",
)


def select(files: list[str]) -> dict[str, bool]:
    def changed(*patterns: str) -> bool:
        return any(fnmatchcase(path, pattern) for path in files for pattern in patterns)

    all_tests = changed(".github/workflows/tests.yml", "scripts/select_tests.py")
    site = changed(*SITE)
    return {
        "query": all_tests
        or changed("demo/glyph_width.py", "demo/query.py", "Tests/test_glyph_width.py"),
        "kitty": all_tests
        or changed(
            "Makefile",
            "patches/terminal-font-aware-cell-widths.patch",
            "patches/04-glyph-width-query.patch",
            "demo/check.py",
            "demo/*.conf",
            "demo/gallery.py",
            "demo/grid.json",
            "font/*.ttf",
            "Resources/SimpleIcons-Fit.otf",
        ),
        "libvterm": all_tests
        or changed(
            "Makefile",
            "Sources/*",
            "Tests/main.m",
            "Vendor/libvterm/*",
            "Resources/Info.plist",
            "Resources/*.otf",
        ),
        "web": all_tests
        or site
        or changed("web/tests/*", "ratatui/*", "demo/ratatui.py"),
        "publish": site,
    }


def changed_files() -> list[str]:
    base = os.environ.get("BASE")
    if not base or base == "0" * 40:
        # Manual runs and the first push should exercise every suite.
        args = ["ls-files", "-z"]
    else:
        # Include the old path when a file moves out of a watched directory.
        args = ["diff", "--name-only", "--no-renames", "-z", base, "HEAD"]
    return os.fsdecode(subprocess.check_output(["git", *args])).split("\0")[:-1]


if __name__ == "__main__":
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        for name, enabled in select(changed_files()).items():
            print(f"{name}={str(enabled).lower()}", file=output)
