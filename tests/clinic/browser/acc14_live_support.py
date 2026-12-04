"""Live part of WP-ACC-14: a loopback recogniser stub (not a Speaches deployment) and browser turns."""
from __future__ import annotations

import json
import socket
import threading

from playwright.sync_api import expect
from wsproto import ConnectionType, WSConnection
from wsproto.events import AcceptConnection, CloseConnection, Request, TextMessage

import test_audit_live_draft_picker_browser as picker
import test_wp_mount_correction as mount
from acc14_browser_support import HOOK, api
from test_audit_live_binding_browser import CAPTURE_APP
from test_audit_live_stream_api import ManualSpeaches

LIVE = "/api/clinic/v1/live"
STRANGER = "fremd215@local.test"


class LoopbackSpeaches(ManualSpeaches):
    """Serves one realtime turn after another on 127.0.0.1 with scripted, disordered events."""

    def __init__(self):
        self.script, self.targets = [], []  # script per turn: (final text, final before commit)
        super().__init__("ok")

    def _run(self):
        self._listen.settimeout(None)
        while True:
            try:
                conn, _ = self._listen.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def close(self):
        try:
            self._listen.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass  # already closed
        super().close()

    def _serve(self, conn):
        text, early = self.script.pop(0)
        ws, parts, partial = WSConnection(ConnectionType.SERVER), [], False
        done = "conversation.item.input_audio_transcription.completed"
        delta = "conversation.item.input_audio_transcription.delta"

        def say(*items):
            conn.sendall(b"".join(ws.send(TextMessage(data=json.dumps(item))) for item in items))

        with conn:
            conn.settimeout(20)
            while data := conn.recv(65536):
                ws.receive_data(data)
                for event in list(ws.events()):
                    if isinstance(event, Request):
                        self.targets.append(event.target)
                        conn.sendall(ws.send(AcceptConnection()))
                    elif isinstance(event, CloseConnection):
                        return
                    elif isinstance(event, TextMessage):
                        parts.append(event.data)
                        if not event.message_finished:
                            continue
                        payload = json.loads("".join(parts))
                        parts.clear()
                        if payload["type"] == "session.update":
                            self.session = payload
                            conn.sendall(ws.send(TextMessage(data=self._ack())))
                        elif payload["type"] == "input_audio_buffer.append" and not partial:
                            partial = True
                            say({"type": delta, "delta": "Teil " + text})
                            if early:  # out of order: the final overtakes the commit
                                say({"type": done, "transcript": text})
                        elif payload["type"] == "input_audio_buffer.commit":
                            # One final, then a duplicate and a late partial in the same packet.
                            say({"type": done, "transcript": text}, {"type": done, "transcript": "DUPLIKAT"},
                                {"type": delta, "delta": "VERSPAETET"})


# Server side egress block: every non loopback connect of the app process fails and is logged.
EGRESS_GUARD = r'''
import os, socket
_real_connect = socket.socket.connect
def _guarded(sock, address):
    if sock.family in (socket.AF_INET, socket.AF_INET6) and not str(address[0]).startswith(('127.', '::1')):
        with open(os.environ['ACC_EGRESS_LOG'], 'a') as log:
            log.write(str(address) + '\n')
        raise OSError('egress blocked')
    return _real_connect(sock, address)
socket.socket.connect = _guarded
'''

HOOKS = r'''
from flask import jsonify, request
from src.clinic.models import ClinicTranscriptRevision
with app.app_context():
    user("Fremd", "fremd215@local.test")
    db.session.commit()

def acc_state():
    return jsonify({did: sorted((r.body for r in ClinicTranscriptRevision.query.filter_by(dictation_id=did)), key=len)
                    for did in originals})

def acc_asr():
    os.environ['CLINIC_LIVE_ASR_BASE_URL'] = request.args['url']
    return jsonify(ok=True)

def acc_canary():
    try:
        socket.create_connection(('192.0.2.1', 443), 1)
    except OSError as error:
        return jsonify(result=str(error))
    return jsonify(result='reached')

HOOKS = (('state', acc_state), ('asr', acc_asr), ('canary', acc_canary))
''' + HOOK


