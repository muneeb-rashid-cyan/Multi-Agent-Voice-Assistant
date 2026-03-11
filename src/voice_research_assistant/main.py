"""
Entry point — push-to-talk voice research assistant.

Run:
    python -m src.voice_research_assistant.main

Controls:
    Press ENTER  → start recording
    Press ENTER  → stop recording and send to agent
    Ctrl+C       → quit
"""

import asyncio
import numpy as np
from agents import set_tracing_disabled

from agents.voice import VoicePipeline, VoicePipelineConfig, AudioInput
from agents.voice import STTModelSettings, TTSModelSettings
from agents import InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered

from .agents.general_agent import general_agent
from .workflow.session_workflow import SessionVoiceWorkflow
from .session.memory import get_session
from .audio.recorder import record_push_to_talk
from .audio.player import audio_player
from . import config


def build_pipeline(session) -> VoicePipeline:
    """Wire up the VoicePipeline with our custom workflow and TTS settings."""
    workflow = SessionVoiceWorkflow(agent=general_agent, session=session)

    return VoicePipeline(
        workflow=workflow,
        config=VoicePipelineConfig(
            tts_settings=TTSModelSettings(voice=config.TTS_VOICE),
            stt_settings=STTModelSettings(language="en"),
        ),
    )


async def run_turn(pipeline: VoicePipeline, audio: np.ndarray) -> None:
    """
    Send one recorded audio turn through the pipeline and play the response.
    Handles guardrail tripwires gracefully with spoken fallback messages.
    """
    audio_input = AudioInput(buffer=audio, frame_rate=config.SAMPLE_RATE)

    try:
        result = await pipeline.run(audio_input)

        print("[assistant] ", end="", flush=True)
        with audio_player() as play:
            async for event in result.stream():
                if event.type == "voice_stream_event_audio":
                    play(event.data)
                elif event.type == "voice_stream_event_lifecycle":
                    if event.event == "turn_started":
                        print("speaking...", flush=True)

    except InputGuardrailTripwireTriggered as exc:
        msg = _guardrail_message(exc, input_side=True)
        print(f"[guardrail] Input blocked: {msg}")
        await _speak_fallback(pipeline, msg)

    except OutputGuardrailTripwireTriggered as exc:
        msg = _guardrail_message(exc, input_side=False)
        print(f"[guardrail] Output blocked: {msg}")
        await _speak_fallback(pipeline, msg)


def _guardrail_message(exc: Exception, input_side: bool) -> str:
    if input_side:
        return (
            "I could not process that request. "
            "Please try rephrasing or asking something else."
        )
    return (
        "My response was flagged by a safety check. "
        "Please try a more specific question."
    )


async def _speak_fallback(pipeline: VoicePipeline, message: str) -> None:
    """Speak a plain fallback string through TTS without going through the agent."""
    # Use a minimal agent run just for TTS — avoids circular guardrail triggers
    from agents import Agent, Runner
    tts_agent = Agent(
        name="Fallback",
        instructions="Repeat the user's message exactly as given.",
        model="gpt-4o-mini",
    )
    result = Runner.run_streamed(starting_agent=tts_agent, input=message)
    audio_input_result = await pipeline.run(
        AudioInput(buffer=np.zeros(config.SAMPLE_RATE // 4, dtype=np.int16))
    )
    # Simple fallback: just print the message (TTS re-run would require extra cost)
    print(f"[fallback message] {message}")


async def main() -> None:
    set_tracing_disabled(True)  # avoids 400 error from audio base64 in trace payloads
    print("=" * 55)
    print("  Voice Research Assistant")
    print("  Powered by OpenAI Agents SDK")
    print("=" * 55)
    print(f"  Session : {config.SESSION_ID}")
    print(f"  Memory  : {config.DB_PATH}")
    print(f"  Voice   : {config.TTS_VOICE}")
    print("=" * 55)
    print("\nAgents ready: General → Research | Code\n")

    session = get_session()
    pipeline = build_pipeline(session)

    try:
        while True:
            print("\n" + "-" * 40)
            audio = record_push_to_talk()
            duration_s = len(audio) / config.SAMPLE_RATE
            print(f"[recorded {duration_s:.1f}s] Processing...")
            await run_turn(pipeline, audio)

    except KeyboardInterrupt:
        print("\n\nGoodbye!")


if __name__ == "__main__":
    asyncio.run(main())
