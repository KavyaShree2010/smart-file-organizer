"""Loading and validating the sorting rules.

Rules live in a JSON file so users can change categories without touching code.
Each category maps to a list of file extensions, for example:

    "categories": {
        "Images": [".jpg", ".png"],
        "Documents": [".pdf", ".docx"]
    }
"""

import json
from pathlib import Path

DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "rules.json"


class ConfigError(Exception):
    """Raised when the rules file is missing or not valid."""


def load_rules(path=None):
    """Read the rules file and return a dict with clean, lower-case extensions."""
    path = Path(path) if path else DEFAULT_CONFIG_PATH

    if not path.exists():
        raise ConfigError(f"Rules file not found: {path}")

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ConfigError(f"Rules file is not valid JSON ({path}): {e}") from e

    categories = data.get("categories")
    if not isinstance(categories, dict) or not categories:
        raise ConfigError("Rules file needs a non-empty 'categories' section.")

    # Build a lookup table: ".jpg" -> "Images"
    extension_map = {}
    for category, extensions in categories.items():
        if not isinstance(extensions, list):
            raise ConfigError(f"Category '{category}' must be a list of extensions.")
        for ext in extensions:
            ext = ext.lower().strip()
            if not ext.startswith("."):
                ext = "." + ext
            if ext in extension_map:
                raise ConfigError(
                    f"Extension '{ext}' is listed under both "
                    f"'{extension_map[ext]}' and '{category}'."
                )
            extension_map[ext] = category

    return {
        "extension_map": extension_map,
        "categories": list(categories.keys()),
        "other_folder": data.get("other_folder", "Others"),
        "duplicates_folder": data.get("duplicates_folder", "Duplicates"),
        "ignore": [name.lower() for name in data.get("ignore", [])],
    }
