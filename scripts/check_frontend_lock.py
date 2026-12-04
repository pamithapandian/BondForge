"""Check that exact frontend dependency pins agree with package-lock.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
package = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
lock = json.loads((ROOT / "frontend" / "package-lock.json").read_text(encoding="utf-8"))
root_lock = lock.get("packages", {}).get("")
if not isinstance(root_lock, dict):
    raise SystemExit("package-lock.json has no root package entry")
checked = 0
for group in ("dependencies", "devDependencies"):
    declared = package.get(group, {})
    locked_root = root_lock.get(group, {})
    if declared != locked_root:
        raise SystemExit(f"package-lock.json root {group} do not match package.json")
    for name, version in declared.items():
        if version.startswith(("^", "~", ">", "<")):
            raise SystemExit(f"Frontend dependency is not exactly pinned: {name} {version}")
        entry = lock.get("packages", {}).get(f"node_modules/{name}")
        if not entry or entry.get("version") != version:
            raise SystemExit(f"package-lock.json does not lock {name} at declared version {version}")
        checked += 1
print(f"Frontend lockfile verified: {checked} exact direct dependency pins")
