"""shipment attempts: drop the fixed upper limit (it is the MAX_DELIVERY_ATTEMPTS setting)

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("ck_shipment_attempts", "shipment", type_="check")
    op.create_check_constraint("ck_shipment_attempts", "shipment", "attempts >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_shipment_attempts", "shipment", type_="check")
    op.create_check_constraint("ck_shipment_attempts", "shipment", "attempts BETWEEN 0 AND 3")
