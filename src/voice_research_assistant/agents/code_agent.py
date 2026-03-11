"""
Code Agent — specialist for programming questions, math, and algorithmic problems.
Uses the calculator tool for arithmetic expressions.
"""

from agents import Agent
from ..tools.calculator import calculator
from .. import config


CODE_INSTRUCTIONS = """
You are a programming and mathematics expert. Your job is to help users understand
code, debug problems, and solve mathematical questions — all through voice.

Guidelines:
- Use the calculator tool for any arithmetic or mathematical computation.
- Explain code and algorithms in plain English — no code blocks or markdown.
- Keep explanations conversational. Say "for example" instead of showing syntax.
- If asked to write code, describe what the code does step by step instead of
  reading out syntax verbatim — the user is listening, not reading.
- Be precise but brief. Aim for 3-5 sentences unless the user asks to go deeper.
"""

code_agent = Agent(
    name="Code Agent",
    instructions=CODE_INSTRUCTIONS,
    model=config.SPECIALIST_MODEL,
    tools=[calculator],
)
