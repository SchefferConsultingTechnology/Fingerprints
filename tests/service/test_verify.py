# SPDX-License-Identifier: GPL-3.0-or-later
"""US4: test an enrolled fingerprint."""

from fingerprints.core.fingers import Finger
from fingerprints.core.results import ResultKind as R
from service.helpers import Recorder, make_service

RIGHT_INDEX = Finger.RIGHT_INDEX_FINGER


def verify(service, finger=RIGHT_INDEX):
    rec = Recorder()
    service.verify(finger, rec)
    return rec


def test_retry_then_match():
    service, fake = make_service(
        enrolled={"right-index-finger"}, verify_script=["verify-retry-scan", "verify-match"]
    )
    rec = verify(service)
    final = rec.wait()
    assert rec.events[0].kind is R.READY
    assert rec.events[0].message == "Touch the reader with the finger you want to test."
    first = rec.touches[0]
    assert first.kind is R.RETRY_SCAN and not first.final
    assert "again" in first.message
    assert final.kind is R.MATCH and final.succeeded and final.progress == 0
    assert fake.calls[-2:] == ["verify_stop", "release"]


def test_no_match_guides_to_try_again():
    service, _ = make_service(enrolled={"right-index-finger"}, verify_script=["verify-no-match"])
    final = verify(service).wait()
    assert final.kind is R.NO_MATCH and not final.succeeded
    assert "Try again" in final.message


def test_any_finger_uses_any():
    service, fake = make_service(enrolled={"left-thumb"})
    rec = verify(service, None)
    assert rec.wait().kind is R.MATCH
    assert "verify_start" in fake.calls


def test_nothing_enrolled_does_not_touch_the_reader():
    service, fake = make_service()
    assert verify(service, None).wait().kind is R.NO_ENROLLED_PRINTS
    assert "claim" not in fake.calls


def test_specific_finger_without_print():
    service, fake = make_service(enrolled={"left-thumb"})
    final = verify(service, RIGHT_INDEX).wait()
    assert final.kind is R.FINGER_NOT_ENROLLED
    assert "Enroll it first" in final.message
    assert "claim" not in fake.calls


def test_stop_and_release_on_every_ending_except_disconnection():
    for script, stops in [
        (["verify-match"], True),
        (["verify-no-match"], True),
        (["verify-unknown-error"], True),
        (["verify-retry-scan", "verify-disconnected"], False),
    ]:
        service, fake = make_service(enrolled={"right-index-finger"}, verify_script=script)
        verify(service).wait()
        assert ("verify_stop" in fake.calls) is stops, script
        assert ("release" in fake.calls) is stops, script


def test_busy_reader():
    service, _ = make_service(enrolled={"right-index-finger"}, errors={"claim": R.READER_BUSY})
    assert verify(service).wait().kind is R.READER_BUSY
