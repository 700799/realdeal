"""Verification state machine.

Enforces the transition graph from REALDEAL_SPEC.md's "Verification State
Machine" diagram, expanded for the actual retry loop: a retry re-invokes the
LLM, so ``RETRYING`` transitions back through ``EXECUTING`` before
``VERIFYING`` runs again (see docs/architecture.md for the annotated
diagram).
"""

from __future__ import annotations

from realdeal.models import VerificationState


class InvalidTransitionError(RuntimeError):
    """Raised when an illegal state transition is attempted."""

    def __init__(self, current: VerificationState, target: VerificationState) -> None:
        super().__init__(f"Invalid transition: {current.value} -> {target.value}")
        self.current = current
        self.target = target


_ALLOWED_TRANSITIONS: dict[VerificationState, frozenset[VerificationState]] = {
    VerificationState.INITIALIZED: frozenset({VerificationState.PLANNING}),
    VerificationState.PLANNING: frozenset({VerificationState.EXECUTING}),
    VerificationState.EXECUTING: frozenset({VerificationState.VERIFYING}),
    VerificationState.VERIFYING: frozenset(
        {
            VerificationState.FAILED,
            VerificationState.SUCCEEDED,
            VerificationState.RETRYING,
        }
    ),
    VerificationState.RETRYING: frozenset({VerificationState.EXECUTING}),
    VerificationState.FAILED: frozenset(),
    VerificationState.SUCCEEDED: frozenset(),
}

_TERMINAL_STATES = frozenset({VerificationState.FAILED, VerificationState.SUCCEEDED})


class VerificationStateMachine:
    """A validating state machine over :class:`VerificationState`."""

    def __init__(self) -> None:
        self._state = VerificationState.INITIALIZED
        self._history: list[VerificationState] = [self._state]

    @property
    def state(self) -> VerificationState:
        return self._state

    @property
    def history(self) -> tuple[VerificationState, ...]:
        return tuple(self._history)

    def is_terminal(self) -> bool:
        return self._state in _TERMINAL_STATES

    def transition(self, target: VerificationState) -> None:
        if target not in _ALLOWED_TRANSITIONS[self._state]:
            raise InvalidTransitionError(self._state, target)
        self._state = target
        self._history.append(target)


__all__ = ["VerificationStateMachine", "InvalidTransitionError"]
