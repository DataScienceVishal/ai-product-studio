"""ASGI app for the e2e only: the normal app with ScriptedFakeAI injected as the AI provider (no model calls).
Lives under tests/, not app/, so nothing in the deployed image can load it. scripts/e2e.sh runs it with
`uvicorn e2e_app:app --app-dir tests/e2e` from backend/.

Test hook (T-398c, F1): while the file named by E2E_AI_FAIL_FLAG exists (scripts/e2e.sh points it into its private log dir; unset means the hook is off), every AI call raises
a plain TimeoutError, as a model call that never answered would. The e2e scenario creates and removes the file.

Test hook (T-398d, F3): while the file named by E2E_AI_HOLD_FLAG exists, every AI call waits (polling, at most 120 s) before it answers,
so a scenario can hold a draft task in "running" while it takes the database away. Unset means the hook is off."""
import os
import time
from pathlib import Path

from app.main import create_app
from app.tender.scripted_ai import ScriptedFakeAI

_flag = os.environ.get("E2E_AI_FAIL_FLAG")
FLAG = Path(_flag) if _flag else None  # no shared default path: nothing outside this run can arm it

_hold = os.environ.get("E2E_AI_HOLD_FLAG")
HOLD = Path(_hold) if _hold else None


class FlakyScriptedAI(ScriptedFakeAI):
    def complete(self, *args, **kwargs):
        if FLAG is not None and FLAG.exists():
            raise TimeoutError("e2e: the model did not answer in time")
        if HOLD is not None:
            deadline = time.monotonic() + 120
            while HOLD.exists() and time.monotonic() < deadline:
                time.sleep(0.1)
        return super().complete(*args, **kwargs)


app = create_app(ai=FlakyScriptedAI())
