"""Tests for realdeal.state_machine."""

import pytest

from realdeal.models import VerificationState
from realdeal.state_machine import InvalidTransitionError, VerificationStateMachine


def test_initial_state_is_initialized() -> None:
    sm = VerificationStateMachine()
    assert sm.state == VerificationState.INITIALIZED
    assert sm.history == (VerificationState.INITIALIZED,)
    assert sm.is_terminal() is False


def test_full_success_path() -> None:
    sm = VerificationStateMachine()
    sm.transition(VerificationState.PLANNING)
    sm.transition(VerificationState.EXECUTING)
    sm.transition(VerificationState.VERIFYING)
    sm.transition(VerificationState.SUCCEEDED)
    assert sm.state == VerificationState.SUCCEEDED
    assert sm.is_terminal() is True
    assert sm.history == (
        VerificationState.INITIALIZED,
        VerificationState.PLANNING,
        VerificationState.EXECUTING,
        VerificationState.VERIFYING,
        VerificationState.SUCCEEDED,
    )


def test_retry_loop_path() -> None:
    sm = VerificationStateMachine()
    sm.transition(VerificationState.PLANNING)
    sm.transition(VerificationState.EXECUTING)
    sm.transition(VerificationState.VERIFYING)
    sm.transition(VerificationState.RETRYING)
    sm.transition(VerificationState.EXECUTING)
    sm.transition(VerificationState.VERIFYING)
    sm.transition(VerificationState.FAILED)
    assert sm.state == VerificationState.FAILED
    assert sm.is_terminal() is True


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (VerificationState.INITIALIZED, VerificationState.EXECUTING),
        (VerificationState.INITIALIZED, VerificationState.VERIFYING),
        (VerificationState.PLANNING, VerificationState.VERIFYING),
        (VerificationState.EXECUTING, VerificationState.RETRYING),
        (VerificationState.VERIFYING, VerificationState.PLANNING),
        (VerificationState.RETRYING, VerificationState.VERIFYING),
        (VerificationState.RETRYING, VerificationState.SUCCEEDED),
        (VerificationState.FAILED, VerificationState.SUCCEEDED),
        (VerificationState.SUCCEEDED, VerificationState.FAILED),
        (VerificationState.SUCCEEDED, VerificationState.PLANNING),
    ],
)
def test_invalid_transitions_raise(current: VerificationState, target: VerificationState) -> None:
    sm = VerificationStateMachine()
    # Drive the machine to `current` via whatever valid path gets there,
    # then assert the illegal `target` transition raises.
    path_to_state = {
        VerificationState.INITIALIZED: [],
        VerificationState.PLANNING: [VerificationState.PLANNING],
        VerificationState.EXECUTING: [
            VerificationState.PLANNING,
            VerificationState.EXECUTING,
        ],
        VerificationState.VERIFYING: [
            VerificationState.PLANNING,
            VerificationState.EXECUTING,
            VerificationState.VERIFYING,
        ],
        VerificationState.RETRYING: [
            VerificationState.PLANNING,
            VerificationState.EXECUTING,
            VerificationState.VERIFYING,
            VerificationState.RETRYING,
        ],
        VerificationState.FAILED: [
            VerificationState.PLANNING,
            VerificationState.EXECUTING,
            VerificationState.VERIFYING,
            VerificationState.FAILED,
        ],
        VerificationState.SUCCEEDED: [
            VerificationState.PLANNING,
            VerificationState.EXECUTING,
            VerificationState.VERIFYING,
            VerificationState.SUCCEEDED,
        ],
    }
    for step in path_to_state[current]:
        sm.transition(step)
    assert sm.state == current

    with pytest.raises(InvalidTransitionError) as exc_info:
        sm.transition(target)
    assert exc_info.value.current == current
    assert exc_info.value.target == target
