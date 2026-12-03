"""Demo seed (idempotent, guarded)."""

import os
import sys

if os.getenv("PATCHPILOT_DEMO") != "1" and "--force-dev-only" not in sys.argv:
    print("refusing: set PATCHPILOT_DEMO=1")
    sys.exit(1)

print("seed: would sign up demo@patchpilot.local and insert tenant/runs (stub)")
print("done")