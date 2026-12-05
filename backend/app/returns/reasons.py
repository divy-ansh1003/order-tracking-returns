"""Return reasons and who is at fault (PRD "Return reasons" table).

Seller-fault reasons: no return fee, and the item's share of shipping is refunded.
"""

from enum import StrEnum


class ReasonCategory(StrEnum):
    CUSTOMER = "CUSTOMER"
    SELLER = "SELLER"


class ReturnReason(StrEnum):
    SIZE_ISSUE = "SIZE_ISSUE"
    CHANGED_MIND = "CHANGED_MIND"
    DAMAGED = "DAMAGED"
    WRONG_ITEM = "WRONG_ITEM"
    DEFECTIVE = "DEFECTIVE"

    @property
    def category(self) -> ReasonCategory:
        return CATEGORY[self]

    @property
    def is_seller_fault(self) -> bool:
        return self.category is ReasonCategory.SELLER


CATEGORY: dict[ReturnReason, ReasonCategory] = {
    ReturnReason.SIZE_ISSUE: ReasonCategory.CUSTOMER,
    ReturnReason.CHANGED_MIND: ReasonCategory.CUSTOMER,
    ReturnReason.DAMAGED: ReasonCategory.SELLER,
    ReturnReason.WRONG_ITEM: ReasonCategory.SELLER,
    ReturnReason.DEFECTIVE: ReasonCategory.SELLER,
}

LABEL: dict[ReturnReason, str] = {
    ReturnReason.SIZE_ISSUE: "Size or fit issue",
    ReturnReason.CHANGED_MIND: "Changed my mind",
    ReturnReason.DAMAGED: "Damaged on arrival",
    ReturnReason.WRONG_ITEM: "Wrong item received",
    ReturnReason.DEFECTIVE: "Defective or not working",
}
