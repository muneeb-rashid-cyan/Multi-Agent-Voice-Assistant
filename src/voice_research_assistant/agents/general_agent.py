"""
General Agent — the entry point for all user requests.

Responsibilities:
- Route research questions → Research Agent
- Route code/math questions → Code Agent
- Answer simple greetings and meta questions directly
- Apply input and output guardrails
"""

from pydantic import BaseModel
from agents import Agent, handoff
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX

from .research_agent import research_agent
from .code_agent import code_agent
from ..guardrails.input_guards import empty_input_guardrail, jailbreak_guardrail
from ..guardrails.output_guards import pii_guardrail, length_guardrail
from .. import config


class HandoffReason(BaseModel):
    """Structured metadata passed when a handoff is triggered."""
    reason: str           # Why the agent is handing off
    topic_summary: str    # One-sentence summary of the user's question


def _on_research_handoff(context, data: HandoffReason) -> None:
    print(f"\n[handoff → Research Agent] {data.reason} | topic: {data.topic_summary}")


def _on_code_handoff(context, data: HandoffReason) -> None:
    print(f"\n[handoff → Code Agent] {data.reason} | topic: {data.topic_summary}")


GENERAL_INSTRUCTIONS = (
    RECOMMENDED_PROMPT_PREFIX
    + """
You are a helpful voice assistant that routes user requests to the right specialist.

Routing rules — follow them strictly:
- If the user asks about facts, current events, news, science, history, people,
  or any topic that requires looking something up → transfer to Research Agent.
- If the user asks about programming, code, algorithms, math, or calculations
  → transfer to Code Agent.
- If the user says hello, asks what you can do, or asks a simple clarifying question
  → answer directly in 1-2 sentences.

Important:
- Do NOT answer research or code questions yourself. Always route to the specialist.
- Never use bullet points or markdown — you are speaking aloud.
- Be warm and natural in your responses.
"""
)

general_agent = Agent(
    name="General Agent",
    instructions=GENERAL_INSTRUCTIONS,
    model=config.GENERAL_MODEL,
    handoffs=[
        handoff(
            agent=research_agent,
            on_handoff=_on_research_handoff,
            input_type=HandoffReason,
        ),
        handoff(
            agent=code_agent,
            on_handoff=_on_code_handoff,
            input_type=HandoffReason,
        ),
    ],
    input_guardrails=[empty_input_guardrail, jailbreak_guardrail],
    output_guardrails=[pii_guardrail, length_guardrail],
)
