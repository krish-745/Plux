"""The model door, ported from 6.1-integration professor/llm (T008). See door.py."""

from .door import CallResult, ModelDoor, collect, current_deadline, effort_override, turn_deadline

__all__ = ["CallResult", "ModelDoor", "collect", "current_deadline", "effort_override", "turn_deadline"]
