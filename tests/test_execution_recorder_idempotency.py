from dataclasses import replace
from datetime import datetime, timezone

import pytest

from tests.test_execution_record import build_plan
from agent.opportunities.execution_record import (
    ExecutionEventType,
    ExecutionRecorder,
    InMemoryExecutionEventStore,
)


NOW = datetime(2026, 12, 16, 19, 0, tzinfo=timezone.utc)


def test_replaying_same_plan_reuses_run_without_duplicate_plan_event() -> None:
    store = InMemoryExecutionEventStore()
    recorder = ExecutionRecorder(store)
    plan = build_plan()

    first = recorder.create_for_plan(plan, occurred_at=NOW)
    replayed = recorder.create_for_plan(
        plan,
        actor="replay-worker",
        occurred_at=NOW.replace(minute=1),
    )

    assert replayed == first
    assert replayed.created_at == NOW
    events = recorder.timeline(first.execution_run_id)
    assert len(events) == 1
    assert events[0].event_type == ExecutionEventType.PLAN_CREATED
    assert events[0].actor == "universal-execution-engine"


def test_stable_run_id_collision_with_different_plan_identity_is_rejected() -> None:
    store = InMemoryExecutionEventStore()
    recorder = ExecutionRecorder(store)
    plan = build_plan()
    recorder.create_for_plan(plan, occurred_at=NOW)

    conflicting_plan = replace(plan, mission_candidate_id="different-candidate")

    with pytest.raises(ValueError, match="collision with different plan identity"):
        recorder.create_for_plan(conflicting_plan, occurred_at=NOW)
