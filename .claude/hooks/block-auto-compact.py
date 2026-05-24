#!/usr/bin/env python3

import json


def main() -> int:
    print(json.dumps({
        "decision": "block",
        "reason": (
            "Auto-compact is disabled by project policy. "
            "Ask the user whether to run /dev-checkpoint or manual /compact instead."
        )
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
