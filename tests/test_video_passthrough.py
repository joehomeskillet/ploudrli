"""Conversion must not pass video to connectors that preserve original audio."""

from src.services.transcription.base import ConnectorSpecifications
from src.utils.audio_conversion import convert_if_needed
from src.utils.ffprobe import get_codec_info
from tests.test_upload_junk_video import _ffmpeg_video, needs_ffmpeg


@needs_ffmpeg
def test_preserve_original_audio_does_not_bypass_video_extraction(tmp_path):
    from src.app import app

    source = tmp_path / "clip.mp4"
    original = _ffmpeg_video(source, with_audio=True)
    specs = ConnectorSpecifications(preserve_original_audio=True)
    with app.app_context():
        result = convert_if_needed(str(source), delete_original=False, connector_specs=specs)
    assert result.output_path != str(source)
    assert result.mime_type.startswith("audio/")
    assert not get_codec_info(result.output_path)["has_video"]
    assert source.read_bytes() == original


@needs_ffmpeg
def test_historic_video_reprocess_sends_only_audio_without_rewriting_original(tmp_path):
    import time
    from pathlib import Path
    from unittest.mock import patch
    from uuid import uuid4

    from src.app import app, db
    from src.models import Recording, User
    from src.tasks import processing
    from tests.test_worker_transactions import _connector, _response

    source = tmp_path / 'historic.mp4'
    original = _ffmpeg_video(source, with_audio=True)
    with app.app_context():
        name = f'hist_{uuid4().hex[:8]}'
        user = User(username=name, email=f'{name}@local.test', password='x')
        db.session.add(user)
        db.session.flush()
        rec = Recording(user_id=user.id, original_filename=source.name, audio_path=str(source),
                        mime_type='video/mp4', file_size=len(original), title='Historic')
        db.session.add(rec)
        db.session.commit()

        extracted = []

        def transcribe(request):
            path = request.audio_file.name
            extracted.append(path)
            info = get_codec_info(path)
            assert info['has_audio'] and not info['has_video']
            return _response('A historic dictation.')

        try:
            connector = _connector(transcribe)
            connector.specifications = ConnectorSpecifications(preserve_original_audio=True)
            with patch('src.services.transcription.get_connector', return_value=connector), \
                 patch.object(processing, 'chunking_service', None), \
                 patch.object(processing, 'generate_title_task'), \
                 patch.object(processing, 'generate_summary_only_task'):
                processing.transcribe_with_connector(app.app_context(), rec.id, str(source),
                                                     source.name, time.time(), mime_type=rec.mime_type)
            db.session.refresh(rec)
            assert (rec.audio_path, rec.mime_type, rec.file_size) == (str(source), 'video/mp4', len(original))
            assert source.read_bytes() == original
            assert len(extracted) == 1
            assert not Path(extracted[0]).exists()
        finally:
            db.session.rollback()
            db.session.delete(rec)
            db.session.delete(user)
            db.session.commit()
