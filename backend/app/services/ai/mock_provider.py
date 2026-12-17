from app.services.ai.base import AIProvider, ProviderMetadata, SpeechProvider


class MockAIProvider(AIProvider):
    """Deterministic mock AI provider for Phase 1-4 offline/zero-cost development."""

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(provider_name="mock-ai-v1", is_mock=True)

    async def health_check(self) -> bool:
        return True


class MockSpeechProvider(SpeechProvider):
    """Mock speech provider for Phase 1-4 before Sarvam AI wiring."""

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(provider_name="mock-speech-v1", is_mock=True)
