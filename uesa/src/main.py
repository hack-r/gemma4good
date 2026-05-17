"""
uESA — Universal Emergency Shelter Agent
Entry point: population selection, model loading, and main chat loop.

Run:
    python src/main.py
    python src/main.py --population israel --ui gradio
    python src/main.py --population iran --ui cli
"""

import argparse
import sys
import yaml
from pathlib import Path

# Base directory = uesa/  (this file lives at uesa/src/main.py)
BASE_DIR = Path(__file__).resolve().parents[1]

# Ensure uesa/ is on sys.path so `from src.*` imports resolve regardless of CWD
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# ── Available populations ──────────────────────────────────────────────────────
POPULATIONS = {
    "israel": {
        "name": "Israel 🇮🇱",
        "available_langs": {"he": "Hebrew (עברית)", "en": "English", "fa": "Farsi (فارسی)"},
        "default_lang": "he",
        "config": "configs/israel.yaml",
    },
    "iran": {
        "name": "Iran 🇮🇷",
        "available_langs": {"fa": "Farsi (فارسی)", "en": "English"},
        "default_lang": "fa",
        "config": "configs/iran.yaml",
    },
    "universal": {
        "name": "Universal 🌐",
        "available_langs": {"en": "English"},
        "default_lang": "en",
        "config": "configs/universal.yaml",
    },
}

LANGUAGE_NAMES = {"he": "Hebrew (עברית)", "fa": "Farsi (فارسی)", "en": "English"}


def select_population_interactive() -> str:
    """Prompt the user to select a location at startup."""
    print("\n" + "=" * 60)
    print("  uESA — Universal Emergency Shelter Agent")
    print("=" * 60)
    print("\nSelect your location:\n")
    keys = list(POPULATIONS.keys())
    for i, key in enumerate(keys, 1):
        p = POPULATIONS[key]
        print(f"  [{i}] {p['name']}")
    print()
    while True:
        try:
            choice = input("Enter number: ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(keys):
                return keys[idx]
        except (ValueError, KeyboardInterrupt):
            pass
        print("  Invalid selection. Please try again.")


def select_language_interactive(population: str) -> str:
    """After location is chosen, ask which language the user prefers."""
    langs = POPULATIONS[population]["available_langs"]
    if len(langs) == 1:
        return next(iter(langs))  # only one option, skip the question

    default = POPULATIONS[population]["default_lang"]
    print("\nSelect your preferred language:\n")
    lang_keys = list(langs.keys())
    for i, code in enumerate(lang_keys, 1):
        marker = "  (default)" if code == default else ""
        print(f"  [{i}] {langs[code]}{marker}")
    print()
    print("  Note: this is only an optimization hint — you can write to the AI")
    print("  in any language at any time and it will follow your lead.")
    print()
    while True:
        try:
            choice = input("Enter number (or press Enter for default): ").strip()
            if choice == "":
                return default
            idx = int(choice) - 1
            if 0 <= idx < len(lang_keys):
                return lang_keys[idx]
        except (ValueError, KeyboardInterrupt):
            pass
        print("  Invalid selection. Please try again.")


def load_config(population: str) -> dict:
    config_path = BASE_DIR / POPULATIONS[population]["config"]
    if not config_path.exists():
        sys.exit(f"Config not found: {config_path}")
    with open(config_path) as f:
        return yaml.safe_load(f)


def load_system_prompt(population: str, language: str) -> str:
    """Load the population system prompt, with an explicit language override if needed."""
    if population == "israel":
        from src.agent.system_prompts.israel import ISRAEL_SYSTEM_PROMPT
        prompt = ISRAEL_SYSTEM_PROMPT
    elif population == "iran":
        from src.agent.system_prompts.iran import IRAN_SYSTEM_PROMPT
        prompt = IRAN_SYSTEM_PROMPT
    else:
        from src.agent.system_prompts.universal import UNIVERSAL_SYSTEM_PROMPT_EN
        prompt = UNIVERSAL_SYSTEM_PROMPT_EN

    # Append an override if the user chose a non-default language
    # (e.g. an English-only speaker in Israel still gets Israel emergency numbers)
    default_lang = POPULATIONS[population]["default_lang"]
    if language != default_lang:
        lang_name = POPULATIONS[population]["available_langs"].get(language, language)
        prompt += (
            f"\n\n## Language Override\n"
            f"The user has selected {lang_name} as their preferred language. "
            f"Respond in {lang_name} regardless of the default language directive above."
        )
    return prompt


def load_model(config: dict):
    """Load Gemma 4 E4B with 4-bit quantization and optional fine-tuned adapter."""
    import torch
    from transformers import AutoProcessor, AutoModelForCausalLM, BitsAndBytesConfig
    from peft import PeftModel

    model_id = "google/gemma-4-E4B-it"
    adapter_path = Path("uesa_lora_adapter")

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
    )

    print(f"\nLoading {model_id}...")
    processor = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, quantization_config=bnb, device_map="auto"
    )

    if adapter_path.exists():
        print(f"Loading fine-tuned adapter from {adapter_path}...")
        model = PeftModel.from_pretrained(model, str(adapter_path))

    print("Model ready.\n")
    return model, processor


