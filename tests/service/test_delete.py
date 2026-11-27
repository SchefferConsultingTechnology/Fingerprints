# SPDX-License-Identifier: GPL-3.0-or-later
"""US5: delete one finger or all of them."""

from fingerprints.core.fingers import Finger
from fingerprints.core.results import ResultKind as R
from service.helpers import Recorder, make_service, wait_status

THREE = {"left-thumb", "right-thumb", "right-index-finger"}


def run(start, *args):
    rec = Recorder()
    start(*args, rec)
    return rec.wait()


def test_delete_one_of_three():
    service, fake = make_service(enrolled=THREE)
    final = run(service.delete, Finger.LEFT_THUMB)
    assert final.kind is R.DELETED and final.succeeded
    assert final.message == "Fingerprint deleted."
    assert wait_status(service).enrolled == {Finger.RIGHT_THUMB, Finger.RIGHT_INDEX_FINGER}
    assert "release" in fake.calls and not fake.claimed


def test_delete_all():
    service, _ = make_service(enrolled=THREE)
    final = run(service.delete_all)
    assert final.kind is R.DELETED
    assert final.message == "All fingerprints were deleted."
    assert wait_status(service).enrolled == frozenset()


def test_delete_all_when_already_empty_is_still_deleted():
    service, _ = make_service()
    assert run(service.delete_all).kind is R.DELETED


def test_authorization_not_granted_deletes_nothing():
    service, fake = make_service(enrolled=THREE, errors={"delete_finger": R.AUTH_NOT_GRANTED})
    assert run(service.delete, Finger.LEFT_THUMB).kind is R.AUTH_NOT_GRANTED
    assert fake.enrolled == THREE
    assert fake.calls[-1] == "release"


def test_finger_without_print_is_refused_before_claiming():
    service, fake = make_service(enrolled={"left-thumb"})
    final = run(service.delete, Finger.RIGHT_THUMB)
    assert final.kind is R.FINGER_NOT_ENROLLED
    assert "nothing to delete" in final.message
    assert "claim" not in fake.calls


def test_delete_failed():
    service, _ = make_service(enrolled=THREE, errors={"delete_all": R.DELETE_FAILED})
    assert run(service.delete_all).kind is R.DELETE_FAILED


def test_busy_reader():
    service, _ = make_service(enrolled=THREE, errors={"claim": R.READER_BUSY})
    assert run(service.delete, Finger.LEFT_THUMB).kind is R.READER_BUSY
