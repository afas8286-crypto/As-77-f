class AudioEngine:
    """Contract for a future consent-based streaming voice processor.

    A production adapter must specify codec, sample rate, channel count, bounded
    chunk size, cancellation, backpressure, latency metrics and secure transport.
    No voice model or live-call integration is bundled in this starter.
    """
    async def transform_chunk(self, pcm: bytes, sample_rate: int) -> bytes:
        raise NotImplementedError("No audio model is configured")
