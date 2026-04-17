from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from specguard.models.inputs import Phase1Input, Phase2Input, Phase3Input
from specguard.models.reports import QualityReport, DriftReport, EvalCoverageReport


class NodeOutcome(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"


@dataclass
class SpecGuardState:
    # Which phases to run
    run_phase1: bool = False
    run_phase2: bool = False
    run_phase3: bool = False

    # Inputs
    phase1_input: Optional[Phase1Input] = None
    phase2_input: Optional[Phase2Input] = None
    phase3_input: Optional[Phase3Input] = None

    # Shared spec cache (built once in ingest_spec, reused across nodes)
    spec_text: str = ""
    cached_spec_content: list = field(default_factory=list)
    spec_collection_id: str = ""

    # Outputs
    quality_report: Optional[QualityReport] = None
    drift_report: Optional[DriftReport] = None
    eval_coverage_report: Optional[EvalCoverageReport] = None

    # Routing
    node_outcome: NodeOutcome = NodeOutcome.SUCCESS
    error_message: str = ""
