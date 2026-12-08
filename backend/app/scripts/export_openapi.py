"""Write the authoritative OpenAPI contract: python -m app.scripts.export_openapi [--check]"""

import json
import sys
from pathlib import Path

from app.main import app

TARGET = Path(__file__).resolve().parents[3] / "contracts" / "openapi" / "openapi.json"


def main() -> int:
    text = json.dumps(app.openapi(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != text:
            print(f"{TARGET} is out of date; run python -m app.scripts.export_openapi", file=sys.stderr)
            return 1
        print("OpenAPI contract is up to date")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
