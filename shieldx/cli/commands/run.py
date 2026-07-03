from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from shieldx.cli.ui import console, print_banner, print_error, render_report
from shieldx.llm.openai import OpenAIClient
from shieldx.schema.contract import Contract
from shieldx.shield import Shield
from shieldx.validators.json import RequiredKeysValidator, ValidJSONValidator
from shieldx.validators.pii import PIIRedactionValidator
from shieldx.validators.text import (
    BlockedWordsValidator,
    MaxLengthValidator,
    MinLengthValidator,
)


def _read_text_or_file(
    text: Optional[str],
    file_path: Optional[str],
    label: str,
) -> str:
    if text is not None:
        return text

    if file_path is not None:
        return Path(file_path).read_text(encoding="utf-8")

    raise ValueError(f"Provide either --{label} or --{label}-file.")


def run_command(
    prompt: Optional[str] = None,
    prompt_file: Optional[str] = None,
    system_prompt: Optional[str] = None,
    system_prompt_file: Optional[str] = None,
    api_key: Optional[str] = None,
    model: str = "gpt-4o-mini",
    max_retries: int = 0,
    temperature: Optional[float] = None,
    min_length: Optional[int] = None,
    max_length: Optional[int] = None,
    block_words: Optional[List[str]] = None,
    require_json: bool = False,
    required_keys: Optional[List[str]] = None,
    redact_pii: bool = False,
    stop_on_fail: bool = False,
    no_auto_fix: bool = False,
) -> int:
    try:
        user_prompt = _read_text_or_file(prompt, prompt_file, "prompt")
        final_system_prompt = None
        if system_prompt is not None or system_prompt_file is not None:
            final_system_prompt = _read_text_or_file(
                system_prompt, system_prompt_file, "system-prompt"
            )
    except Exception as exc:
        print_error(str(exc))
        return 1

    resolved_api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not resolved_api_key:
        print_error("Missing OpenAI API key. Use --api-key or set OPENAI_API_KEY.")
        return 1

    shield = Shield(
        name="shieldx-run",
        auto_fix=not no_auto_fix,
        stop_on_fail=stop_on_fail,
    )

    if min_length is not None:
        shield.use(MinLengthValidator(min_length))

    if max_length is not None:
        shield.use(MaxLengthValidator(max_length))

    if block_words:
        shield.use(BlockedWordsValidator(block_words))

    if redact_pii:
        shield.use(PIIRedactionValidator())

    # Optional direct validators
    # Contract will also apply JSON/required-key validators automatically
    if require_json and not required_keys:
        shield.use(ValidJSONValidator())

    if required_keys and not require_json:
        shield.use(RequiredKeysValidator(required_keys))

    contract = None
    if require_json or required_keys:
        contract = Contract(
            name="shieldx-cli-contract",
            required_keys=required_keys or [],
            json_only=(require_json or bool(required_keys)),
        )

    client = OpenAIClient(api_key=resolved_api_key, model=model)

    kwargs = {}
    if temperature is not None:
        kwargs["temperature"] = temperature

    try:
        print_banner()
        with console.status("[bold cyan]Generating, validating, and repairing if needed...[/bold cyan]", spinner="dots"):
            report = shield.generate(
                client=client,
                prompt=user_prompt,
                system_prompt=final_system_prompt,
                contract=contract,
                max_retries=max_retries,
                **kwargs,
            )

        render_report(report)
        return 0 if report.passed else 1

    except Exception as exc:
        print_error(str(exc))
        return 1