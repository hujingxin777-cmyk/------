from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from .balance_analysis import BalanceAnalyzer
from .io_utils import ensure_dir, write_csv, write_json
from .reason_analysis import ReasonAnalyzer


class ResultExporter:
    """把结果表、设计清单和图表打成一个轻量导出包。"""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.results_dir = output_dir / "results"
        self.figures_dir = output_dir / "figures"
        self.plan_dir = output_dir / "plan"
        self.export_dir = output_dir / "export_bundle"

    def export_bundle(self) -> list[str]:
        ensure_dir(self.export_dir)
        copied: list[str] = []
        ReasonAnalyzer(self.output_dir).export_reason_tables()
        BalanceAnalyzer(self.output_dir).export_p1_balance_table()
        for source in [
            self.plan_dir / "design_summary.csv",
            self.results_dir / "static_summary.csv",
            self.results_dir / "p3_summary.csv",
            self.results_dir / "p3_cell_summary.csv",
            self.results_dir / "p3_agent_persona_summary.csv",
            self.results_dir / "static_reason_keywords.csv",
            self.results_dir / "p3_reason_keywords.csv",
            self.results_dir / "p1_balance_audit.csv",
        ]:
            if source.exists():
                target = self.export_dir / source.name
                shutil.copy2(source, target)
                copied.append(target.name)

        for pattern in ("*.png", "*_data.csv"):
            for source in sorted(self.figures_dir.glob(pattern)):
                target = self.export_dir / source.name
                shutil.copy2(source, target)
                copied.append(target.name)

        summary_rows = self._build_export_summary()
        if summary_rows:
            write_csv(self.export_dir / "export_summary.csv", summary_rows)
            copied.append("export_summary.csv")

        write_json(
            self.export_dir / "manifest.json",
            {
                "output_dir": str(self.output_dir),
                "exported_files": copied,
            },
        )
        copied.append("manifest.json")
        return copied

    def _build_export_summary(self) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for file_name in ("static_summary.csv", "p3_summary.csv", "p3_cell_summary.csv", "p3_agent_persona_summary.csv", "p1_balance_audit.csv"):
            path = self.results_dir / file_name
            if not path.exists():
                continue
            df = pd.read_csv(path)
            rows.append(
                {
                    "source_file": file_name,
                    "n_rows": len(df),
                    "columns": ", ".join(df.columns.astype(str).tolist()),
                }
            )
        return rows
