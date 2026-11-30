"""
Integration test for database migrations against a real database engine.

Runs initialize_database() and verifies that all tables and critical columns
are created successfully. Works with both SQLite (default, for local runs)
and PostgreSQL (when TEST_DATABASE_URI env var is set).

IMPORTANT: This test uses TEST_DATABASE_URI (not SQLALCHEMY_DATABASE_URI) to
avoid accidentally connecting to and destroying a real application database.

Usage:
    # Local (SQLite in-memory, safe):
    python tests/test_postgres_migrations.py

    # Against PostgreSQL (CI or explicit testing):
    TEST_DATABASE_URI=postgresql://user:pass@localhost:5432/testdb \
        python tests/test_postgres_migrations.py
"""

import os
import sys
import unittest

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask
from src.database import db
# Importing models registers them with SQLAlchemy so create_all() builds all tables
import src.models  # noqa: F401
from src.init_db import initialize_database


def create_test_app():
    """Create a minimal Flask app for testing database operations.

    Uses TEST_DATABASE_URI env var (NOT SQLALCHEMY_DATABASE_URI) to prevent
    accidental connection to production/dev databases.
    """
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'TEST_DATABASE_URI', 'sqlite://'  # in-memory SQLite by default
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['TESTING'] = True
    db.init_app(app)
    return app


class TestDatabaseMigrations(unittest.TestCase):
    """Test that initialize_database() runs cleanly against the configured DB engine."""

    @classmethod
    def setUpClass(cls):
        # One test file at a time in this database: the suite runs in
        # parallel in CI, and other migration tests empty it too.
        import fcntl
        import tempfile
        cls._lock = open(os.path.join(tempfile.gettempdir(), "speakr-test-postgres.lock"), "w")
        fcntl.flock(cls._lock, fcntl.LOCK_EX)
        cls.app = create_test_app()
        with cls.app.app_context():
            initialize_database(cls.app)

    @classmethod
    def tearDownClass(cls):
        try:
            cls._drop_tables()
        finally:
            cls._lock.close()

    @classmethod
    def _drop_tables(cls):
        with cls.app.app_context():
            # Use raw DROP to avoid circular FK dependency errors in SQLAlchemy's
            # drop_all() (user <-> naming_template have mutual foreign keys)
            from sqlalchemy import inspect, text
            tables = inspect(db.engine).get_table_names()
            with db.engine.connect() as conn:
                if db.engine.name == 'postgresql':
                    for table in tables:
                        conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
                else:
                    conn.execute(text('PRAGMA foreign_keys = OFF'))
                    for table in tables:
                        conn.execute(text(f'DROP TABLE IF EXISTS "{table}"'))
                    conn.execute(text('PRAGMA foreign_keys = ON'))
                conn.commit()

    def _get_table_names(self):
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        return inspector.get_table_names()

    def _get_column_names(self, table):
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        return [col['name'] for col in inspector.get_columns(table)]

    def test_core_tables_exist(self):
        """Verify that all core tables were created."""
        with self.app.app_context():
            tables = self._get_table_names()
            expected_tables = [
                'user', 'recording', 'transcript_chunk', 'tag',
                'folder', 'system_setting',
                'speaker', 'processing_job', 'group', 'group_membership',
            ]
            for table in expected_tables:
                self.assertIn(table, tables, f"Missing table: {table}")

    def test_user_migration_columns(self):
        """Verify columns added by migrations exist on the user table."""
        with self.app.app_context():
            columns = self._get_column_names('user')
            expected = [
                'id', 'username', 'email', 'password',
                'transcription_language', 'output_language', 'ui_language',
                'summary_prompt', 'name', 'job_title',
                'company', 'diarize', 'sso_provider', 'sso_subject',
                'monthly_token_budget',
                'monthly_transcription_budget', 'email_verified',
                'auto_speaker_labelling', 'auto_summarization',
            ]
            for col in expected:
                self.assertIn(col, columns, f"Missing user column: {col}")

    def test_recording_migration_columns(self):
        """Verify columns added by migrations exist on the recording table."""
        with self.app.app_context():
            columns = self._get_column_names('recording')
            expected = [
                'id', 'is_inbox', 'is_highlighted', 'mime_type',
                'audio_duration_seconds', 'completed_at', 'processing_time_seconds', 'error_message',
                'folder_id', 'audio_deleted_at', 'deletion_exempt',
                'speaker_embeddings',
            ]
            for col in expected:
                self.assertIn(col, columns, f"Missing recording column: {col}")

    def test_tag_migration_columns(self):
        """Verify columns added by migrations exist on the tag table."""
        with self.app.app_context():
            columns = self._get_column_names('tag')
            expected = [
                'id', 'protect_from_deletion', 'group_id',
                'retention_days',
                'naming_template_id', 'export_template_id',
            ]
            for col in expected:
                self.assertIn(col, columns, f"Missing tag column: {col}")

    def test_system_settings_initialized(self):
        """Verify that default system settings were created."""
        with self.app.app_context():
            from src.models import SystemSetting
            expected_keys = [
                'transcript_length_limit', 'max_file_size_mb',
                'asr_timeout_seconds', 'disable_auto_summarization',
                'enable_folders',
            ]
            for key in expected_keys:
                setting = SystemSetting.query.filter_by(key=key).first()
                self.assertIsNotNone(setting, f"Missing system setting: {key}")

    def test_env_backed_settings_have_no_value(self):
        """Settings that fall back to .env are created without a value, so
        the .env value applies until an admin saves one (#567)."""
        with self.app.app_context():
            from src.models import SystemSetting
            from src.utils.system_settings import ENV_BACKED_SETTINGS
            for key in ENV_BACKED_SETTINGS:
                setting = SystemSetting.query.filter_by(key=key).first()
                self.assertIsNotNone(setting, f"Missing system setting: {key}")
                self.assertIsNone(setting.value, f"{key} copied a value at startup")

    def test_engine_type_matches_expectation(self):
        """Sanity check: confirm we're testing against the expected engine."""
        with self.app.app_context():
            uri = self.app.config['SQLALCHEMY_DATABASE_URI']
            engine_name = db.engine.name
            if uri.startswith('postgresql'):
                self.assertEqual(engine_name, 'postgresql')
            else:
                self.assertEqual(engine_name, 'sqlite')

    def test_existing_database_boots_again_without_loss(self):
        """A restart on an existing database keeps every table, column and row."""
        from sqlalchemy import inspect
        from src.models import User
        with self.app.app_context():
            user = User(username='sa48-existing', email='sa48-existing@example.invalid')
            db.session.add(user)
            db.session.commit()
            user_id = user.id
            before = {t: set(self._get_column_names(t)) for t in self._get_table_names()}
            db.session.remove()

            initialize_database(self.app)

            inspect(db.engine).clear_cache()
            after = {t: set(self._get_column_names(t)) for t in self._get_table_names()}
            for table, columns in before.items():
                self.assertIn(table, after, f"Table lost on restart: {table}")
                self.assertLessEqual(columns, after[table], f"Columns lost in {table}")
            kept = db.session.get(User, user_id)
            self.assertIsNotNone(kept)
            self.assertEqual(kept.email, 'sa48-existing@example.invalid')
            db.session.delete(kept)
            db.session.commit()


