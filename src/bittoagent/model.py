"""Shared text-chat contract and an offline fake for learning and tests."""

from typing import Protocol


class ModelClient(Protocol):
    def chat(self, messages: list[dict[str, str]]) -> str: ...


class FakeModel:
    def __init__(self, response: str = "fake response"):
        self.response = response
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.calls.append([message.copy() for message in messages])
        return self.response
