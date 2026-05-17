#!/usr/bin/env python3
"""
Generate raw training data stubs.
System messages are pre-filled from the actual population prompts.
Fill in the 'user' field for each record, then run draft_responses.py to complete.

Run from uesa/:
    python data/training/raw/make_stubs.py
"""
import json
import sys
from pathlib import Path

# Resolve paths relative to uesa/ regardless of CWD
UESA_DIR = Path(__file__).resolve().parents[3]  # raw/ → training/ → data/ → uesa/
sys.path.insert(0, str(UESA_DIR.parent))  # adds gemma4good/ so 'uesa.src' is reachable
sys.path.insert(0, str(UESA_DIR))         # adds uesa/ so plain 'src' is reachable

from src.agent.system_prompts.israel import ISRAEL_SYSTEM_PROMPT
from src.agent.system_prompts.iran import IRAN_SYSTEM_PROMPT
from src.agent.system_prompts.universal import UNIVERSAL_SYSTEM_PROMPT_EN

# fmt: off
STUBS = [
    # ── Israel / Hebrew ────────────────────────────────────────────────────────
    {"id":"uesa-001-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",    "domain":"shelter",     "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-002-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",    "domain":"situational", "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-003-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",    "domain":"medical",     "source":"red_cross_first_aid","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-004-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",    "domain":"counselling", "source":"who_pfa","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-005-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",    "domain":"comms",       "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-006-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"extended_shelter","domain":"logistics","source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-007-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"extended_shelter","domain":"counselling","source":"who_pfa","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-008-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"after",     "domain":"situational", "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-009-il-he","population":"israel","language":"he","threat_type":"missiles","scenario_phase":"before",  "domain":"shelter",     "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-010-il-he","population":"israel","language":"he","threat_type":"rockets","scenario_phase":"during",   "domain":"escalation",  "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},

    # ── Israel / English (English-speaking residents, same location-specific info) ──
    {"id":"uesa-011-il-en","population":"israel","language":"en","threat_type":"rockets","scenario_phase":"during",   "domain":"shelter",     "source":"TODO","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-012-il-en","population":"israel","language":"en","threat_type":"rockets","scenario_phase":"during",   "domain":"medical",     "source":"red_cross_first_aid","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-013-il-en","population":"israel","language":"en","threat_type":"rockets","scenario_phase":"during",   "domain":"counselling", "source":"who_pfa","system":ISRAEL_SYSTEM_PROMPT},
    {"id":"uesa-014-il-en","population":"israel","language":"en","threat_type":"rockets","scenario_phase":"extended_shelter","domain":"logistics","source":"TODO","system":ISRAEL_SYSTEM_PROMPT},

    # ── Iran / Farsi ────────────────────────────────────────────────────────────
    {"id":"uesa-015-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",    "domain":"shelter",     "source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-016-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",    "domain":"situational", "source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-017-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",    "domain":"medical",     "source":"red_cross_first_aid","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-018-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",    "domain":"counselling", "source":"who_pfa_farsi","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-019-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",    "domain":"comms",       "source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-020-ir-fa","population":"iran","language":"fa","threat_type":"earthquake","scenario_phase":"during",  "domain":"shelter",     "source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-021-ir-fa","population":"iran","language":"fa","threat_type":"earthquake","scenario_phase":"after",   "domain":"medical",     "source":"red_cross_first_aid","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-022-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"extended_shelter","domain":"logistics","source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-023-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"extended_shelter","domain":"counselling","source":"who_pfa_farsi","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-024-ir-fa","population":"iran","language":"fa","threat_type":"missiles","scenario_phase":"during",   "domain":"escalation",  "source":"TODO","system":IRAN_SYSTEM_PROMPT},

    # ── Iran / English ──────────────────────────────────────────────────────────
    {"id":"uesa-025-ir-en","population":"iran","language":"en","threat_type":"earthquake","scenario_phase":"during",  "domain":"shelter",     "source":"TODO","system":IRAN_SYSTEM_PROMPT},
    {"id":"uesa-026-ir-en","population":"iran","language":"en","threat_type":"earthquake","scenario_phase":"during",  "domain":"medical",     "source":"red_cross_first_aid","system":IRAN_SYSTEM_PROMPT},

    # ── Universal / English ─────────────────────────────────────────────────────
    {"id":"uesa-027-un-en","population":"universal","language":"en","threat_type":"generic_conflict","scenario_phase":"during",       "domain":"shelter",     "source":"TODO","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-028-un-en","population":"universal","language":"en","threat_type":"generic_conflict","scenario_phase":"during",       "domain":"medical",     "source":"red_cross_first_aid","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-029-un-en","population":"universal","language":"en","threat_type":"generic_conflict","scenario_phase":"extended_shelter","domain":"counselling","source":"who_pfa","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-030-un-en","population":"universal","language":"en","threat_type":"generic_conflict","scenario_phase":"extended_shelter","domain":"logistics",  "source":"TODO","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-031-un-en","population":"universal","language":"en","threat_type":"earthquake",       "scenario_phase":"during",       "domain":"shelter",     "source":"TODO","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-032-un-en","population":"universal","language":"en","threat_type":"flood",            "scenario_phase":"during",       "domain":"situational", "source":"TODO","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-033-un-en","population":"universal","language":"en","threat_type":"generic_conflict","scenario_phase":"during",       "domain":"escalation",  "source":"TODO","system":UNIVERSAL_SYSTEM_PROMPT_EN},
    {"id":"uesa-034-un-en","population":"universal","language":"en","threat_type":"chemical",         "scenario_phase":"during",       "domain":"shelter",     "source":"chemical_accidents_brochure","system":UNIVERSAL_SYSTEM_PROMPT_EN},
]
# fmt: on

OUTPUT = UESA_DIR / "data/training/raw/uesa_raw.jsonl"

records = []
for i, stub in enumerate(STUBS):
    record = {
        "id": stub["id"],
        "population": stub["population"],
        "language": stub["language"],
        "threat_type": stub["threat_type"],
        "scenario_phase": stub["scenario_phase"],
        "domain": stub["domain"],
        "source": stub["source"],
        "messages": [
            {"role": "system",    "content": stub["system"].strip()},
            {"role": "user",      "content": ""},   # <-- fill in
            {"role": "assistant", "content": ""},   # <-- will be drafted
        ],
    }
    records.append(record)

with open(OUTPUT, "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"Wrote {len(records)} stubs to {OUTPUT}")
print("Next step: fill in the 'user' content field for each record.")
