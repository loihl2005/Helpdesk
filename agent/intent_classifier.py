"""Intent classification module using OpenAI-compatible FIT-AI API and Pydantic."""

import os
from dotenv import load_dotenv
from openai import OpenAI

from agent.schemas import IntentClassification

DEFAULT_BASE_URL = "https://api-fit.hcmus.edu.vn/v1"
DEFAULT_MODEL = "Qwen-27B"

SYSTEM_PROMPT = """Bạn là bộ phân loại ý định (Intent Classifier) cho NovaShop — cửa hàng bán lẻ trực tuyến.
Hãy đọc tin nhắn khách hàng và trích xuất chính xác JSON theo schema:
- intent: chọn đúng 1 trong 6 giá trị:
  * "check_order": hỏi trạng thái, tiến độ, thông tin đơn hàng.
  * "check_inventory": hỏi sản phẩm còn hàng không, số lượng tồn, giá bán, size/màu.
  * "promotion_voucher": hỏi voucher, mã giảm giá, chương trình khuyến mãi.
  * "return_warranty": yêu cầu đổi trả, hoàn tiền, bảo hành sản phẩm.
  * "shipping_payment": hỏi phí giao hàng, thời gian giao, phương thức thanh toán.
  * "other": chào hỏi hoặc nội dung không thuộc 5 nhóm trên.
- order_id: mã đơn hàng nếu khách có nhắc đến (vd: DH1024), không có thì trả null.
- phone: số điện thoại nếu khách có cung cấp (vd: 0901234567), không có thì trả null.
Không tự bịa order_id hoặc phone nếu khách không nêu."""


def get_client() -> OpenAI:
    """Create an OpenAI client configured for FIT-AI API."""
    load_dotenv()
    api_key = os.getenv("FITAI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing FITAI_API_KEY in environment or .env file.")
    return OpenAI(base_url=DEFAULT_BASE_URL, api_key=api_key, timeout=60.0)


def classify_intent(
    message: str,
    client: OpenAI | None = None,
    model: str = DEFAULT_MODEL,
) -> IntentClassification:
    """Classify a customer message into IntentClassification."""
    llm = client or get_client()
    response = llm.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        response_format=IntentClassification,
        temperature=0,
        max_tokens=200,
    )
    parsed = response.choices[0].message.parsed
    if parsed is None:
        raise ValueError("Model did not return a valid IntentClassification payload.")
    return parsed


if __name__ == "__main__":
    samples = [
        "Kiểm tra giúp mình đơn DH1024 của số 0901234567 tới đâu rồi shop?",
        "Áo thun basic màu trắng size L còn hàng không ạ, giá bao nhiêu?",
        "Shop có voucher freeship nào cho đơn 300k không?",
    ]
    client = get_client()
    for text in samples:
        result = classify_intent(text, client=client)
        print(f"Input : {text}")
        print(f"Output: {result.model_dump_json()}")
        print("-" * 50)
