"""Embed the license in each original font, including standalone downloads."""

from pathlib import Path

_copyright, _license = Path(__file__).with_name("OFL.txt").read_text().split("\n", 1)
OFL_NAMES = {
    "copyright": _copyright,
    "licenseDescription": _license.strip(),
    "licenseInfoURL": "https://openfontlicense.org",
}
