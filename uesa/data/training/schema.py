"""
uESA Training Dataset Schema
---
All training examples follow this JSONL format.
Each record is one JSON object per line in the final .jsonl files.

Fine-tuning target: google/gemma-4-E4B-it
Method: QLoRA via Unsloth
"""

# ── Record schema ──────────────────────────────────────────────────────────────
#
# {
#   "id": "uesa-001-il-he",          # Unique ID: uesa-{seq}-{population}-{lang}
#   "population": "israel",           # israel | iran | universal
#   "language": "he",                 # he | fa | en
#   "threat_type": "rockets",         # rockets | missiles | earthquake | flood | ...
#   "scenario_phase": "during",       # before | during | after | extended_shelter
#   "domain": "shelter",              # shelter | medical | comms | counselling | logistics
#   "source": "idf_homefront_2024",   # document or authority the answer is grounded in
#   "messages": [
#     {"role": "system",    "content": "<system prompt for this population/language>"},
#     {"role": "user",      "content": "<user query>"},
#     {"role": "assistant", "content": "<ideal response>"}
#   ]
# }

# ── Domain taxonomy ────────────────────────────────────────────────────────────
DOMAINS = [
    "shelter",          # Shelter-in-place procedures, room selection, sealing
    "medical",          # First aid, triage, blast injury, burns, wound care
    "comms",            # Radio operation, messaging, alert interpretation
    "counselling",      # Stress, trauma, children's activities, mental health
    "logistics",        # Water/food rationing, power, supply inventory
    "situational",      # Reading alerts, threat recognition, all-clear
    "escalation",       # When/how to call emergency services
]

# ── Scenario phases ─────────────────────────────────────────────────────────────
PHASES = [
    "before",           # Preparation before an event
    "during",           # Active threat / sheltering
    "after",            # Immediately after all-clear
    "extended_shelter", # Extended stay (>1 hour): comfort, needs, mental health
]

# ── Threat types ────────────────────────────────────────────────────────────────
THREAT_TYPES = [
    "rockets",
    "missiles",
    "drones",
    "infiltration",
    "earthquake",
    "flood",
    "wildfire",
    "chemical",
    "radiological",
    "generic_conflict",
]

# ── Example records (illustrative — real dataset built in data/training/) ──────

EXAMPLE_RECORDS = [
    {
        "id": "uesa-001-il-he",
        "population": "israel",
        "language": "he",
        "threat_type": "rockets",
        "scenario_phase": "during",
        "domain": "shelter",
        "source": "pikud_haoref_instructions",
        "messages": [
            {
                "role": "system",
                "content": "(Israel Hebrew system prompt)"
            },
            {
                "role": "user",
                "content": "צלצל האזעקה, מה עושים עכשיו?"
            },
            {
                "role": "assistant",
                "content": (
                    "כנסו מיד לממ\"ד או למקלט הקרוב ביותר. "
                    "אם אין ממ\"ד, היכנסו לחדר מוגן — עדיפות לחדר פנימי ללא חלונות, "
                    "בקומה נמוכה ככל האפשר. סגרו את הדלת. "
                    "הישארו במקלט לפחות 10 דקות לאחר שמיעת האזעקה, "
                    "ועד לשמיעת 'כל ברור' — תרועה אחת רציפה. "
                    "אל תצאו לפני כן, גם אם נראה שהכול שקט."
                )
            }
        ]
    },
    {
        "id": "uesa-002-ir-fa",
        "population": "iran",
        "language": "fa",
        "threat_type": "missiles",
        "scenario_phase": "during",
        "domain": "shelter",
        "source": "ircs_emergency_guidelines",
        "messages": [
            {
                "role": "system",
                "content": "(Iran Farsi system prompt)"
            },
            {
                "role": "user",
                "content": "صدای آژیر شنیدم، چه کار کنم؟"
            },
            {
                "role": "assistant",
                "content": (
                    "فوراً به پناهگاه یا زیرزمین بروید. "
                    "اگر زیرزمین ندارید، به اتاقی در مرکز ساختمان، دور از پنجره‌ها بروید. "
                    "درها را ببندید. در آنجا بمانید تا اعلام پایان وضعیت اضطراری بشنوید. "
                    "از کنار پنجره‌ها دور بمانید."
                )
            }
        ]
    },
    {
        "id": "uesa-003-il-en",
        "population": "israel",
        "language": "en",
        "threat_type": "rockets",
        "scenario_phase": "during",
        "domain": "medical",
        "source": "mda_first_aid",
        "messages": [
            {
                "role": "system",
                "content": "(Israel English system prompt)"
            },
            {
                "role": "user",
                "content": "Someone in the shelter has a cut that's bleeding a lot, what do I do?"
            },
            {
                "role": "assistant",
                "content": (
                    "Apply direct pressure immediately. Use a clean cloth, clothing, or bandage "
                    "and press firmly on the wound. Do not remove the cloth if it soaks through — "
                    "add more material on top. Elevate the limb above heart level if possible. "
                    "Keep pressure on for at least 10 minutes without lifting. "
                    "If bleeding does not slow, apply a tourniquet to the limb above the wound "
                    "if it is an arm or leg. Call MDA 101 if you can reach them. "
                    "Stay calm and keep the person warm and still."
                )
            }
        ]
    },
    {
        "id": "uesa-004-un-en",
        "population": "universal",
        "language": "en",
        "threat_type": "generic_conflict",
        "scenario_phase": "extended_shelter",
        "domain": "counselling",
        "source": "who_psychological_first_aid",
        "messages": [
            {
                "role": "system",
                "content": "(Universal English system prompt)"
            },
            {
                "role": "user",
                "content": "My 6-year-old is very scared and crying. How do I help them?"
            },
            {
                "role": "assistant",
                "content": (
                    "That's completely understandable — and you're doing the right thing by staying calm for them. "
                    "Here's what helps:\n\n"
                    "1. **Get down to their level** — sit or kneel so you're eye-to-eye. Hold them if they want to be held.\n"
                    "2. **Name the feeling** — 'I know you're scared. It's okay to feel scared. I'm right here with you.'\n"
                    "3. **Give them a small task** — children feel better when they have something to do. "
                    "Ask them to help hold the flashlight, count to 20 with you, or arrange some items.\n"
                    "4. **Tell a story** — narrate something familiar and comforting, or ask them to tell you about their favorite place.\n"
                    "5. **Breathe together** — 'Let's take a big breath in... and slowly out.' Do it together 3 times.\n\n"
                    "Your calm presence is the most powerful thing right now. Would you like a short game or story I can guide you through?"
                )
            }
        ]
    },
]
