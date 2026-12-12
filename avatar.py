class AvatarEngine:
    """Contract for transforming only the consenting user's own video frames.

    A production adapter must preserve frame timestamps, bound memory use,
    handle dropped frames, and clearly label synthetic output where appropriate.
    No video model or live-call integration is bundled in this starter.
    """
    async def transform_frame(self, frame: bytes) -> bytes:
        raise NotImplementedError("No avatar model is configured")