def seed() -> str:
    """The two draft seed of the picker test, with audio revisions, egress block, hooks and Gunicorn."""
    base = picker.SEED.split("server = make_server", 1)[0].replace(
        "import io, os, wave", "import io, os, wave\nfrom src.clinic import audio_revisions",
    ).replace("        originals[dictation.id]", """        db.session.flush()
        original = ClinicOriginal.query.filter_by(dictation_id=dictation.id).one()
        audio_revisions.init_audio_revision(dictation, original, 1000)
        originals[dictation.id]""")
    return EGRESS_GUARD + base + HOOKS + CAPTURE_APP


# One browser WebSocket per recognition turn, with the shipped subprotocol.
TURN = """({name, session, fence}) => new Promise((resolve) => {
    const token = document.querySelector('meta[name="csrf-token"]').content;
    const socket = new WebSocket(location.origin.replace('http', 'ws') + '/api/clinic/v1/live/sessions/'
        + session + '/stream', ['clinic-live-v1', token]);
    const turn = (window.turns ||= {})[name] = {socket, events: []};
    socket.onopen = () => socket.send(JSON.stringify(fence));
    socket.onmessage = (message) => {
        turn.events.push(JSON.parse(message.data));
        if (turn.events.at(-1).status === 'ready') resolve('ready');
    };
    socket.onclose = () => { turn.closed = true; resolve('closed'); };
})"""
SPEAK = "name => window.turns[name].socket.send(new Int16Array(2400).fill(900).buffer)"
FINISH = "name => { if (!window.turns[name].closed) window.turns[name].socket.send('finish') }"


def start(page, name, bound, after) -> str:
    fence = {**bound["fence"], "after_sequence": after}
    return page.evaluate(TURN, dict(name=name, session=bound["session"], fence=fence))


def events(page, name):
    page.wait_for_function("name => window.turns[name].closed", arg=name, timeout=20000)
    return page.evaluate("name => window.turns[name].events", name)


def open_turn(page, name, bound, after):
    """Start a turn, send one frame of audio and wait for the recogniser's partial."""
    assert start(page, name, bound, after) == "ready"
    page.evaluate(SPEAK, name)
    page.wait_for_function("name => window.turns[name].events.some(e => e.status === 'partial')", arg=name)


def turn(page, name, bound, after):
    if start(page, name, bound, after) == "ready":
        page.evaluate(SPEAK, name)
        page.evaluate(FINISH, name)
    return events(page, name)


def refused(received, code):
    assert [(e["status"], e.get("code")) for e in received] == [("error", code)], received


def statuses(received):
    return [e["status"] for e in received]


def login_with_drafts(browser, base, drafts):
    """Sign in and create both named live drafts through the picker, then leave the picker."""
    page = mount._login(browser, base, picker.AUTHOR)
    picker._picker(page, base)
    for draft, title in zip(drafts, (picker.A, picker.B)):
        picker._create(page, draft, title)
        page.get_by_test_id("live-draft-close").click()  # closing releases the tab binding
        expect(page.get_by_test_id("clinic-live-view")).to_have_count(0)
    page.goto(base + "/#/aufnahmen")
    page.reload()
    return page


def bind(page, draft, tab, previous=None):
    """Bind the tab to a draft through the switch route and start its microphone state."""
    body = {"tab_id": tab}
    if previous:
        body["acknowledged_holder"] = {"session_id": previous["session"], **previous["fence"]}
    answer = api(page, f"{LIVE}/drafts/{draft}/switch", method="POST", body=body)
    assert answer["status"] == 200, answer
    bound = {"session": answer["json"]["session_id"],
             "fence": {"client_id": tab, "generation": answer["json"]["generation"]}}
    started = api(page, f"{LIVE}/sessions/{bound['session']}/continue", method="POST", body=bound["fence"])
    assert started["status"] == 200, started
    return bound


def history(page, draft, bound):
    answer = api(page, f"{LIVE}/dictations/{draft}/resume", method="POST",
                 body={"session_id": bound["session"], "after_sequence": 0})
    assert answer["status"] == 200, answer
    return [(e["sequence"], e["text"]) for e in answer["json"]["events"]]
