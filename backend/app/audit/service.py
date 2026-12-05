"""Writes the audit trail. Call it inside the same transaction as the change."""

from sqlalchemy.orm import Session

from app.audit.models import ActorType, EntityType, StatusHistory


def record(
    db: Session,
    entity_type: EntityType,
    entity_id: int,
    from_status: str | None,
    to_status: str,
    actor_type: ActorType,
    actor_id: int | None = None,
    note: str | None = None,
) -> None:
    db.add(
        StatusHistory(
            entity_type=entity_type,
            entity_id=entity_id,
            from_status=from_status,
            to_status=to_status,
            actor_type=actor_type,
            actor_id=actor_id,
            note=note,
        )
    )
