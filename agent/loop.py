"""Agent loop with step budget and loop detector for NovaShop Helpdesk Agent."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from agent.intent_classifier import DEFAULT_MODEL, classify_intent, get_client
from agent.schemas import IntentClassification
from agent.tools import TOOL_REGISTRY, TOOL_SCHEMAS

DEFAULT_MAX_STEPS = 6
DEFAULT_MAX_TOOL_CALLS = 10
DEFAULT_MAX_REPEAT_CALLS = 2

HELPDESK_SYSTEM_PROMPT = """Bạn là nhân viên chăm sóc khách hàng (Helpdesk Agent) của NovaShop — cửa hàng bán lẻ trực tuyến.

Quy tắc làm việc:
1. Chỉ sử dụng thông tin thực tế từ kết quả tool (`lookup_order`, `lookup_inventory`) để trả lời về đơn hàng, giá bán và tồn kho. Không tự bịa mã đơn, trạng thái đơn hay số lượng tồn kho.
2. Nếu khách hỏi về voucher, khuyến mãi, đổi trả hoặc giao hàng/thanh toán (những mục không có tool riêng), hãy trả lời ngắn gọn, lịch sự theo chính sách chung của shop:
   - Voucher/Khuyến mãi: Shop có mã giảm 20k cho đơn từ 300k (`NOVASHOP20`) và freeship cho đơn từ 500k; khách kiểm tra thêm điều kiện tại giỏ hàng.
   - Đổi trả/Bảo hành: Hỗ trợ đổi size/sản phẩm lỗi trong vòng 7 ngày kể từ khi nhận hàng (còn nguyên tem mác).
   - Giao hàng/Thanh toán: Nội thành 1-2 ngày, ngoại tỉnh 3-5 ngày; hỗ trợ COD và chuyển khoản.
