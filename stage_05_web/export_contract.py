"""Export or verify the shared OpenAPI contract for web and mobile clients."""

import argparse
import json
from pathlib import Path

from stage_05_web.backend.app.main import app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the export is stale")
    args = parser.parse_args()
    destination = Path(__file__).parent / "contracts" / "openapi.json"
    content = json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        if not destination.exists() or destination.read_text(encoding="utf-8") != content:
            raise SystemExit("OpenAPI export is stale. Review the API changes before regenerating.")
        print("OpenAPI export matches the API.")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        print(f"Wrote {destination}")


if __name__ == "__main__":
    main()