def build_rag(population: str):
    """Initialize the dual-collection RAG retriever."""
    import os
    os.chdir(BASE_DIR)  # ensure relative RAG paths in retriever resolve correctly
    from src.rag.retriever import UESARetriever
    retriever = UESARetriever(population=population)
    retriever.build_if_needed()
    return retriever


def run_cli(model, processor, system_prompt: str, retriever, config: dict):
    """Simple command-line chat loop."""
    from src.agent.orchestrator import uesa_turn

    lang = config["languages"]["primary"]
    lang_name = LANGUAGE_NAMES.get(lang, lang)
    pop_name = config["display_name"]

    print(f"{'='*60}")
    print(f"  uESA ready — {pop_name} | {lang_name}")
    print(f"  Type 'exit' or Ctrl+C to quit.")
    print(f"{'='*60}\n")

    history = []
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nStay safe. Goodbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "bye"):
            print("Stay safe. Goodbye.")
            break

        response = uesa_turn(
            user_input=user_input,
            history=history,
            model=model,
            processor=processor,
            system_prompt=system_prompt,
            retriever=retriever,
        )
        print(f"\nuESA: {response}\n")
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": response})


def run_gradio(model, processor, system_prompt: str, retriever, config: dict):
    """Launch Gradio web UI."""
    import gradio as gr
    from src.agent.orchestrator import uesa_turn

    def chat_fn(message, history):
        response = uesa_turn(
            user_input=message,
            history=history,
            model=model,
            processor=processor,
            system_prompt=system_prompt,
            retriever=retriever,
        )
        return response

    pop_name = config["display_name"]
    lang = LANGUAGE_NAMES.get(config["languages"]["primary"], "")

    demo = gr.ChatInterface(
        fn=chat_fn,
        title=f"🚨 uESA — {pop_name}",
        description=(
            f"Universal Emergency Shelter Agent · {lang} · "
            "Powered by Gemma 4 E4B · Offline-capable"
        ),
        theme=gr.themes.Soft(),
    )
    demo.launch(share=True)


def main():
    parser = argparse.ArgumentParser(description="uESA — Universal Emergency Shelter Agent")
    parser.add_argument(
        "--population", choices=list(POPULATIONS.keys()),
        help="Location preset. Prompts interactively if not specified."
    )
    parser.add_argument(
        "--language", choices=list(LANGUAGE_NAMES.keys()),
        help="Preferred response language. Prompts interactively if not specified."
    )
    parser.add_argument(
        "--ui", choices=["cli", "gradio"], default="cli",
        help="Interface mode (default: cli)"
    )
    parser.add_argument(
        "--no-model", action="store_true",
        help="Skip model loading (for config/RAG testing)"
    )
    args = parser.parse_args()

    # 1. Select population (location)
    population = args.population or select_population_interactive()
    print(f"\nLocation: {POPULATIONS[population]['name']}")

    # 2. Select language (separate from location — e.g. English speaker in Israel)
    language = args.language or select_language_interactive(population)
    lang_label = POPULATIONS[population]["available_langs"].get(language, language)
    print(f"Language: {lang_label}")

    # 3. Load config
    config = load_config(population)

    # 4. Load system prompt
    system_prompt = load_system_prompt(population, language)

    # 5. Build RAG index
    print("Initializing knowledge base...")
    retriever = build_rag(population)

    # 6. Load model
    if args.no_model:
        model, processor = None, None
        print("Model loading skipped (--no-model).")
    else:
        model, processor = load_model(config)

    # 7. Launch UI
    if args.ui == "gradio":
        run_gradio(model, processor, system_prompt, retriever, config)
    else:
        run_cli(model, processor, system_prompt, retriever, config)


if __name__ == "__main__":
    main()
