"""Pydantic schemas for Helpdesk Agent intent classification."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

IntentType = Literal[
    "check_order",
    "check_inventory",
    "promotion_voucher",
    "return_warranty",
    "shipping_payment",
    "other",
]


class IntentClassification(BaseModel):
    """Structured intent classification output for a customer message."""

    intent: IntentType = Field(
        description=(
            "Loại ý định của khách hàng thuộc 1 trong các nhóm: "
            "check_order (tra cứu đơn hàng), "
            "check_inventory (hỏi tồn kho/giá sản phẩm), "
            "promotion_voucher (hỏi voucher/khuyến mãi), "
            "return_warranty (đổi trả/bảo hành), "
            "shipping_payment (giao hàng/thanh toán), "
            "other (khác/chào hỏi)."
        )
    )
    order_id: Optional[str] = Field(
        default=None,
        description="Mã đơn hàng khách hàng cung cấp (ví dụ: DH1024), nếu không có thì để null.",
    )
    phone: Optional[str] = Field(
        default=None,
        description="Số điện thoại khách hàng cung cấp (ví dụ: 0901234567), nếu không có thì để null.",
    )
