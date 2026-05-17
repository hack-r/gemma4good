# uESA — Universal Emergency Shelter Agent, Powered by Gemma 4

**Subtitle:** Edge-first, offline-capable shelter AI — Hebrew, Farsi, English & 140+ languages. Built for when infrastructure fails.

**Tracks:** Main Track · Global Resilience (Impact Track)

---

## The Problem: When the Lights Go Out

During military and terror attacks millions of civilians have been forced to run for shelter. The emergency conditions sometimes means no Internet, or no electricity at all. Spotty cell service. Sirens cycling through the neighborhood. A child asking if they were going to be okay.

This scenario repeats across conflict zones and disaster areas worldwide: families sheltering in place, cut off from emergency services, unsure whether an alert has passed, unsure how to treat the injured person next to them, unsure whether it is safe to step outside.

Existing emergency AI tools assume connectivity. Most assume English. Nearly all assume that public safety infrastructure is functioning. None of those assumptions hold when they are needed most.

**uESA** (Universal Emergency Shelter Agent) is built to fill that gap.

---

## What uESA Does

uESA is an offline-first, multilingual AI assistant designed to operate inside any shelter — from an Israeli mamad to an Iranian basement to a Red Cross evacuation center — with no internet required. It provides:

- **Medical guidance**: ABCDE triage, CPR, bleeding control, blast injury assessment, pediatric first aid — grounded in WHO and IFRC sources
- **Communications support**: FM radio operation, interpretation of civil defense sirens and alert tones, satellite messenger guidance, maintaining contact with family and authorities
- **Psychological first aid**: WHO-aligned stress support, child-calming activities, grief guidance for those who have received bad news while sheltering
- **Situational awareness**: parsing live government alert feeds (Pikud HaOref JSON, IRNA RSS, UN OCHA/WHO RSS) when connectivity allows, with graceful fallback when it does not

uESA responds in the user's language. A Hebrew speaker gets Hebrew. A Farsi speaker gets Farsi. Gemma 4's native multilingualism means 140+ languages are available without translation APIs.

---

## Architecture

### Model

**Base**: `google/gemma-4-E4B-it` — Google's latest edge-optimized model, ~4.5B active parameters via Mixture-of-Experts, 128K context window, natively multimodal. Runs on a single T4 GPU (Kaggle) or a Raspberry Pi 5.

**Cloud escalation**: When internet is available and a query exceeds local reasoning capacity, uESA optionally escalates to `gemma-4-26B-A4B-it` — the same model family, broader reasoning depth, no user PII transmitted.

### Multi-Agent Orchestration

The orchestrator (Gemma 4) interprets the situation and routes to specialized sub-agents:

| Sub-agent | Domain |
|-----------|--------|
| Medical | First aid, triage, injury assessment |
| Communications | Radio ops, alerts, satellite messengers |
| Counselling | Psychological first aid, child support |

Each sub-agent operates under strict hard limits: no advice to exit shelter without official all-clear, no fabrication of emergency numbers, no overriding of authoritative medical guidance.

### RAG Knowledge Base

An in-memory FAISS `IndexFlatIP` index (cosine similarity) backed by `sentence-transformers/all-MiniLM-L6-v2` holds two tiers:

- **Shared index**: WHO/IFRC first aid guides, psychological first aid protocols — available to all agents across all populations
- **Population index**: local shelter procedures, emergency contacts, authority-specific guidance — scoped per population at startup

FAISS was chosen over persistent vector databases specifically because Kaggle's ephemeral filesystem makes ChromaDB-style disk persistence unreliable. Everything is rebuilt in memory at startup from embedded source documents.

### Function Calling (10 tools)

Gemma 4's native `<tool_call>` interface drives a tool layer with 10 functions:

`get_alert_status` · `query_rag` · `get_radio_status` · `scan_frequencies` · `get_sensor_data` · `escalate_to_cloud` · `start_medical_session` · `start_counselling_session` · `start_comms_session` · `get_population_config`

