"""One-use, in-memory approvals for a fixed simulated write; no hardware access."""

from copy import deepcopy
import json
import secrets
from typing import Any


class SimulationApproval:
    def __init__(self) -> None:
        self._pending: dict[str, str] = {}
        self._approved: dict[str, str] = {}

    @staticmethod
    def _canonical(arguments: dict[str, Any]) -> str:
        if set(arguments) != {'register', 'value'} or arguments['register'] != 'UART_CLOCK' or type(arguments['value']) is not int or arguments['value'] not in (0, 1):
            raise ValueError('Expected simulated UART_CLOCK value 0 or 1')
        return json.dumps(arguments, sort_keys=True, separators=(',', ':'))

    def request(self, arguments: dict[str, Any]) -> dict[str, Any]:
        canonical = self._canonical(arguments)
        token = secrets.token_urlsafe(32)
        self._pending[token] = canonical
        return {'request_id': token, 'tool': 'simulate_uart_clock_write', 'arguments': deepcopy(arguments)}

    def decide(self, request_id: str, approved: bool) -> None:
        if type(approved) is not bool or request_id not in self._pending:
            raise ValueError('Unknown request or invalid approval')
        canonical = self._pending.pop(request_id)
        if approved:
            self._approved[request_id] = canonical

    def execute(self, request_id: str, arguments: dict[str, Any]) -> dict[str, Any]:
        canonical = self._canonical(arguments)
        approved = self._approved.pop(request_id, None)
        if approved is None or not secrets.compare_digest(approved, canonical):
            raise PermissionError('Approval required for these exact arguments')
        return {'simulated': True, 'register': arguments['register'], 'value': arguments['value']}
