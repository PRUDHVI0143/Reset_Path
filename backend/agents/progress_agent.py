"""Agent 9: Progress Monitoring Agent — compares historical snapshots and commit SHAs."""
from typing import Any, Dict, Optional
from backend.services.progress import compare_snapshots


class ProgressMonitoringAgent:
    def evaluate_progress(
        self, previous_snapshot: Optional[Dict[str, Any]], current_report: Dict[str, Any]
    ) -> Dict[str, Any]:
        return compare_snapshots(previous_snapshot, current_report)
