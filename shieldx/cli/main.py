from __future__ import annotations

import sys
from typing import List, Optional

import typer
from rich.console import Console

# Import your existing modular commands exactly as you wrote them!
from shieldx.cli.commands import run_command, validate_command, version_command
from shieldx.cli.ui import print_banner

# Initialize Typer with Rich formatting enabled
app = typer.Typer(
    name="shieldx",
    add_completion=False,  
    help="ShieldX CLI - LLM validation and safety framework",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
console = Console()


@app.command(help="Show ShieldX version")
def version() -> None:
    version_command()


@app.command(help="Validate text or JSON")
def validate(
    text: Optional[str] = typer.Option(None, help="Raw input text"),
    file: Optional[str] = typer.Option(None, help="Path to input file"),
    min_length: Optional[int] = typer.Option(None, help="Minimum length"),
    max_length: Optional[int] = typer.Option(None, help="Maximum length"),
    block_word: List[str] = typer.Option([], help="Words to block (use multiple times)"),
    json: bool = typer.Option(False, "--json", help="Validate as JSON"),
    required_key: List[str] = typer.Option([], help="Required JSON keys"),
    redact_pii: bool = typer.Option(False, "--redact-pii", help="Redact PII"),
    stop_on_fail: bool = typer.Option(False, "--stop-on-fail", help="Stop on first failure"),
    no_auto_fix: bool = typer.Option(False, "--no-auto-fix", help="Disable auto repair"),
) -> None:
    # Mutually exclusive group logic
    if not text and not file:
        console.print("[bold red]Error:[/bold red] Must provide either --text or --file")
        raise typer.Exit(1)
    if text and file:
        console.print("[bold red]Error:[/bold red] Cannot provide both --text and --file")
        raise typer.Exit(1)

    # Call your existing command function
    ret_code = validate_command(
        text=text,
        file=file,
        min_length=min_length,
        max_length=max_length,
        block_words=block_word,
        require_json=json,
        required_keys=required_key,
        redact_pii=redact_pii,
        stop_on_fail=stop_on_fail,
        no_auto_fix=no_auto_fix,
    )
    raise typer.Exit(ret_code)


@app.command(help="Generate with LLM and validate output")
def run(
    prompt: Optional[str] = typer.Option(None, help="User prompt text"),
    prompt_file: Optional[str] = typer.Option(None, help="Path to prompt file"),
    system_prompt: Optional[str] = typer.Option(None, help="System prompt text"),
    system_prompt_file: Optional[str] = typer.Option(None, help="Path to system prompt file"),
    api_key: Optional[str] = typer.Option(None, help="OpenAI API key"),
    model: str = typer.Option("gpt-4o-mini", help="LLM model name"),
    max_retries: int = typer.Option(0, help="Retry attempts if validation fails"),
    temperature: Optional[float] = typer.Option(None, help="Sampling temperature"),
    min_length: Optional[int] = typer.Option(None, help="Minimum length"),
    max_length: Optional[int] = typer.Option(None, help="Maximum length"),
    block_word: List[str] = typer.Option([], help="Words to block"),
    json: bool = typer.Option(False, "--json", help="Validate as JSON"),
    required_key: List[str] = typer.Option([], help="Required JSON keys"),
    redact_pii: bool = typer.Option(False, "--redact-pii", help="Redact PII"),
    stop_on_fail: bool = typer.Option(False, "--stop-on-fail", help="Stop on first failure"),
    no_auto_fix: bool = typer.Option(False, "--no-auto-fix", help="Disable auto repair"),
) -> None:
    # Mutually exclusive groups logic
    if not prompt and not prompt_file:
        console.print("[bold red]Error:[/bold red] Must provide either --prompt or --prompt-file")
        raise typer.Exit(1)
    if prompt and prompt_file:
        console.print("[bold red]Error:[/bold red] Cannot provide both --prompt and --prompt-file")
        raise typer.Exit(1)
    if system_prompt and system_prompt_file:
        console.print("[bold red]Error:[/bold red] Cannot provide both --system-prompt and --system-prompt-file")
        raise typer.Exit(1)

    # Call your existing command function
    ret_code = run_command(
        prompt=prompt,
        prompt_file=prompt_file,
        system_prompt=system_prompt,
        system_prompt_file=system_prompt_file,
        api_key=api_key,
        model=model,
        max_retries=max_retries,
        temperature=temperature,
        min_length=min_length,
        max_length=max_length,
        block_words=block_word,
        require_json=json,
        required_keys=required_key,
        redact_pii=redact_pii,
        stop_on_fail=stop_on_fail,
        no_auto_fix=no_auto_fix,
    )
    raise typer.Exit(ret_code)


def main() -> int:
    # Safely map 'shieldx help' and 'shieldx help <cmd>' to proper formatting
    if len(sys.argv) > 1 and sys.argv[1] == "help":
        if len(sys.argv) == 2:
            sys.argv[1] = "--help"
        elif len(sys.argv) >= 3:
            cmd = sys.argv[2]
            sys.argv = [sys.argv[0], cmd, "--help"]

    # Only print the banner when showing help menus
    if "--help" in sys.argv or "-h" in sys.argv:
        print_banner()

    try:
        app()
        return 0
    except SystemExit as e:
        return e.code or 0


if __name__ == "__main__":
    sys.exit(main())