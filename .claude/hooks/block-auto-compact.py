#!/usr/bin/env python3

import json

print(json.dumps({
    "decision": "block",
    "reason": (
        "Auto-compact is disabled by project policy. "
        "Ask the user whether to run /checkpoint or manual /compact instead."
    )
}))