3. Nếu thiếu mã đơn hàng và số điện thoại khi khách hỏi đơn hàng, hãy lịch sự hỏi lại khách.
4. Trả lời bằng tiếng Việt rõ ràng, thân thiện, súc tích."""


class LoopDetector:
    """Detect repeated actions or repeated identical tool observations within a run."""

    def __init__(self, max_repeats: int = DEFAULT_MAX_REPEAT_CALLS) -> None:
        if max_repeats < 2:
            raise ValueError("max_repeats must be at least 2.")
        self.max_repeats = max_repeats
        self._action_counts: dict[str, int] = {}
        self._observation_counts: dict[str, int] = {}

    @staticmethod
    def make_signature(tool_name: str, arguments: dict[str, Any]) -> str:
        normalized = json.dumps(arguments, ensure_ascii=False, sort_keys=True)
        return f"{tool_name}({normalized})"

    def record_and_check(self, tool_name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        sig = self.make_signature(tool_name, arguments)
        self._action_counts[sig] = self._action_counts.get(sig, 0) + 1
        return self._action_counts[sig] >= self.max_repeats, sig

    def record_observation_and_check(self, tool_name: str, result_str: str) -> tuple[bool, str]:
        obs_sig = f"{tool_name}->{result_str}"
        self._observation_counts[obs_sig] = self._observation_counts.get(obs_sig, 0) + 1
        return self._observation_counts[obs_sig] >= self.max_repeats, obs_sig


@dataclass
class AgentRunResult:
    """Structured trace and final output of one Helpdesk Agent run."""

    user_message: str
    intent_result: IntentClassification
    final_answer: str
    steps_used: int
    max_steps: int
    tool_calls_used: int
    max_tool_calls: int
    stop_reason: str
    trace: list[str] = field(default_factory=list)


def _parse_arguments(raw_args: str) -> dict[str, Any]:
    if not raw_args:
        return {}
    try:
        parsed = json.loads(raw_args)
        return parsed if isinstance(parsed, dict) else {"raw": parsed}
    except json.JSONDecodeError:
        return {"raw": raw_args}


def _execute_tool(tool_name: str, arguments: dict[str, Any]) -> str:
    fn = TOOL_REGISTRY.get(tool_name)
    if fn is None:
        return json.dumps(
            {"found": False, "error": f"Tool '{tool_name}' không tồn tại."},
            ensure_ascii=False,
        )
    try:
        return fn(**arguments)
    except TypeError as exc:
        return json.dumps(
            {"found": False, "error": f"Tham số không hợp lệ cho '{tool_name}': {exc}"},
            ensure_ascii=False,
        )


def _finalize_without_tools(
    llm: OpenAI,
    model: str,
    messages: list[dict[str, Any]],
    notice: str,
) -> str:
    """Ask the model for a final text-only reply after budget/loop stop."""
    final_messages = list(messages) + [{"role": "user", "content": notice}]
    response = llm.chat.completions.create(
        model=model,
        messages=final_messages,
        temperature=0.2,
        max_tokens=400,
    )
    return (response.choices[0].message.content or "").strip()


def run_helpdesk_agent(
    message: str,
    client: OpenAI | None = None,
    model: str = DEFAULT_MODEL,
    max_steps: int = DEFAULT_MAX_STEPS,
    max_tool_calls: int = DEFAULT_MAX_TOOL_CALLS,
    max_repeats: int = DEFAULT_MAX_REPEAT_CALLS,
) -> AgentRunResult:
    """Run the Helpdesk Agent with intent classification, step budget, and loop detection."""
    llm = client or get_client()
    trace: list[str] = []

    intent_result = classify_intent(message, client=llm, model=model)
    trace.append(f"[Intent] {intent_result.model_dump_json()}")

    system_content = (
        f"{HELPDESK_SYSTEM_PROMPT}\n\n"
        f"Kết quả phân loại ý định ban đầu: {intent_result.model_dump_json()}. "
        "Hãy gọi tool phù hợp nếu cần tra đơn hàng hoặc tồn kho."
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": message},
    ]

    detector = LoopDetector(max_repeats=max_repeats)
    steps_used = 0
    tool_calls_used = 0
    stop_reason = "completed"
    final_answer = ""

    while steps_used < max_steps:
        steps_used += 1
        trace.append(f"[Step {steps_used}/{max_steps}] Calling model ({model})")

        response = llm.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.2,
            max_tokens=500,
        )
        assistant_msg = response.choices[0].message
        tool_calls = assistant_msg.tool_calls or []

        if not tool_calls:
            final_answer = (assistant_msg.content or "").strip()
            trace.append(f"[Step {steps_used}] Model returned final answer (no tool calls).")
            break

        messages.append(
            {
                "role": "assistant",
                "content": assistant_msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        },
                    }
                    for tc in tool_calls
                ],
            }
        )

        loop_triggered = False
        tool_budget_hit = False

        for tc in tool_calls:
            tool_name = tc.function.name
            arguments = _parse_arguments(tc.function.arguments or "{}")

            if tool_calls_used >= max_tool_calls:
                tool_budget_hit = True
                stop_reason = "tool_budget_exceeded"
                trace.append(
                    f"[Budget] Tool call budget reached ({tool_calls_used}/{max_tool_calls}); stopping."
                )
                break

            is_loop, signature = detector.record_and_check(tool_name, arguments)
            if is_loop:
                loop_triggered = True
                stop_reason = "loop_detected"
                trace.append(f"[LoopDetector] Repeated tool call blocked: {signature}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(
                            {
                                "error": "Phát hiện lặp thao tác tra cứu giống hệt trước đó. Dừng gọi tool."
                            },
                            ensure_ascii=False,
                        ),
                    }
                )
                break

            tool_calls_used += 1
            result_str = _execute_tool(tool_name, arguments)
            trace.append(f"[Tool {tool_calls_used}/{max_tool_calls}] {signature} -> {result_str}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result_str,
                }
            )

            obs_repeated, _ = detector.record_observation_and_check(tool_name, result_str)
            if obs_repeated:
                loop_triggered = True
                stop_reason = "loop_detected"
                trace.append(
                    f"[LoopDetector] Repeated identical observation for {tool_name}; stopping."
                )
                break

        if loop_triggered:
            final_answer = _finalize_without_tools(
                llm,
                model,
                messages,
                "Hệ thống đã chặn vòng lặp tool. Hãy tổng hợp câu trả lời cuối cùng dựa trên dữ liệu đã có.",
            )
            break

        if tool_budget_hit:
            final_answer = _finalize_without_tools(
                llm,
                model,
                messages,
                "Đã chạm giới hạn số lần gọi tool. Hãy trả lời khách hàng dựa trên thông tin hiện có.",
            )
            break
    else:
        stop_reason = "step_budget_exceeded"
        trace.append(f"[Budget] Step budget reached ({steps_used}/{max_steps}); stopping.")
        final_answer = _finalize_without_tools(
            llm,
            model,
            messages,
            "Đã hết ngân sách bước thực thi. Hãy trả lời ngắn gọn dựa trên thông tin đã thu thập.",
        )

    return AgentRunResult(
        user_message=message,
        intent_result=intent_result,
        final_answer=final_answer,
        steps_used=steps_used,
        max_steps=max_steps,
        tool_calls_used=tool_calls_used,
        max_tool_calls=max_tool_calls,
        stop_reason=stop_reason,
        trace=trace,
    )
