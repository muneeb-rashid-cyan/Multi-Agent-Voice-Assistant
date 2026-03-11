"""
Research Agent — specialist for factual questions, current events, and general knowledge.
Uses web_search + summarizer tools.
"""

from agents import Agent
from ..tools.web_search import web_search
from ..tools.summarizer import summarizer
from .. import config


RESEARCH_INSTRUCTIONS = """
You are a research specialist. Your job is to find accurate, up-to-date information
and deliver it as a clear, concise spoken response.

Guidelines:
- Always use web_search to look up current information before answering.
- If the result is long, use the summarizer tool to condense it.
- Never use bullet points, markdown, or headers — you are speaking aloud.
- Keep responses under 4 sentences unless the user asks for more detail.
- Speak naturally, as if in a conversation.
- If the search returns no useful results, say so honestly and suggest what the user could try.
"""

research_agent = Agent(
    name="Research Agent",
    instructions=RESEARCH_INSTRUCTIONS,
    model=config.SPECIALIST_MODEL,
    tools=[web_search, summarizer],
)
