"""Validated inference settings for providers that support them."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class InferenceSettings:
    temperature: float | None = None
    max_output_tokens: int | None = None

    def __post_init__(self) -> None:
        if self.temperature is not None and (not math.isfinite(self.temperature) or not 0 <= self.temperature <= 2):
            raise ValueError("temperature must be between 0 and 2")
        if self.max_output_tokens is not None and self.max_output_tokens <= 0:
            raise ValueError("max output tokens must be positive")

    def ollama_options(self) -> dict[str, float | int]:
        options: dict[str, float | int] = {}
        if self.temperature is not None:
            options["temperature"] = self.temperature
        if self.max_output_tokens is not None:
            options["num_predict"] = self.max_output_tokens
        return options
