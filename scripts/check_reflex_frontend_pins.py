"""Verify reflex.lock/package.json matches the installed Reflex frontend pins."""

import json
import sys
from pathlib import Path

from reflex.constants import PackageJson

PACKAGE_JSON = Path("reflex.lock/package.json")

SECTIONS = {
    "dependencies": PackageJson.DEPENDENCIES,
    "devDependencies": PackageJson.DEV_DEPENDENCIES,
    "overrides": PackageJson.OVERRIDES,
}


def main() -> int:
    """Check that Reflex frontend pins match the persisted package.json."""
    try:
        package = json.loads(PACKAGE_JSON.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: Cannot read {PACKAGE_JSON}: {exc}")
        return 1

    mismatches = [
        f"{section}.{name}: expected {version}, found {actual or 'MISSING'}"
        for section, expected in SECTIONS.items()
        for name, version in expected.items()
        if (actual := (package.get(section) or {}).get(name)) != version
    ]
    if not mismatches:
        return 0

    print("Reflex frontend dependencies are out of sync:\n")
    print("\n".join(f"  - {mismatch}" for mismatch in mismatches))
    print("\nRegenerate reflex.lock/package.json using the current Reflex installation.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
