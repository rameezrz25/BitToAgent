"""Construct chat messages without mixing system and user instructions."""


def messages_for(user_input: str, system_prompt: str | None = None) -> list[dict[str, str]]:
    if not user_input.strip():
        raise ValueError("User input must not be empty")
    messages = []
    if system_prompt and system_prompt.strip():
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_input})
    return messages
