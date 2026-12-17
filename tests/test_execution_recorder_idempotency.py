from datetime import datetime, timezone

import pytest

from agent.opportunities.execution import ExecutionPlan, ExecutionPlanStatus
from agent.opportunities.execution_record import (
    ExecutionEventType,
    ExecutionRecorder,
    InMemoryExecutionEventStore,
)


NOW = datetime(2026, 12, 16, 19, 0, tzinfo=timezone.utc)


def _plan() -> ExecutionPlan:
    return ExecutionPlan(
        execution_plan_id="plan-stable-replay",
        mission_candidate_id="candidate-1",
        opportunity_id="opportunity-1",
        opportunity_version=1,
        status=ExecutionPlanStatus.READY_FOR_REVIEW,
        created_at=NOW,
        steps=(),
    )


def test_replaying_same_plan_reuses_run_without_duplicate_plan_event() -> None:
    store = InMemoryExecutionEventStore()
    recorder = ExecutionRecorder(store)
    plan = _plan()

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
    plan = _plan()
    recorder.create_for_plan(plan, occurred_at=NOW)

    conflicting_plan = ExecutionPlan(
        **{
            **plan.__dict__,
            "mission_candidate_id": "different-candidate",
        }
    )

    with pytest.raises(ValueError, match="collision with different plan identity"):
        recorder.create_for_plan(conflicting_plan, occurred_at=NOW)
