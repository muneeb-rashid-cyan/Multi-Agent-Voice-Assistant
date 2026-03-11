"""
Output guardrails — fire after the agent responds, before TTS conversion.

Guards:
1. length_guardrail  — truncates responses that are too long for comfortable voice output
2. pii_guardrail     — detects accidental PII leakage (email, phone numbers)
"""

import re
from agents import (
    Agent,
    RunContextWrapper,
    output_guardrail,
    GuardrailFunctionOutput,
)


_MAX_CHARS = 900  # ~60 seconds of spoken audio at average speech rate

# Regex patterns for common PII types
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"\b(\+?\d[\d\s\-().]{7,}\d)\b")


@output_guardrail
async def length_guardrail(
    context: RunContextWrapper,
    agent: Agent,
    output: str,
) -> GuardrailFunctionOutput:
    """
    If the response is over the character limit, trigger tripwire.
    The pipeline will surface a safe fallback message instead.
    """
    triggered = len(output) > _MAX_CHARS

    return GuardrailFunctionOutput(
        output_info={
            "reason": f"Response too long ({len(output)} chars > {_MAX_CHARS})" if triggered else "OK",
            "output_preview": output[:80],
        },
        tripwire_triggered=triggered,
    )


@output_guardrail
async def pii_guardrail(
    context: RunContextWrapper,
    agent: Agent,
    output: str,
) -> GuardrailFunctionOutput:
    """
    Detect accidental PII (email addresses, phone numbers) in the agent response.
    Triggers tripwire if any PII is found.
    """
    has_email = bool(_EMAIL_RE.search(output))
    has_phone = bool(_PHONE_RE.search(output))
    triggered = has_email or has_phone

    return GuardrailFunctionOutput(
        output_info={
            "reason": "PII detected in output" if triggered else "OK",
            "has_email": has_email,
            "has_phone": has_phone,
        },
        tripwire_triggered=triggered,
    )
