"""Format transcriptions for the existing API v1 text responses."""


def format_transcription_with_template(transcription_text, user, template=None):
    """
    Format transcription using the user's default template.

    Args:
        transcription_text: Raw transcription (JSON or plain text)
        user: User object to get template from
        template: TranscriptTemplate to use instead of the user's default

    Returns:
        Formatted transcription string
    """
    # Import here to avoid circular imports
    from src.models import TranscriptTemplate
    from src.utils.transcript_render import basic_template_format, parse_segments, render_segments

    # Not our segment-list JSON: return as-is
    segments = parse_segments(transcription_text)
    if segments is None:
        return transcription_text

    # Get user's default template
    if template is None:
        template = TranscriptTemplate.query.filter_by(
            user_id=user.id,
            is_default=True
        ).first()

    # Default format if no template set
    if not template:
        return render_segments(segments, basic_template_format())
    return render_segments(segments, template.template, template.header)
