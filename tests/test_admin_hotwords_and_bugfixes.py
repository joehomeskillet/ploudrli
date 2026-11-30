#!/usr/bin/env python3
"""
Tests for recent bug fixes and improvements.

Validates:
1. Admin default hotwords (SystemSetting fallback in processing)
2. User default transcription language in config endpoint (#250)

Run with: docker exec speakr-dev python /app/tests/test_recent_fixes.py
"""

import os
import sys
import secrets
from pathlib import Path
from unittest.mock import patch, MagicMock, PropertyMock

sys.path.insert(0, str(Path(__file__).parent.parent))

# Test results tracking
PASSED = 0
FAILED = 0
ERRORS = []


def run_test(name, func):
    global PASSED, FAILED, ERRORS
    try:
        func()
        print(f"  ✓ {name}")
        PASSED += 1
    except AssertionError as e:
        print(f"  ✗ {name}: {e}")
        FAILED += 1
        ERRORS.append((name, str(e)))
        if "pytest" in sys.modules:
            raise
    except Exception as e:
        print(f"  ✗ {name}: EXCEPTION - {e}")
        FAILED += 1
        ERRORS.append((name, f"Exception: {e}"))
        if "pytest" in sys.modules:
            raise


# =============================================================================
# TEST SECTION 1: Admin Default Hotwords
# =============================================================================

def test_admin_default_hotwords():
    """Test admin_default_hotwords SystemSetting behavior."""
    print("\n=== Testing Admin Default Hotwords ===")

    from src.app import app, db
    from src.models import SystemSetting

    def t1():
        """SystemSetting can store and retrieve admin_default_hotwords."""
        with app.app_context():
            # Set the value
            SystemSetting.set_setting('admin_default_hotwords', 'TestWord, AnotherWord')
            # Retrieve it
            value = SystemSetting.get_setting('admin_default_hotwords', '')
            assert value == 'TestWord, AnotherWord', f"Expected 'TestWord, AnotherWord', got '{value}'"
            # Clean up
            SystemSetting.set_setting('admin_default_hotwords', '')
    run_test("admin_default_hotwords can be stored and retrieved", t1)

    def t2():
        """Empty admin_default_hotwords returns empty string."""
        with app.app_context():
            SystemSetting.set_setting('admin_default_hotwords', '')
            value = SystemSetting.get_setting('admin_default_hotwords', '')
            assert value == '', f"Expected empty string, got '{value}'"
    run_test("Empty admin_default_hotwords returns empty string", t2)

    def t3():
        """Admin hotwords only apply when user hotwords are empty (priority chain)."""
        # Assert the REAL pure helper extracted from src/tasks/processing.py
        # rather than an inline copy of its logic.
        from src.tasks.processing import resolve_hotwords

        # Case 1: explicit user hotwords win, admin default ignored.
        assert resolve_hotwords('UserWord1, UserWord2', 'AdminWord1, AdminWord2') == 'UserWord1, UserWord2', \
            "User hotwords should take priority"

        # Case 2: no user hotwords -> admin default used as fallback.
        assert resolve_hotwords('', 'AdminWord1, AdminWord2') == 'AdminWord1, AdminWord2', \
            "Admin hotwords should be used as fallback"

        # Case 3: no user hotwords AND no admin default -> stays falsy.
        assert resolve_hotwords('', '') == '', "Should remain empty when no hotwords at any level"

        # Edge: None inputs preserve the original falsy value (no crash).
        assert resolve_hotwords(None, '') is None
        assert resolve_hotwords(None, 'AdminWord') == 'AdminWord'
    run_test("Hotword priority chain: user > admin > none", t3)

    def t4():
        """End-to-end SystemSetting round-trip feeding the real helper."""
        from src.tasks.processing import resolve_hotwords
        with app.app_context():
            SystemSetting.set_setting('admin_default_hotwords', 'AdminWord1, AdminWord2')
            admin_default = SystemSetting.get_setting('admin_default_hotwords', '')
            assert resolve_hotwords('', admin_default) == 'AdminWord1, AdminWord2'
            assert resolve_hotwords('UserWord', admin_default) == 'UserWord'
            # Clean up
            SystemSetting.set_setting('admin_default_hotwords', '')
            empty_default = SystemSetting.get_setting('admin_default_hotwords', '')
            assert resolve_hotwords('', empty_default) == ''
    run_test("Hotword resolution via SystemSetting round-trip", t4)


# =============================================================================
# TEST SECTION 4: User Default Transcription Language (#250)
# =============================================================================

def test_user_transcription_language():
    """Test user transcription language in config endpoint."""
    print("\n=== Testing User Default Transcription Language (#250) ===")

    from src.app import app, db
    from src.models import User

    def t1():
        """Config endpoint returns user_transcription_language for authenticated user."""
        with app.app_context():
            # Find or create a test user with a transcription language set
            user = User.query.filter_by(username="lang_test_user").first()
            created = False
            if not user:
                user = User(username="lang_test_user", email="lang_test@local.test")
                user.password_hash = "unused"
                db.session.add(user)
                db.session.commit()
                created = True

            # Set transcription language
            user.transcription_language = 'fr'
            db.session.commit()

            try:
                client = app.test_client()

                # Simulate logged-in user
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(user.id)

                response = client.get('/api/config')
                assert response.status_code == 200, f"Expected 200, got {response.status_code}"

                data = response.get_json()
                assert 'user_transcription_language' in data, f"Missing user_transcription_language in config: {list(data.keys())}"
                assert data['user_transcription_language'] == 'fr', f"Expected 'fr', got '{data['user_transcription_language']}'"
            finally:
                user.transcription_language = ''
                db.session.commit()
                if created:
                    db.session.delete(user)
                    db.session.commit()
    run_test("Config endpoint includes user_transcription_language", t1)

    def t2():
        """Config endpoint returns empty string for user without language set."""
        with app.app_context():
            user = User.query.filter_by(username="lang_test_user2").first()
            created = False
            if not user:
                user = User(username="lang_test_user2", email="lang_test2@local.test")
                user.password_hash = "unused"
                db.session.add(user)
                db.session.commit()
                created = True

            # Ensure no language set
            user.transcription_language = ''
            db.session.commit()

            try:
                client = app.test_client()
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(user.id)

                response = client.get('/api/config')
                data = response.get_json()
                # Should be empty string (falsy) since user has no language set
                assert data.get('user_transcription_language', '') == '' or data.get('user_transcription_language') is None
            finally:
                if created:
                    db.session.delete(user)
                    db.session.commit()
    run_test("Config returns empty language for user without preference", t2)

    def t3():
        """Config endpoint refuses unauthenticated requests (#502)."""
        with app.app_context():
            client = app.test_client()
            response = client.get('/api/config')
            assert response.status_code == 401
            data = response.get_json()
            assert data['code'] == 'authentication_required'
            assert 'admin_default_summary_prompt' not in data
    run_test("Config endpoint needs authentication", t3)


# =============================================================================
# Main
# =============================================================================

def main():
    global PASSED, FAILED, ERRORS

    print("=" * 60)
    print("Recent Fixes Tests (#240, #250)")
    print("=" * 60)

    test_admin_default_hotwords()
    test_user_transcription_language()

    print("\n" + "=" * 60)
    print(f"RESULTS: {PASSED} passed, {FAILED} failed")
    print("=" * 60)

    if ERRORS:
        print("\nFailed tests:")
        for name, error in ERRORS:
            print(f"  - {name}: {error}")

    return 0 if FAILED == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
