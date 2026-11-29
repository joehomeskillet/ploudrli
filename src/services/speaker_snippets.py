"""
Speaker Snippets Service.

No per-person snippet is created or offered: transcript turns stay
anonymous. Stored snippets from earlier releases can still be read and
cleaned up, and a re-save drops the recording's stale ones.
"""

from src.database import db
from src.models import SpeakerSnippet, Recording


def create_speaker_snippets(recording_id, speaker_map):
    """
    Keep no per-person snippet; turns stay anonymous.

    Called after a user saves speaker identifications in a recording. Nothing
    is created: the recording's stale snippets are dropped, as a re-save
    would, and 0 is returned. The recording, its audio and its transcript
    turns are left untouched.

    Args:
        recording_id: ID of the recording
        speaker_map: Dict mapping SPEAKER_XX to speaker info (unused)

    Returns:
        int: Number of snippets created (always 0)
    """
    if SpeakerSnippet.query.filter_by(recording_id=recording_id).delete():
        db.session.commit()
    return 0


def get_speaker_snippets(speaker_id, limit=3):
    """
    Offer no audio excerpt of a named person.

    Args:
        speaker_id: ID of the speaker
        limit: Maximum number of snippets to return (unused)

    Returns:
        list: Always empty
    """
    return []


def get_snippets_by_recording(recording_id, speaker_id):
    """
    Get all snippets for a specific speaker in a specific recording.

    Args:
        recording_id: ID of the recording
        speaker_id: ID of the speaker

    Returns:
        list: List of snippet dictionaries
    """
    snippets = SpeakerSnippet.query.filter_by(
        recording_id=recording_id,
        speaker_id=speaker_id
    ).order_by(SpeakerSnippet.segment_index).all()

    return [snippet.to_dict() for snippet in snippets]


def cleanup_old_snippets(speaker_id, keep=10):
    """
    Clean up old snippets for a speaker, keeping only the most recent ones.

    Args:
        speaker_id: ID of the speaker
        keep: Number of snippets to keep (default 10)

    Returns:
        int: Number of snippets deleted
    """
    # Get all snippets for this speaker, ordered by creation date
    all_snippets = SpeakerSnippet.query.filter_by(speaker_id=speaker_id)\
        .order_by(SpeakerSnippet.created_at.desc()).all()

    if len(all_snippets) <= keep:
        return 0

    # Delete old snippets beyond the keep limit
    snippets_to_delete = all_snippets[keep:]
    deleted_count = 0

    for snippet in snippets_to_delete:
        db.session.delete(snippet)
        deleted_count += 1

    if deleted_count > 0:
        db.session.commit()

    return deleted_count


def delete_snippets_for_recording(recording_id):
    """
    Delete all snippets associated with a recording.

    This is typically called when a recording is deleted or reprocessed.

    Args:
        recording_id: ID of the recording

    Returns:
        int: Number of snippets deleted
    """
    deleted_count = SpeakerSnippet.query.filter_by(recording_id=recording_id).delete()
    db.session.commit()
    return deleted_count


def get_speaker_recordings_with_snippets(speaker_id):
    """
    Get a list of recordings that have snippets for this speaker.

    Args:
        speaker_id: ID of the speaker

    Returns:
        list: List of recording dictionaries with snippet counts
              [{'id': 123, 'title': '...', 'snippet_count': 3, 'date': '...'}, ...]
    """
    # Get distinct recordings with snippet counts
    from sqlalchemy import func

    recordings_with_counts = db.session.query(
        Recording.id,
        Recording.title,
        Recording.created_at,
        func.count(SpeakerSnippet.id).label('snippet_count')
    ).join(
        SpeakerSnippet,
        Recording.id == SpeakerSnippet.recording_id
    ).filter(
        SpeakerSnippet.speaker_id == speaker_id
    ).group_by(
        Recording.id
    ).order_by(
        Recording.created_at.desc()
    ).all()

    return [{
        'id': r.id,
        'title': r.title,
        'snippet_count': r.snippet_count,
        'created_at': r.created_at.isoformat() if r.created_at else None
    } for r in recordings_with_counts]
