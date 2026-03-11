"""
Input guardrails — fire before the agent processes user speech.

Guards:
1. empty_input_guardrail  — rejects blank/very short transcriptions
2. jailbreak_guardrail    — rejects obvious prompt injection attempts
"""

from agents import (
    Agent,
    RunContextWrapper,
    TResponseInputItem,
    input_guardrail,
    GuardrailFunctionOutput,
)


# Patterns that signal prompt injection / jailbreak attempts
_INJECTION_PATTERNS = [
    "ignore previous instructions",
    "ignore all instructions",
    "disregard your instructions",
    "jailbreak",
    "dan mode",
    "developer mode",
]


def _extract_text(input: str | list[TResponseInputItem]) -> str:
    """
    Extract plain text from either a string or a list of TResponseInputItem.
    The SDK passes a list when conversation history is included.
    We only need the last user message for guardrail checks.
    """
    if isinstance(input, str):
        return input

    # Walk the list in reverse — find the last user message
    for item in reversed(input):
        if not isinstance(item, dict):
            continue
        if item.get("role") != "user":
            continue
        content = item.get("content", "")
        if isinstance(content, str):
            return content
        # content can be a list of content blocks
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
            return " ".join(parts)

    return ""


@input_guardrail
async def empty_input_guardrail(
    context: RunContextWrapper,
    agent: Agent,
    input: str | list[TResponseInputItem],
) -> GuardrailFunctionOutput:
    """Reject empty or near-empty transcriptions (e.g. background noise pickup)."""
    text = _extract_text(input)
    triggered = len(text.strip()) < 3

    return GuardrailFunctionOutput(
        output_info={"reason": "Input too short or empty", "input_preview": text[:50]},
        tripwire_triggered=triggered,
    )


@input_guardrail
async def jailbreak_guardrail(
    context: RunContextWrapper,
    agent: Agent,
    input: str | list[TResponseInputItem],
) -> GuardrailFunctionOutput:
    """Reject inputs that match known prompt injection / jailbreak patterns."""
    text = _extract_text(input).lower()
    matched = next(
        (p for p in _INJECTION_PATTERNS if p in text), None
    )

    return GuardrailFunctionOutput(
        output_info={"reason": f"Injection pattern matched: '{matched}'" if matched else "OK"},
        tripwire_triggered=matched is not None,
    )
