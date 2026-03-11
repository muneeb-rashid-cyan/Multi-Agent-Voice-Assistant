"""
Summarizer tool — condenses long text to a specified number of sentences.
Uses gpt-4o-mini to keep costs low for this utility task.
"""

from openai import AsyncOpenAI
from agents import function_tool


@function_tool
async def summarizer(text: str, sentences: int = 3) -> str:
    """
    Condense a long piece of text into a concise spoken summary.

    Args:
        text: The text to summarize.
        sentences: Target number of sentences for the summary (default 3).

    Returns:
        A concise summary suitable for voice output — no bullet points or markdown.
    """
    if len(text.strip()) < 100:
        return text.strip()

    prompt = (
        f"Summarize the following text in exactly {sentences} sentences. "
        "Write it as natural spoken language — no bullet points, no markdown, "
        "no headers. It will be read aloud.\n\n"
        f"{text}"
    )

    client = AsyncOpenAI()  # initialized here so OPENAI_API_KEY is already loaded
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=300,
    )

    return response.choices[0].message.content.strip()
