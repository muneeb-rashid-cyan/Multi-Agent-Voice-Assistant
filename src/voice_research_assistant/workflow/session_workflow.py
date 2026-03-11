"""
Custom VoiceWorkflowBase subclass that integrates SQLiteSession with VoicePipeline.

Why not SingleAgentVoiceWorkflow?
    The built-in SingleAgentVoiceWorkflow does not accept a session parameter.
    To persist conversation memory across turns and across program restarts,
    we subclass VoiceWorkflowBase and call Runner.run_streamed() ourselves,
    passing the SQLiteSession directly.
"""

from typing import AsyncIterator
from agents import Agent, Runner, SQLiteSession
from agents.voice import VoiceWorkflowBase, VoiceWorkflowHelper


class SessionVoiceWorkflow(VoiceWorkflowBase):
    """
    A voice workflow that maintains conversation memory via SQLiteSession.

    Each call to run() feeds the full conversation history to the agent,
    so follow-up questions work naturally across turns and restarts.
    """

    def __init__(self, agent: Agent, session: SQLiteSession) -> None:
        self._agent = agent
        self._session = session

    async def run(self, transcription: str) -> AsyncIterator[str]:
        """
        Execute the agent pipeline for the given transcription.
        Yields text delta strings that VoicePipeline converts to audio.

        Args:
            transcription: The STT output from the user's voice input.
        """
        print(f"\n[you] {transcription}")

        result = Runner.run_streamed(
            starting_agent=self._agent,
            input=transcription,
            session=self._session,
        )

        async for text in VoiceWorkflowHelper.stream_text_from(result):
            yield text
