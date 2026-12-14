"""Read-only JSON tools for NovaShop Helpdesk Agent (Feature 2)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ORDERS_PATH = DATA_DIR / "orders.json"
INVENTORY_PATH = DATA_DIR / "inventory.json"


def _load_json(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_phone(phone: str) -> str:
    return re.sub(r"[\s.\-]+", "", phone.strip())


def lookup_order(order_id: str | None = None, phone: str | None = None) -> str:
    """Tra cứu thông tin đơn hàng theo mã đơn hàng (order_id) hoặc số điện thoại (phone)."""
    clean_order_id = order_id.strip().upper() if order_id else ""
    clean_phone = _normalize_phone(phone) if phone else ""

    if not clean_order_id and not clean_phone:
        return json.dumps(
            {
                "found": False,
                "error": "Cần cung cấp ít nhất order_id hoặc phone để tra cứu đơn hàng.",
            },
            ensure_ascii=False,
        )

    orders = _load_json(ORDERS_PATH)
    matches = []
    for order in orders:
        oid_match = bool(clean_order_id and order.get("order_id", "").upper() == clean_order_id)
        phone_match = bool(clean_phone and _normalize_phone(order.get("phone", "")) == clean_phone)

        if clean_order_id and clean_phone:
            if oid_match and phone_match:
                matches.append(order)
        elif oid_match or phone_match:
            matches.append(order)

    if not matches:
        return json.dumps(
            {
                "found": False,
                "message": "Không tìm thấy đơn hàng phù hợp với thông tin đã cung cấp.",
            },
            ensure_ascii=False,
        )

    return json.dumps({"found": True, "count": len(matches), "orders": matches}, ensure_ascii=False)


def lookup_inventory(query: str) -> str:
    """Tra cứu tồn kho và đơn giá sản phẩm theo tên, mã SKU, màu sắc hoặc kích cỡ."""
    clean_query = query.strip().lower()
    if not clean_query:
        return json.dumps(
            {"found": False, "error": "Cần cung cấp từ khóa sản phẩm hoặc mã SKU để tra cứu tồn kho."},
            ensure_ascii=False,
        )

    items = _load_json(INVENTORY_PATH)
    tokens = [t for t in re.split(r"[\s,;/\-]+", clean_query) if t and t not in {"size", "màu", "mau", "giá", "gia"}]

    scored: list[tuple[int, dict[str, Any]]] = []
    for item in items:
        searchable = " ".join(
            str(item.get(field, "")) for field in ("sku", "name", "category", "size", "color")
        ).lower()
        if clean_query in searchable:
            scored.append((len(tokens) + 5, item))
            continue
        hits = sum(1 for tok in tokens if tok in searchable)
        if hits > 0:
            scored.append((hits, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    if not scored:
        return json.dumps(
            {"found": False, "message": f"Không tìm thấy sản phẩm nào khớp với '{query}'."},
            ensure_ascii=False,
        )

    best_score = scored[0][0]
    top_items = [item for score, item in scored if score == best_score]
    return json.dumps(
        {"found": True, "count": len(top_items), "items": top_items},
        ensure_ascii=False,
    )


TOOL_REGISTRY: dict[str, Callable[..., str]] = {
    "lookup_order": lookup_order,
    "lookup_inventory": lookup_inventory,
}

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Tra cứu trạng thái và chi tiết đơn hàng trong dữ liệu JSON của NovaShop bằng mã đơn hàng (order_id) hoặc số điện thoại (phone).",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Mã đơn hàng, ví dụ: DH1024.",
                    },
                    "phone": {
                        "type": "string",
                        "description": "Số điện thoại đặt hàng, ví dụ: 0901234567.",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_inventory",
            "description": "Tra cứu tồn kho, giá bán, màu sắc và size của sản phẩm trong kho NovaShop theo tên sản phẩm hoặc mã SKU.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Tên sản phẩm, từ khóa mô tả hoặc mã SKU, ví dụ: 'Áo thun basic trắng size L' hoặc 'BALO-TECH-01'.",
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
]


if __name__ == "__main__":
    print("=== Test lookup_order ===")
    print(lookup_order(order_id="DH1024"))
    print(lookup_order(phone="0912345678"))
    print(lookup_order(order_id="DH9999"))
    print("=== Test lookup_inventory ===")
    print(lookup_inventory("Áo thun basic màu trắng size L"))
    print(lookup_inventory("áo thun đen"))
    print(lookup_inventory("laptop"))
