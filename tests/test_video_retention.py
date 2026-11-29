"""
Test suite for the VIDEO_RETENTION feature.

Tests code paths, configuration, and template correctness for video retention.
Does NOT require a running server or real video files - uses static analysis
and mocking where possible.

Run with: python tests/test_video_retention.py
"""

import os
import sys
import json
import unittest
from pathlib import Path

# Find project root
TEST_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(TEST_DIR)
sys.path.insert(0, PROJECT_ROOT)


class TestProcessingPipelineVideoRetention(unittest.TestCase):
    """Test processing.py video retention code paths via static analysis."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(PROJECT_ROOT, 'src/tasks/processing.py'), 'r') as f:
            cls.content = f.read()





    def test_temp_audio_cleanup_after_transcription(self):
        """Temp audio extracted from an historic video is cleaned up after transcription."""
        self.assertIn('is_video and audio_filepath and audio_filepath != filepath', self.content)
        self.assertIn('Cleaned up temp audio extracted from video', self.content)

    def test_audio_filepath_initialized_to_none(self):
        """audio_filepath is initialized to None before the is_video check."""
        # Find the initialization line
        self.assertIn('audio_filepath = None', self.content)


    def test_duration_uses_recording_audio_path(self):
        """Duration logic prefers cached DB values and local probe candidates."""
        self.assertIn('recording.audio_duration_seconds = float(cached_audio_duration)', self.content)
        self.assertIn('duration_probe_candidates = []', self.content)
        self.assertIn('chunking_service.get_audio_duration(candidate_path)', self.content)

    def test_duration_repair_runs_before_the_extract_is_deleted(self):
        """The cache repair probed the extracted audio after removing it (#580)."""
        repair = self.content.index('recording.audio_duration_seconds = float(cached_audio_duration)')
        cleanup = self.content.index('Cleaned up temp audio extracted from video')
        self.assertLess(repair, cleanup)


class TestUploadHandlerVideoRetention(unittest.TestCase):
    """Test the upload handler's video retention code paths: recordings.py
    and the ingestion steps it calls in recording_ingestion.py."""

    @classmethod
    def setUpClass(cls):
        cls.content = ''
        for rel_path in ('src/api/recordings.py', 'src/services/recording_ingestion.py'):
            with open(os.path.join(PROJECT_ROOT, rel_path), 'r') as f:
                cls.content += f.read()


    def test_upload_handler_uses_separate_size_limit_for_audio_only_video(self):
        """Per option-B semantics, the size gate uses the larger video
        cap for ANY video file (by extension) regardless of the
        keep_audio_only flag; the post-extraction guard still rejects
        when the *extracted* audio exceeds the regular limit AND
        chunking is off (chunking-on lets large audio through to the
        chunking pipeline)."""
        # The audio-only-video limit must be read from the SystemSetting,
        # not hardcoded.
        self.assertIn(
            "SystemSetting.get_setting('max_audio_only_video_size_mb'",
            self.content,
        )
        # Effective limit splits purely on file type, not on audio-only mode.
        self.assertIn('if is_likely_video_by_ext:', self.content)
        # And the post-extraction size guard still caps the stored audio
        # against the regular limit, but only when chunking won't handle
        # it (chunking pipeline accepts large audio).
        self.assertIn('regular_limit_mb * 1024 * 1024', self.content)
        self.assertIn('extracted_audio_mb', self.content)
        self.assertIn('chunking_will_handle_large_audio', self.content)

    def test_upload_handler_persists_keep_audio_only_on_recording(self):
        """The recording row still exposes the compatibility flag."""
        self.assertIn('keep_audio_only=effective_audio_only', self.content)


    def test_upload_handler_has_video_from_codec_info(self):
        """Upload handler reads has_video from codec_info probe."""
        self.assertIn("has_video = codec_info.get('has_video', False)", self.content)

    def test_convert_if_needed_still_in_else_branch(self):
        """convert_if_needed still runs for non-video files or when retention is off."""
        self.assertIn('convert_if_needed(', self.content)

    def test_processing_pipeline_still_converts_audio(self):
        """Processing pipeline runs convert_if_needed on extracted audio (the safety net)."""
        proc_content = open(os.path.join(PROJECT_ROOT, 'src/tasks/processing.py')).read()
        # After the video extraction block, convert_if_needed runs on actual_filepath
        self.assertIn('conversion_result = convert_if_needed(\n'
                      '                    filepath=actual_filepath,', proc_content)


class TestAudioConversionNotModified(unittest.TestCase):
    """Verify audio_conversion.py was fully reverted (no video_retention parameter)."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(PROJECT_ROOT, 'src/utils/audio_conversion.py'), 'r') as f:
            cls.content = f.read()

    def test_no_video_retention_parameter(self):
        """convert_if_needed should not have a video_retention parameter."""
        self.assertNotIn('video_retention', self.content)

    def test_no_should_delete_original(self):
        """No should_delete_original variable should exist."""
        self.assertNotIn('should_delete_original', self.content)


class TestSendFileConditional(unittest.TestCase):
    """Test that send_file calls use conditional=True for range request support."""

    def _read_file(self, rel_path):
        with open(os.path.join(PROJECT_ROOT, rel_path), 'r') as f:
            return f.read()

    def test_recordings_streaming_has_conditional(self):
        """Streaming send_file in recordings.py has conditional=True."""
        content = self._read_file('src/api/recordings.py')
        self.assertIn('send_file(delivery.local_path, mimetype=serve_mime, conditional=True)', content)

    def test_recordings_download_has_conditional(self):
        """Download send_file in recordings.py has conditional=True."""
        content = self._read_file('src/api/recordings.py')
        self.assertIn('as_attachment=True,', content)
        self.assertIn('download_name=download_name,', content)
        self.assertIn('mimetype=serve_mime,', content)
        self.assertIn('conditional=True,', content)

class TestFrontendTemplates(unittest.TestCase):
    """Test that frontend templates correctly switch between video and audio."""

    TEMPLATE_FILES = [
        # The recording-detail desktop audio player now lives in
        # desktop-bottom-player.html (persistent bottom bar), pulled
        # out of desktop-right-panel.html during the UX redesign so it
        # spans the full content width below the columns.
        'templates/components/detail/desktop-bottom-player.html',
        'templates/components/detail/audio-player.html',
        'templates/modals/speaker-modal.html',
    ]

    def _read_template(self, rel_path):
        with open(os.path.join(PROJECT_ROOT, rel_path), 'r') as f:
            return f.read()

    def test_all_templates_use_dynamic_component(self):
        """All player templates use <component :is> for video/audio switching."""
        for tmpl in self.TEMPLATE_FILES:
            content = self._read_template(tmpl)
            self.assertIn("<component :is=", content, f"Missing dynamic component in {tmpl}")
            self.assertIn("startsWith('video/')", content, f"Missing video/ check in {tmpl}")
            self.assertIn("</component>", content, f"Missing </component> in {tmpl}")

    def test_no_bare_audio_elements_in_main_players(self):
        """Main player templates should not have bare <audio elements (replaced by component)."""
        for tmpl in self.TEMPLATE_FILES:
            content = self._read_template(tmpl)
            # Count <audio and <component :is occurrences
            audio_count = content.count('<audio ')
            component_count = content.count('<component :is=')

            # Each template should have component :is but no bare <audio for the main player
            self.assertGreater(component_count, 0, f"No <component :is> in {tmpl}")
            # Desktop bottom player and the mobile audio-player both
            # should have 0 bare audio tags (the dynamic component
            # carries video/audio switching).
            if 'desktop-bottom-player' in tmpl or 'audio-player' in tmpl:
                self.assertEqual(audio_count, 0, f"Unexpected bare <audio> in {tmpl}")

    def test_video_element_gets_visible_styling(self):
        """When mime_type is video/, the element should be visible (not hidden).

        desktop-bottom-player.html is a single-row controls bar with no
        room for inline video; video playback there is fullscreen-only,
        so the inline-styling assertion doesn't apply to it.
        """
        for tmpl in self.TEMPLATE_FILES:
            content = self._read_template(tmpl)
            # Should always have a hidden fallback for the audio case
            self.assertIn("'hidden'", content, f"Missing hidden fallback for audio in {tmpl}")
            # Inline video styling only applies to templates that render
            # video inline (not the bottom-bar player).
            if 'desktop-bottom-player' not in tmpl:
                self.assertIn("'w-full rounded-lg", content, f"Missing video styling in {tmpl}")

    def test_the_phone_video_height_is_capped(self):
        """A portrait video at its natural height filled the phone screen."""
        content = self._read_template('templates/components/detail/audio-player.html')
        self.assertIn("'w-full rounded-lg mb-2 cursor-pointer mobile-player-video'", content)
        css = self._read_template('static/css/styles.css')
        rule = css[css.index('.mobile-player-video {'):]
        rule = rule[:rule.index('}')]
        self.assertIn('max-height: max(40vh, 75vw);', rule)
        self.assertIn('object-fit: contain;', rule)

    def test_template_div_balance(self):
        """Verify player-specific templates have balanced div tags."""
        # Only check templates we fully control (not share.html which has pre-existing imbalance)
        balanced_templates = [
            'templates/components/detail/desktop-right-panel.html',
            'templates/components/detail/desktop-bottom-player.html',
            'templates/components/detail/audio-player.html',
            'templates/modals/speaker-modal.html',
        ]
        for tmpl in balanced_templates:
            content = self._read_template(tmpl)
            opens = content.count('<div')
            closes = content.count('</div>')
            self.assertEqual(opens, closes, f"Unbalanced divs in {tmpl}: {opens} opens, {closes} closes")


class TestLocalization(unittest.TestCase):
    """Test that video retention localization keys exist in all locale files."""

    LOCALE_DIR = os.path.join(PROJECT_ROOT, 'static', 'locales')

    def test_video_retained_key_in_all_locales(self):
        """upload.videoRetained key exists in all locale files."""
        locale_files = [f for f in os.listdir(self.LOCALE_DIR) if f.endswith('.json')]
        self.assertGreater(len(locale_files), 0, "No locale files found")

        for locale_file in locale_files:
            filepath = os.path.join(self.LOCALE_DIR, locale_file)
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.assertIn('upload', data, f"No 'upload' section in {locale_file}")
            self.assertIn('videoRetained', data['upload'],
                         f"Missing 'videoRetained' key in upload section of {locale_file}")
            self.assertIsInstance(data['upload']['videoRetained'], str,
                               f"'videoRetained' should be a string in {locale_file}")
            self.assertGreater(len(data['upload']['videoRetained']), 0,
                             f"'videoRetained' is empty in {locale_file}")

    def test_locale_files_are_valid_json(self):
        """All locale files are valid JSON."""
        locale_files = [f for f in os.listdir(self.LOCALE_DIR) if f.endswith('.json')]
        for locale_file in locale_files:
            filepath = os.path.join(self.LOCALE_DIR, locale_file)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    json.load(f)
            except json.JSONDecodeError as e:
                self.fail(f"Invalid JSON in {locale_file}: {e}")


class TestTranscriptionConversion(unittest.TestCase):
    def test_convert_if_needed_always_runs_on_transcription_audio(self):
        """Processing pipeline always runs convert_if_needed on audio before transcription."""
        content = (Path(PROJECT_ROOT) / 'src/tasks/processing.py').read_text()
        # Conversion runs after historic-video audio extraction.
        video_block_pos = content.find('if is_video:')
        convert_pos = content.find('convert_if_needed(\n                    filepath=actual_filepath,')
        self.assertGreater(convert_pos, video_block_pos,
                          "convert_if_needed must run after video extraction block")


class TestVideoMimeHelper(unittest.TestCase):
    """Behavioural tests for the shared video_mime_for_path helper.

    Pins the actual bug: a .webm with video must resolve to video/webm even
    though src/app.py registers .webm as audio/webm for in-app audio
    recordings (which makes mimetypes.guess_type return audio/webm).
    """

    @classmethod
    def setUpClass(cls):
        # Import app first so its mimetypes.add_type('audio/webm', '.webm')
        # registration is in effect — the exact condition that caused the bug.
        import src.app  # noqa: F401
        from src.utils.mime import video_mime_for_path
        cls.video_mime_for_path = staticmethod(video_mime_for_path)

    def test_webm_with_video_resolves_to_video_webm(self):
        # This is the regression: guess_type would say audio/webm here.
        import mimetypes
        self.assertEqual(mimetypes.guess_type('x.webm')[0], 'audio/webm')
        self.assertEqual(self.video_mime_for_path('/data/uploads/x.webm'), 'video/webm')

    def test_mp4_resolves_to_video_mp4(self):
        self.assertEqual(self.video_mime_for_path('/data/uploads/clip.mp4'), 'video/mp4')

    def test_known_video_containers(self):
        cases = {
            '/a/b.mkv': 'video/x-matroska',
            '/a/b.mov': 'video/quicktime',
            '/a/b.m4v': 'video/x-m4v',
            '/a/b.ts': 'video/mp2t',
        }
        for path, expected in cases.items():
            self.assertEqual(self.video_mime_for_path(path), expected, path)

    def test_unknown_extension_defaults_to_video_mp4(self):
        self.assertEqual(self.video_mime_for_path('/a/b.weirdext'), 'video/mp4')


class TestProbeDrivenMime(unittest.TestCase):
    """The probe-driven mapper: ffprobe format_name + has_video -> MIME.

    This is the real architectural fix — derive the MIME from the file's
    actual container/streams instead of guessing from the extension.
    """

    @classmethod
    def setUpClass(cls):
        from src.utils.mime import _mime_from_format
        cls.f = staticmethod(_mime_from_format)

    def test_webm_container_audio_vs_video(self):
        # Same container, decided by has_video — the exact bug case.
        self.assertEqual(self.f('matroska,webm', True, '/x.webm'), 'video/webm')
        self.assertEqual(self.f('matroska,webm', False, '/x.webm'), 'audio/webm')

    def test_matroska_vs_webm_by_extension(self):
        self.assertEqual(self.f('matroska,webm', True, '/x.mkv'), 'video/x-matroska')

    def test_mp4_family(self):
        self.assertEqual(self.f('mov,mp4,m4a,3gp,3g2,mj2', True, '/x.mp4'), 'video/mp4')
        self.assertEqual(self.f('mov,mp4,m4a,3gp,3g2,mj2', False, '/x.m4a'), 'audio/mp4')

    def test_audio_only_containers(self):
        self.assertEqual(self.f('mp3', False, '/x.mp3'), 'audio/mpeg')
        self.assertEqual(self.f('flac', False, '/x.flac'), 'audio/flac')
        self.assertEqual(self.f('wav', False, '/x.wav'), 'audio/wav')
        self.assertEqual(self.f('ogg', False, '/x.ogg'), 'audio/ogg')

    def test_video_only_containers(self):
        self.assertEqual(self.f('avi', True, '/x.avi'), 'video/x-msvideo')
        self.assertEqual(self.f('flv', True, '/x.flv'), 'video/x-flv')
        self.assertEqual(self.f('mpegts', True, '/x.ts'), 'video/mp2t')

    def test_asf_audio_vs_video(self):
        self.assertEqual(self.f('asf', True, '/x.wmv'), 'video/x-ms-wmv')
        self.assertEqual(self.f('asf', False, '/x.wma'), 'audio/x-ms-wma')

    def test_unknown_container_returns_none(self):
        self.assertIsNone(self.f('some_weird_format', False, '/x.bin'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
