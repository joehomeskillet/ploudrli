"""Upstream voice-embedding writers stay inert.

Voice embeddings of diarized speakers (patients included) are never stored
without the user's own consent; that path is voice_consent.enrol. Existing
rows and files are not touched.
"""


def diarized_embeddings_to_store(embeddings):
    """What the diarized ASR run may keep in recording.speaker_embeddings: nothing."""
    return None
