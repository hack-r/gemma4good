"""
uESA — Orchestrator
Routes user input to the appropriate sub-agent and manages the tool-call loop.
"""

from src.agent.subagents.medical import MEDICAL_SUB_AGENT_PROMPT
from src.agent.subagents.comms import COMMS_SUB_AGENT_PROMPT
from src.agent.subagents.counselling import COUNSELLING_SUB_AGENT_PROMPT

# Keywords used for lightweight sub-agent routing before the LLM call.
# The model can override this via its tool calls.
_ROUTING_HINTS = {
    "medical": [
        "bleed", "wound", "cut", "burn", "broken", "fracture", "pain", "pulse",
        "breathing", "unconscious", "cpr", "first aid", "injured", "blood",
        "הזעתה", "פצוע", "דם", "כאב",  # Hebrew
        "خون", "زخم", "درد", "مصدوم",  # Farsi
    ],
    "comms": [
        "radio", "signal", "siren", "alert", "broadcast", "message", "internet",
        "connection", "phone", "call", "fm", "frequency",
        "רדיו", "אות", "אזעקה",  # Hebrew
        "رادیو", "آژیر", "ارتباط",  # Farsi
    ],
    "counselling": [
        "scared", "afraid", "panic", "anxious", "crying", "child", "children",
        "calm", "stress", "fear", "worried", "nightmare", "activity", "bored",
        "מפחד", "ילד", "בכי", "לחץ",  # Hebrew
        "ترس", "بچه", "گریه", "اضطراب",  # Farsi
    ],
}


def _route(user_input: str) -> str | None:
    """Return the sub-agent role that best matches the input, or None for general."""
    text = user_input.lower()
    scores = {role: 0 for role in _ROUTING_HINTS}
    for role, keywords in _ROUTING_HINTS.items():
        for kw in keywords:
            if kw in text:
                scores[role] += 1
    best = max(scores, key=scores.__getitem__)
    return best if scores[best] > 0 else None


def uesa_turn(
    user_input: str,
    history: list,
    model,
    processor,
    system_prompt: str,
    retriever,
) -> str:
    """
    One agent turn.

    1. Augment system prompt with RAG context.
    2. Route to sub-agent if a domain is detected (appends sub-agent guidance).
    3. Call the model with the full message history + tool definitions.
    4. Handle any tool calls (deterministic dispatcher).
    5. Return the final text response.
    """
    # [TODO] Replace stub implementation below with full tool-call loop from notebook cell 6.

    # 1. RAG augmentation
    rag_context = ""
    if retriever is not None:
        rag_context = retriever.query(user_input)

    # 2. Sub-agent routing
    role = _route(user_input)
    sub_prompt = ""
    if role == "medical":
        sub_prompt = "\n\n---\n" + MEDICAL_SUB_AGENT_PROMPT
    elif role == "comms":
        sub_prompt = "\n\n---\n" + COMMS_SUB_AGENT_PROMPT
    elif role == "counselling":
        sub_prompt = "\n\n---\n" + COUNSELLING_SUB_AGENT_PROMPT

    full_system = system_prompt + sub_prompt
    if rag_context:
        full_system += "\n\n" + rag_context

    # 3. Build message list for the model
    messages = []
    for turn in history:
        messages.append(turn)
    messages.append({"role": "user", "content": [{"type": "text", "text": user_input}]})

    # Prepend system prompt as leading user message (Gemma 4 chat format)
    messages = [{"role": "user", "content": [{"type": "text", "text": full_system}]}] + messages

    if model is None:
        return "[Model not loaded — run without --no-model for real responses]"

    inputs = processor.apply_chat_template(
        messages, tokenize=True, return_dict=True,
        return_tensors="pt", add_generation_prompt=True,
    ).to(model.device)

    outputs = model.generate(
        **inputs, max_new_tokens=1024,
        temperature=0.7, do_sample=True, repetition_penalty=1.2,
    )
    return processor.decode(
        outputs[0][inputs.input_ids.shape[-1]:], skip_special_tokens=True
    )
