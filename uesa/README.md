# uESA — Universal Emergency Shelter Agent
### Gemma 4 Good Hackathon Submission

**Track:** Impact Track — Safety & Trust / Global Resilience

---

## Motivation

Some civilian populations, particularly in the Middle East, face a recurring need for emergency health, safety, and sheltering services. This need has skyrocketed in recent years, such as during the events of October 7, 2023 and subsequent military engagements. Civilians sheltering need more than walls. They need reliable, authoritative guidance — for medical emergencies, communications, mental wellbeing, and survival — even when the internet is gone.

uESA is a **universal**, **offline-first**, **edge-deployable**, **extensible**, emergency shelter agent. It runs on commodity hardware (Pi, older laptops, etc.), speaks the user's language, and degrades gracefully from cloud to edge and fully-air-gapped operation. Even in offline scenarios it knows how to utilize potentially connected radios or sensors to monitor for updated information and sensor readings.

---

## Core Principles

1. **Offline-first** — fully functional with zero internet. Every critical function runs locally.
2. **Universal** — not tied to any single country's infrastructure or political system.
3. **Multilingual** — Gemma 4 natively understands 140+ languages. For this hackathon we are optimizing training content and RAG documents around three: English, Farsi (فارسی), and Hebrew (עברית).
4. **Edge-deployable** — targets Gemma 4 E4B; runs on a Raspberry Pi 5, laptop, or phone.
5. **Tiered intelligence** — escalates to hosted Gemma 4 26B/31B when connectivity exists.
6. **Life-safety grade** — deterministic logic guards all safety-critical outputs; LLM is an advisor, not the final word on evacuation orders or medication dosing.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                          uESA Runtime                            │
│                                                                  │
│  ┌──────────────┐    ┌────────────────────────────────────────┐ │
│  │  Setup /     │───▶│          Orchestrator Agent            │ │
│  │  Pop Config  │    │      (Gemma 4 E4B, fine-tuned)         │ │
│  └──────────────┘    └────────────┬──────────┬───────────────┘ │
│                                   │          │          │       │
│                          ┌────────▼──┐ ┌─────▼────┐ ┌──▼────┐ │
│                          │  Medical  │ │  Comms   │ │Counsel│ │
│                          │  Agent    │ │  Agent   │ │ Agent │ │
│                          └───────────┘ └──────────┘ └───────┘ │
│                                                                  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │               Shared Services  (all agents)               │  │
│  │                                                           │  │
│  │  ┌───────────────────────────┐  ┌──────────────────────┐ │  │
│  │  │       RAG Retriever       │  │  Function / MCP Tools│ │  │
│  │  │  shared collection        │  │  radio · sensors     │ │  │
│  │  │  + population-specific    │  │  alert feeds · cloud │ │  │
│  │  │  (ChromaDB, offline-first)│  │  (placeholder)       │ │  │
│  │  └───────────────────────────┘  └──────────────────────┘ │  │
│  └───────────────────────────────────────────────────────────┘  │
│                                                                  │
│  ── Tiered Inference ─────────────────────────────────────────  │
│   Online:  Gemma 4 26B A4B MoE (hosted — placeholder)          │
│   Offline: Gemma 4 E4B (local, fine-tuned)                     │
└──────────────────────────────────────────────────────────────────┘
```

---

## Models

| Role | Model | Where |
|------|-------|--------|
| Primary edge agent | `google/gemma-4-E4B-it` + QLoRA adapter | On-device |
| Cloud escalation | `google/gemma-4-26B-A4B-it` | Hosted (optional) |
| Fine-tuning base | `google/gemma-4-E4B-it` | Kaggle (training notebook) |

---

## Supported Populations (v1)

| Population | Language | Alert System | Shelter Type |
|------------|----------|-------------|--------------|
| 🇮🇱 Israel | Hebrew + English | Pikud HaOref (Home Front Command) | Mamad / Miklat |
| 🇮🇷 Iran | Farsi + English | IRCS / government broadcasts | Basement / interior room |
| 🌐 Universal | English | Generic | Generic interior shelter |

---

## Sub-agents

- **Medical** — first aid, triage, medication queries (RAG-backed)
- **Communications** — radio operation, status broadcasting, message relay
- **Counselling** — stress management, children's activities, mental health support
- *(Planned)* **Logistics** — water/food rationing, supply tracking

---

## Function Tools

- `get_radio_status()` / `broadcast_radio(message)` — SDR or HAM radio integration
- `get_sensor_data(sensor_id)` — smoke, CO, radiation sensors
- `fetch_trusted_source(url)` — pulls from whitelisted official sources when online
- `escalate_to_cloud(context)` — routes query to hosted Gemma 4 26B if connectivity available
- `get_alert_feed(population)` — parses official emergency alert feeds

---

## Project Structure

```
uesa/
├── README.md
├── docs/
│   └── kaggle_writeup_draft.md        # Local draft of Kaggle submission writeup
├── notebooks/
│   └── uesa-kaggle-submission.ipynb   # Main Kaggle submission notebook
├── src/
│   ├── main.py                        # Entry point: population/language selection
│   ├── agent/
│   │   ├── orchestrator.py            # Main agent loop
│   │   ├── system_prompts/
│   │   │   ├── israel.py
│   │   │   ├── iran.py
│   │   │   └── universal.py
│   │   └── subagents/
│   │       ├── medical.py
│   │       ├── comms.py
│   │       └── counselling.py
│   ├── functions/
│   │   ├── radio.py
│   │   ├── sensors.py
│   │   ├── internet.py
│   │   └── cloud_escalation.py        # Placeholder — not implemented this submission
│   ├── rag/
│   │   ├── index_builder.py           # Builds shared + population-specific collections
│   │   └── retriever.py              # Dual-collection retrieval (shared + pop-specific)
│   └── setup/
│       └── population_config.py       # Deterministic setup logic
├── data/
│   ├── training/
│   │   ├── raw/                       # Source docs for dataset creation
│   │   └── processed/                 # Final JSONL training files
│   └── rag_docs/
│       ├── shared/                    # Available to all populations & all agents
│       └── population_specific/       # Routed only to matching population's RAG
│           ├── israel/
│           └── iran/
└── configs/
    ├── israel.yaml
    ├── iran.yaml
    └── universal.yaml
```

---

## Hackathon Submission Checklist

- [ ] Kaggle writeup (≤1,500 words)
- [ ] YouTube video (≤3 min)
- [ ] Public GitHub / Kaggle notebook
- [ ] Live demo URL
- [ ] Cover image for media gallery
