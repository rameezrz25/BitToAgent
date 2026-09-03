"""Approximate context budgeting; estimates are not model token counts."""


def estimate_tokens(text: str) -> int:
    # UTF-8 byte count is deliberately conservative for many scripts, but not a tokenizer.
    return len(text.encode("utf-8"))


def trim_history(messages: list[dict[str, str]], budget: int) -> list[dict[str, str]]:
    if budget <= 0:
        raise ValueError("Context budget must be positive")
    if not messages:
        return []
    latest = messages[-1]
    system = messages[:1] if messages[0].get("role") == "system" else []
    fixed_cost = estimate_tokens(latest["content"]) + sum(estimate_tokens(message["content"]) for message in system)
    if fixed_cost > budget:
        raise ValueError("System prompt and current question exceed the estimated context budget")
    kept = [latest]
    remaining = budget - fixed_cost
    # Keep only whole conversation turns, newest first.
    earlier = messages[len(system):-1]
    for end in range(len(earlier), 1, -2):
        turn = earlier[end - 2:end]
        cost = sum(estimate_tokens(message["content"]) for message in turn)
        if cost > remaining:
            break
        kept[0:0] = turn
        remaining -= cost
    return system + kept