class TestRuntimeDatabaseRequirement(unittest.TestCase):
    """The app refuses to start on anything but PostgreSQL (SA-48)."""

    def _require(self, environ):
        from src.config.app_config import require_runtime_database_uri
        return require_runtime_database_uri(environ)

    def test_postgresql_is_accepted(self):
        uri = 'postgresql://ploudrli:synthetic@db:5432/ploudrli'
        self.assertEqual(self._require({'SQLALCHEMY_DATABASE_URI': uri}), uri)
        driver_uri = 'postgresql+psycopg2://ploudrli:synthetic@db/ploudrli'
        self.assertEqual(self._require({'SQLALCHEMY_DATABASE_URI': driver_uri}), driver_uri)

    def test_missing_uri_fails_clearly(self):
        for environ in ({}, {'SQLALCHEMY_DATABASE_URI': '  '}):
            with self.assertRaises(RuntimeError) as raised:
                self._require(environ)
            self.assertIn('SQLALCHEMY_DATABASE_URI is not set', str(raised.exception))
            self.assertIn('requires PostgreSQL', str(raised.exception))

    def test_sqlite_runtime_fails_clearly(self):
        with self.assertRaises(RuntimeError) as raised:
            self._require({'SQLALCHEMY_DATABASE_URI': 'sqlite:////data/instance/transcriptions.db'})
        message = str(raised.exception)
        self.assertIn("'sqlite' backend", message)
        self.assertIn('requires PostgreSQL at runtime', message)

    def test_sqlite_only_for_an_isolated_test_database(self):
        uri = 'sqlite:////tmp/isolated-test.db'
        self.assertEqual(
            self._require({'SQLALCHEMY_DATABASE_URI': uri, 'PLOUDRLI_TEST_SQLITE': '1'}), uri)
        for flag in ('0', 'true', ''):
            with self.assertRaises(RuntimeError):
                self._require({'SQLALCHEMY_DATABASE_URI': uri, 'PLOUDRLI_TEST_SQLITE': flag})

    def test_test_flag_does_not_admit_other_backends(self):
        with self.assertRaises(RuntimeError) as raised:
            self._require({'SQLALCHEMY_DATABASE_URI': 'mysql://u:secret-pw@h/d',
                           'PLOUDRLI_TEST_SQLITE': '1'})
        self.assertIn("'mysql' backend", str(raised.exception))
        self.assertNotIn('secret-pw', str(raised.exception))

    def test_invalid_url_fails_without_echoing_it(self):
        with self.assertRaises(RuntimeError) as raised:
            self._require({'SQLALCHEMY_DATABASE_URI': 'not a url secret-pw'})
        self.assertIn('not a valid database URL', str(raised.exception))
        self.assertNotIn('secret-pw', str(raised.exception))

    def test_app_start_without_postgresql_stops_with_the_reason(self):
        import subprocess
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
        env = {k: v for k, v in os.environ.items()
               if k not in ('SQLALCHEMY_DATABASE_URI', 'PLOUDRLI_TEST_SQLITE')}
        env.update(PYTHON_DOTENV_DISABLED='1', SPEAKR_SKIP_BACKGROUND_TASKS='true')
        run = subprocess.run([sys.executable, '-c', 'import src.app'], cwd=root, env=env,
                             capture_output=True, text=True, timeout=120)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('SQLALCHEMY_DATABASE_URI is not set', run.stderr)


if __name__ == '__main__':
    unittest.main()
