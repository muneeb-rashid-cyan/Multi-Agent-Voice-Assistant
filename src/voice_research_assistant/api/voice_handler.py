"""
Web API voice handler.

Flow per request:
  1. Receive audio blob from browser
  2. Transcribe with Whisper (gpt-4o-transcribe)
  3. Run through agent pipeline with SQLiteSession memory
  4. Convert response text to speech (tts-1-hd, nova)
  5. Return JSON: { transcript, agent_name, response_text, audio_base64 }
"""

import base64
import io
from openai import AsyncOpenAI
from agents import Runner
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX

from ..agents.general_agent import general_agent
from ..session.memory import get_session
from .. import config

_client = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI()
    return _client


async def transcribe_audio(audio_bytes: bytes, filename: str = "audio.webm") -> str:
    """Send raw audio bytes to Whisper and return the transcription text."""
    client = _get_client()
    audio_file = io.BytesIO(audio_bytes)
    audio_file.name = filename

    transcript = await client.audio.transcriptions.create(
        model="gpt-4o-transcribe",
        file=audio_file,
        language="en",
    )
    return transcript.text.strip()


async def run_agent(transcription: str, session_id: str) -> dict:
    """
    Run the agent pipeline and return the final text response + agent name.
    """
    session = get_session(session_id=session_id)

    result = await Runner.run(
        starting_agent=general_agent,
        input=transcription,
        session=session,
    )

    # Determine which agent produced the final response
    agent_name = "General Agent"
    if hasattr(result, "last_agent") and result.last_agent:
        agent_name = result.last_agent.name

    response_text = str(result.final_output) if result.final_output else ""
    return {"response_text": response_text, "agent_name": agent_name}


async def synthesize_speech(text: str) -> bytes:
    """Convert text to speech using OpenAI TTS and return raw audio bytes (mp3)."""
    client = _get_client()
    response = await client.audio.speech.create(
        model="tts-1-hd",
        voice=config.TTS_VOICE,
        input=text,
        response_format="mp3",
    )
    return response.content


async def process_voice_request(audio_bytes: bytes, session_id: str, filename: str) -> dict:
    """
    Full pipeline: audio bytes → transcript → agent → TTS → response dict.

    Returns:
        {
            "transcript":    str,   # what the user said
            "response_text": str,   # what the agent replied
            "agent_name":    str,   # which agent handled it
            "audio_base64":  str,   # mp3 audio encoded as base64
        }
    """
    # Step 1: Speech to text
    transcript = await transcribe_audio(audio_bytes, filename)
    if not transcript:
        return {
            "transcript": "",
            "response_text": "I could not understand the audio. Please try again.",
            "agent_name": "System",
            "audio_base64": "",
        }

    # Step 2: Agent pipeline
    agent_result = await run_agent(transcript, session_id)

    # Step 3: Text to speech
    audio_bytes_response = await synthesize_speech(agent_result["response_text"])
    audio_b64 = base64.b64encode(audio_bytes_response).decode("utf-8")

    return {
        "transcript": transcript,
        "response_text": agent_result["response_text"],
        "agent_name": agent_result["agent_name"],
        "audio_base64": audio_b64,
    }
