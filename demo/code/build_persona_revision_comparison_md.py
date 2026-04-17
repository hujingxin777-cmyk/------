from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


BASE = Path("/Users/hekakue/Desktop/负面信息选择/demo")
LEGACY_DIRS = {
    "atmosphere_supplement": BASE / "data" / "supplements" / "atmosphere_supplement" / "results",
    "persona_supplement": BASE / "data" / "supplements" / "persona_supplement" / "results",
    "combined_supplement": BASE / "data" / "supplements" / "combined_supplement" / "results",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成人格修改前后对照 md")
    parser.add_argument("--family", choices=["atmosphere_supplement", "persona_supplement", "combined_supplement"], required=True)
    parser.add_argument("--new-results-dir", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _fmt_delta(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return ""
    return f"{value:+.4f}"


def _frame_to_markdown(df: pd.DataFrame) -> str:
    if df.empty:
        return "_无可用数据_"
    cols = list(df.columns)
    header = "| " + " | ".join(str(col) for col in cols) + " |"
    divider = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, row in df.iterrows():
        rows.append("| " + " | ".join("" if pd.isna(row[col]) else str(row[col]) for col in cols) + " |")
    return "\n".join([header, divider, *rows])


def _compare_table(legacy: pd.DataFrame, revised: pd.DataFrame, keys: list[str], value_cols: list[str]) -> pd.DataFrame:
    if legacy.empty or revised.empty:
        return pd.DataFrame()
    merged = legacy.merge(revised, on=keys, how="outer", suffixes=("_legacy", "_revised"))
    for col in value_cols:
        legacy_col = f"{col}_legacy"
        revised_col = f"{col}_revised"
        if legacy_col in merged.columns and revised_col in merged.columns:
            merged[f"{col}_delta"] = merged[revised_col] - merged[legacy_col]
    ordered = list(keys)
    for col in value_cols:
        if f"{col}_legacy" in merged.columns:
            ordered.append(f"{col}_legacy")
        if f"{col}_revised" in merged.columns:
            ordered.append(f"{col}_revised")
        if f"{col}_delta" in merged.columns:
            ordered.append(f"{col}_delta")
    return merged[ordered].sort_values(keys).reset_index(drop=True)


def build_atmosphere_md(legacy_dir: Path, revised_dir: Path) -> str:
    legacy_static = _read_csv(legacy_dir / "static_summary.csv")
    legacy_p3 = _read_csv(legacy_dir / "p3_summary.csv")
    revised_static = _read_csv(revised_dir / "static_summary.csv")
    revised_p3 = _read_csv(revised_dir / "p3_summary.csv")

    static_cmp = _compare_table(
        legacy_static,
        revised_static,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere"],
        value_cols=["mean_nsb", "mean_nci_comp"],
    )
    p3_cmp = _compare_table(
        legacy_p3,
        revised_p3,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere", "cell_persona_design"],
        value_cols=["mean_nsb", "mean_gcr", "mean_ssa", "mean_final_timestep"],
    )

    if not static_cmp.empty:
        for col in [c for c in static_cmp.columns if c.endswith("_delta")]:
            static_cmp[col] = static_cmp[col].map(_fmt_delta)
    if not p3_cmp.empty:
        for col in [c for c in p3_cmp.columns if c.endswith("_delta")]:
            p3_cmp[col] = p3_cmp[col].map(_fmt_delta)

    parts = [
        "# 人格修改后 B 实验与旧版对照",
        "",
        "## 静态阶段对照",
        "",
        _frame_to_markdown(static_cmp),
        "",
        "## P3 阶段对照",
        "",
        _frame_to_markdown(p3_cmp),
    ]
    return "\n".join(parts)


def build_persona_md(legacy_dir: Path, revised_dir: Path) -> str:
    legacy_static = _read_csv(legacy_dir / "static_summary.csv")
    legacy_p3 = _read_csv(legacy_dir / "p3_summary.csv")
    legacy_agent = _read_csv(legacy_dir / "p3_agent_persona_summary.csv")
    revised_static = _read_csv(revised_dir / "static_summary.csv")
    revised_p3 = _read_csv(revised_dir / "p3_summary.csv")
    revised_agent = _read_csv(revised_dir / "p3_agent_persona_summary.csv")

    static_cmp = _compare_table(
        legacy_static,
        revised_static,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere"],
        value_cols=["mean_nsb", "mean_nci_comp"],
    )
    p3_cmp = _compare_table(
        legacy_p3,
        revised_p3,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere", "cell_persona_design"],
        value_cols=["mean_nsb", "mean_gcr", "mean_ssa", "mean_final_timestep"],
    )
    agent_cmp = _compare_table(
        legacy_agent,
        revised_agent,
        keys=["scenario_name", "condition_name", "agent_persona_name", "chat_atmosphere"],
        value_cols=["mean_nsb", "mean_cb", "mean_sb", "mean_eb"],
    )

    for df in [static_cmp, p3_cmp, agent_cmp]:
        if not df.empty:
            for col in [c for c in df.columns if c.endswith("_delta")]:
                df[col] = df[col].map(_fmt_delta)

    parts = [
        "# 人格修改后 A 实验与旧版对照",
        "",
        "## 静态阶段对照",
        "",
        _frame_to_markdown(static_cmp),
        "",
        "## P3 整体对照",
        "",
        _frame_to_markdown(p3_cmp),
        "",
        "## P3 按人格拆分对照",
        "",
        _frame_to_markdown(agent_cmp),
    ]
    return "\n".join(parts)


def build_combined_md(legacy_dir: Path, revised_dir: Path) -> str:
    legacy_static = _read_csv(legacy_dir / "static_summary.csv")
    legacy_p3 = _read_csv(legacy_dir / "p3_summary.csv")
    legacy_agent = _read_csv(legacy_dir / "p3_agent_persona_summary.csv")
    revised_static = _read_csv(revised_dir / "static_summary.csv")
    revised_p3 = _read_csv(revised_dir / "p3_summary.csv")
    revised_agent = _read_csv(revised_dir / "p3_agent_persona_summary.csv")

    static_cmp = _compare_table(
        legacy_static,
        revised_static,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere"],
        value_cols=["mean_nsb", "mean_nci_comp"],
    )
    p3_cmp = _compare_table(
        legacy_p3,
        revised_p3,
        keys=["scenario_name", "condition_name", "persona_name", "chat_atmosphere", "cell_persona_design"],
        value_cols=["mean_nsb", "mean_gcr", "mean_ssa", "mean_final_timestep"],
    )
    agent_cmp = _compare_table(
        legacy_agent,
        revised_agent,
        keys=["scenario_name", "condition_name", "agent_persona_name", "chat_atmosphere"],
        value_cols=["mean_nsb", "mean_cb", "mean_sb", "mean_eb"],
    )

    for df in [static_cmp, p3_cmp, agent_cmp]:
        if not df.empty:
            for col in [c for c in df.columns if c.endswith("_delta")]:
                df[col] = df[col].map(_fmt_delta)

    parts = [
        "# 混合实验人格修改后与旧版对照",
        "",
        "## 静态阶段对照",
        "",
        _frame_to_markdown(static_cmp),
        "",
        "## P3 整体对照",
        "",
        _frame_to_markdown(p3_cmp),
        "",
        "## P3 按人格拆分对照",
        "",
        _frame_to_markdown(agent_cmp),
    ]
    return "\n".join(parts)


def main() -> None:
    args = parse_args()
    legacy_dir = LEGACY_DIRS[args.family]
    revised_dir = Path(args.new_results_dir)

    if args.family == "atmosphere_supplement":
        content = build_atmosphere_md(legacy_dir, revised_dir)
    elif args.family == "persona_supplement":
        content = build_persona_md(legacy_dir, revised_dir)
    else:
        content = build_combined_md(legacy_dir, revised_dir)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    print(output_path)


if __name__ == "__main__":
    main()
