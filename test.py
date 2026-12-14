
import os
from openai import OpenAI

api_key = os.getenv("FITAI_API_KEY")

if not api_key:
    raise ValueError(
        "Chưa thiết lập biến môi trường FITAI_API_KEY!"
    )

client = OpenAI(
    base_url="https://api-fit.hcmus.edu.vn/v1",
    api_key=api_key,
    timeout=120.0,
    max_retries=2,
)

try:
    response = client.chat.completions.create(
        model="Qwen-27B",
        messages=[
            {"role": "user", "content": "Xin chào"}
        ],
        max_tokens=200,
    )

    print(response.choices[0].message.content)

except Exception as e:
    print(f"Lỗi API: {e}")
