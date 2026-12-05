"""The one place a return's status changes: checks the state machine and writes history."""

from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType
from app.audit.service import record
from app.core.errors import ApiException, ErrorCode
from app.returns.models import ReturnRequest
from app.returns.status import ReturnStatus


def move_return(
    db: Session,
    ret: ReturnRequest,
    target: ReturnStatus,
    actor: ActorType = ActorType.SYSTEM,
    actor_id: int | None = None,
    note: str | None = None,
) -> None:
    current = ReturnStatus(ret.status)
    if not current.can_transition_to(target):
        raise ApiException(
            ErrorCode.INVALID_TRANSITION, f"Cannot move return from {current} to {target}"
        )
    record(db, EntityType.RETURN, ret.id, current, target, actor, actor_id, note)
    ret.status = target
