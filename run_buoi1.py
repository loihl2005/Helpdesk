"""Run 3 sample customer questions through the NovaShop Helpdesk Agent and save output to runs/buoi1.txt."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from agent.intent_classifier import get_client
from agent.loop import run_helpdesk_agent

SAMPLE_QUESTIONS = [
    "Chào shop, kiểm tra giúp mình đơn hàng DH1024 của số 0901234567 đã giao tới đâu rồi ạ?",
    "Shop ơi áo thun basic màu trắng size L còn hàng không và giá bao nhiêu?",
    "Mình muốn hỏi áo thun basic màu đen size M còn hàng không và shop có voucher giảm giá nào cho đơn 300k không?",
]


def main() -> None:
    output_path = Path(__file__).resolve().parent / "runs" / "buoi1.txt"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    client = get_client()
    lines: list[str] = [
        "=== LAB BUOI 1 - HELPDESK AGENT (NOVASHOP) ===",
        f"Timestamp: {datetime.now().isoformat(timespec='seconds')}",
        "",
    ]

    for idx, question in enumerate(SAMPLE_QUESTIONS, start=1):
        result = run_helpdesk_agent(question, client=client)
        lines.extend(
            [
                f"--- Câu hỏi {idx} ---",
                f"Khách hàng: {result.user_message}",
                f"Intent Pydantic: {result.intent_result.model_dump_json()}",
                f"Ngân sách bước: {result.steps_used}/{result.max_steps} | Tool calls: {result.tool_calls_used}/{result.max_tool_calls} | Stop reason: {result.stop_reason}",
                "Trace:",
                *[f"  {entry}" for entry in result.trace],
                f"Trả lời của Agent:\n{result.final_answer}",
                "",
            ]
        )

    report = "\n".join(lines)
    output_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved output to {output_path}")


if __name__ == "__main__":
    main()
