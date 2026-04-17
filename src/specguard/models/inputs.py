from __future__ import annotations
from pydantic import BaseModel, Field


class Phase1Input(BaseModel):
    agent_name: str = Field(default="agent")
    system_prompt: str = Field(default="")
    tool_schemas: list[dict] = Field(default_factory=list)
    behavior_docs: str = Field(default="")

    def combined_spec_text(self) -> str:
        parts = []
        if self.system_prompt:
            parts.append(f"## System Prompt\n{self.system_prompt}")
        if self.tool_schemas:
            import json
            schemas_text = json.dumps(self.tool_schemas, indent=2)
            parts.append(f"## Tool Schemas\n{schemas_text}")
        if self.behavior_docs:
            parts.append(
                f"## Behavior / Acceptance Criteria\n{self.behavior_docs}"
            )
        return "\n\n".join(parts)


class Phase2Input(BaseModel):
    agent_name: str = Field(default="agent")
    code_files: dict[str, str] = Field(default_factory=dict)


class Phase3Input(BaseModel):
    agent_name: str = Field(default="agent")
    acceptance_criteria: str = Field(default="")
    test_files: dict[str, str] = Field(default_factory=dict)