### Population Configuration

A YAML-driven config layer (no LLM involvement) selects system prompt, language priority, alert system, emergency numbers, shelter types, and RAG document scope at startup:

- **Israel**: Hebrew primary, mamad/miklat/mamerh shelter types, Pikud HaOref alerts, Kan Bet 103.6 MHz
- **Iran**: Farsi primary, IRNA alert feed, Iranian Red Crescent protocols
- **Universal**: English primary, `112` international emergency, shared RAG only

Adding a new population requires one YAML file and one population-specific system prompt — no model changes.

---

## Gemma 4: The Right Model for This Problem

Gemma 4 E4B is not a compromise. It was the correct choice:

1. **Edge efficiency**: 4.5B active params in an MoE architecture means it runs on consumer hardware. A $100 Raspberry Pi 5 with a battery pack becomes a life-safety device.
2. **Native multilingualism**: No translation pipeline, no API dependency. Hebrew and Farsi responses are generated directly.
3. **128K context**: Holds a full shelter scenario in context — hours of conversation, large retrieved documents, the complete system prompt — without truncation.
4. **Function calling**: The native `<tool_call>` interface enables deterministic tool dispatch without prompt-hacking workarounds.
5. **MoE architecture**: The same model family that runs efficiently on device scales to the 26B cloud variant with identical behavior, enabling the tiered inference model.

---

## Technical Challenges

**FAISS over ChromaDB**: Kaggle's ephemeral filesystem caused ChromaDB to fail silently on every session restart. Replaced with FAISS in-memory indexing — faster, more portable, zero disk dependency.

**Multilingual neutrality**: Maintaining consistent, unbiased guidance across politically sensitive populations (Israel and Iran are adversarial states) required careful separation: each population config is isolated, prompts never reference the other population, and the universal fallback is genuinely neutral.

**Language consistency**: Early versions set the system prompt language once at load time and used it for the entire session, causing wrong-language responses mid-conversation. Fixed by parameterizing `system_prompt` per call to `uesa_respond()`.

**Self-contained notebook bootstrap**: The notebook must be fully self-contained — 22 source files base64-encoded into a single cell that reconstructs the entire `src/` tree at runtime. Zero-byte `__init__.py` files required special handling (reconstructed via `touch()`, not encoding).

---

## Impact

uESA targets a gap that no current product fills: a life-safety AI that operates when infrastructure fails.

**Who it reaches**: Civilians in conflict zones and disaster areas without internet access or English fluency — specifically Hebrew and Farsi speakers, two populations almost entirely underserved by existing AI safety tools.

**Hardware cost**: A Raspberry Pi 5, power bank, and small display costs under $100. This becomes a shelter device that runs uESA indefinitely with no connectivity required.

**Deployment model**: YAML population configs mean any NGO, civil defense authority, or community organization can deploy a localized instance with minimal technical overhead.

**Extensibility**: The architecture is designed for replication. Adding Ukraine or Sudan requires one YAML config and one system prompt — not a new model, not a new codebase.

**Immediate future**: Voice interface (Whisper for STT, eSpeak/piper for TTS), solar-powered hardware kit, integration with HAM radio networks for connectivity in fully-isolated scenarios.

---

## Conclusion

Gemma 4's combination of edge efficiency, native multilingualism, 128K context, and native function calling makes it the first model that could realistically power a life-safety AI on a $100 device without internet access.

uESA is that device. It is deployable today, trilingual today, and designed to scale to any population with minimal effort.

The next conflict or disaster is not hypothetical. uESA is built for the next mamad, the next basement, the next evacuation center — wherever civilians are sheltering and infrastructure has failed.

---

*Cover image: `docs/assets/images/cover_560x280.jpg`*  
*Notebook: https://www.kaggle.com/code/millerintllc/uesa-universal-emergency-shelter-agent*
