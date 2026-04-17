from __future__ import annotations
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class SpecIssue(BaseModel):
    issue_type: Literal[
        "ambiguity", "missing_constraint", "conflicting_instruction",
        "incomplete_tool_schema", "missing_edge_case", "other"
    ] = "other"
    severity: Literal["high", "medium", "low"] = "medium"
    location: str = ""
    description: str = ""
    suggested_fix: str = ""


class QualityReport(BaseModel):
    agent_name: str = ""
    overall_score: float = 0.0
    grade: Literal["A", "B", "C", "D", "F"] = "F"
    issues: list[SpecIssue] = Field(default_factory=list)
    issue_count_by_type: dict[str, int] = Field(default_factory=dict)
    suggested_clarifications: list[str] = Field(default_factory=list)
    analysis_summary: str = ""
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def critical_issues(self) -> list[SpecIssue]:
        return [i for i in self.issues if i.severity == "high"]


class DriftItem(BaseModel):
    drift_type: Literal[
        "spec_not_in_code", "code_not_in_spec"
    ] = "spec_not_in_code"
    description: str = ""
    spec_reference: str = ""
    code_reference: str = ""
    severity: Literal["high", "medium", "low"] = "medium"


class DriftReport(BaseModel):
    agent_name: str = ""
    spec_coverage_pct: float = 0.0
    code_alignment_pct: float = 0.0
    drift_items: list[DriftItem] = Field(default_factory=list)
    ast_functions_found: list[str] = Field(default_factory=list)
    ast_classes_found: list[str] = Field(default_factory=list)
    analysis_summary: str = ""
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class BehaviorCoverage(BaseModel):
    behavior_id: str = ""
    behavior_description: str = ""
    covered_by: list[str] = Field(default_factory=list)
    coverage_status: Literal["covered", "partial", "missing"] = "missing"
    suggested_test_case: str = ""


class EvalCoverageReport(BaseModel):
    agent_name: str = ""
    total_behaviors: int = 0
    covered_behaviors: int = 0
    coverage_pct: float = 0.0
    behavior_matrix: list[BehaviorCoverage] = Field(default_factory=list)
    missing_test_suggestions: list[str] = Field(default_factory=list)
    analysis_summary: str = ""
    generated_at: datetime = Field(default_factory=datetime.utcnow)
