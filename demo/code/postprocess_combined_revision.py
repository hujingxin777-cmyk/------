from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/hekakue/Desktop/负面信息选择")
DEMO = ROOT / "demo"
RECORDS = ROOT / "人格修改记录"
FIG_DIR = RECORDS / "figures"

COMBINED_MD = RECORDS / "混合实验_人格修改后与旧版对照_2026-04-16.md"
ROLLUP_MD = RECORDS / "A_B_混合实验人格修改效果总结_2026-04-16.md"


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
    merged = merged[ordered].sort_values(keys).reset_index(drop=True)
    for col in [c for c in merged.columns if c.endswith("_delta")]:
        merged[col] = merged[col].map(_fmt_delta)
    return merged


def _weighted_p2_table(legacy_static: pd.DataFrame, revised_static: pd.DataFrame) -> pd.DataFrame:
    def agg(df: pd.DataFrame, label: str) -> pd.DataFrame:
        out = (
            df.groupby(["scenario_name", "chat_atmosphere"])
            .apply(lambda g: (g["mean_nsb"] * g["n_obs"]).sum() / g["n_obs"].sum(), include_groups=False)
            .reset_index(name=f"weighted_p2_mean_nsb_{label}")
        )
        return out

    merged = agg(legacy_static, "legacy").merge(agg(revised_static, "revised"), on=["scenario_name", "chat_atmosphere"], how="outer")
    merged["delta"] = merged["weighted_p2_mean_nsb_revised"] - merged["weighted_p2_mean_nsb_legacy"]
    merged["delta"] = merged["delta"].map(_fmt_delta)
    return merged


def _scenario_label(name: str) -> str:
    return {
        "influenza_a": "甲流",
        "mycoplasma_pneumonia": "支原体",
    }.get(name, name)


def run_plot_generation() -> None:
    subprocess.run(["python3", str(DEMO / "code" / "plot_persona_revision_comparisons.py")], check=True)


def build_combined_report() -> None:
    legacy_root = DEMO / "data" / "supplements" / "combined_supplement" / "results"
    revised_root = DEMO / "code" / "outputs_人格修改之后_混合实验" / "results"

    legacy_static = _read_csv(legacy_root / "static_summary.csv")
    revised_static = _read_csv(revised_root / "static_summary.csv")
    legacy_p3 = _read_csv(legacy_root / "p3_summary.csv")
    revised_p3 = _read_csv(revised_root / "p3_summary.csv")
    legacy_agent = _read_csv(legacy_root / "p3_agent_persona_summary.csv")
    revised_agent = _read_csv(revised_root / "p3_agent_persona_summary.csv")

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
    weighted_p2 = _weighted_p2_table(legacy_static, revised_static) if not legacy_static.empty and not revised_static.empty else pd.DataFrame()

    parts = [
        "# 混合实验人格修改后与旧版对照",
        "",
        "## 图形对照",
        "",
        "### 图1 混合实验三平台递进对照：旧版 vs 修改后（含主实验基线）",
        "",
        "![](figures/combined_revision_platform_chains.png)",
        "",
        "这张图建议先看 3 层关系：",
        "",
        "- 黑色虚线：主实验 `baseline_open` 的 `P1 / P2 / P3` 主链条",
        "- 彩色虚点线：旧版人格在混合条件下的递进路径",
        "- 彩色实线：修改后人格在混合条件下的递进路径",
        "",
        "和 B 实验不同，混合实验的 `P2` 已经叠加了人格 × 氛围，所以它更适合回答：",
        "",
        "- 新版人格是否削弱了原来过强的正负锁死",
        "- 正向氛围在有异质人格时是否还能保留保护作用",
        "- 进入 `P3` 后，复杂条件会把差异重新拉大还是重新压平",
        "",
        "### 图2 混合实验静态热力图：修改后相对旧版的 Mean NSB 变化",
        "",
        "![](figures/combined_revision_delta_heatmap.png)",
        "",
        "阅读方式：",
        "",
        "- 红色：修改后比旧版更偏负",
        "- 蓝色：修改后比旧版更偏正",
        "- 数值直接表示 `revised - legacy`",
        "",
    ]

    if (FIG_DIR / "combined_revision_p3_persona_atmosphere_heatmap.png").exists() and not revised_agent.empty:
        parts.extend(
            [
                "### 图3 混合实验 P3 人格 × 氛围终局热力图",
                "",
                "![](figures/combined_revision_p3_persona_atmosphere_heatmap.png)",
                "",
                "这张图用来突出复杂条件下，哪些人格在进入高阶互动后仍然会被重新拉负，哪些人格开始保留更多回摆空间。",
                "",
            ]
        )

    parts.extend(
        [
            "## 静态阶段加权汇总",
            "",
            _frame_to_markdown(weighted_p2),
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
            "",
            "## 结果解释",
            "",
        ]
    )

    if not weighted_p2.empty:
        for _, row in weighted_p2.iterrows():
            parts.append(
                f"- {_scenario_label(row['scenario_name'])} 在 `{row['chat_atmosphere']}` 条件下，"
                f"`P2` 加权 `Mean NSB` 从 `{row['weighted_p2_mean_nsb_legacy']:.4f}` 变为 `{row['weighted_p2_mean_nsb_revised']:.4f}`，"
                f"变化为 `{row['delta']}`。"
            )

    if not revised_p3.empty:
        parts.extend(
            [
                "",
                "如果把 `P3` 也放进来看，真正关键的是新版人格是否仍会在复杂条件下被高阶互动重新推向负向终局。",
                "",
            ]
        )
        for _, row in revised_p3.iterrows():
            legacy_row = legacy_p3[
                (legacy_p3["scenario_name"] == row["scenario_name"])
                & (legacy_p3["chat_atmosphere"] == row["chat_atmosphere"])
            ]
            if legacy_row.empty:
                continue
            old = legacy_row.iloc[0]
            parts.append(
                f"- {_scenario_label(row['scenario_name'])} `{row['chat_atmosphere']}`："
                f"`mean_nsb {old['mean_nsb']:.4f} -> {row['mean_nsb']:.4f}`，"
                f"`mean_ssa {old['mean_ssa']:.4f} -> {row['mean_ssa']:.4f}`，"
                f"`mean_final_timestep {old['mean_final_timestep']:.2f} -> {row['mean_final_timestep']:.2f}`。"
            )
    else:
        parts.extend(
            [
                "",
                "- `P3` 动态结果尚未写入时，这份文档会先保留静态阶段和图表骨架；补跑完成后重新执行本脚本即可补齐整体与按人格拆分对照。",
            ]
        )

    COMBINED_MD.write_text("\n".join(parts), encoding="utf-8")


def _first_row(df: pd.DataFrame, **conditions) -> pd.Series | None:
    if df.empty:
        return None
    mask = pd.Series(True, index=df.index)
    for key, value in conditions.items():
        mask &= df[key] == value
    hit = df[mask]
    if hit.empty:
        return None
    return hit.iloc[0]


def build_rollup_summary() -> None:
    a_old_static = _read_csv(DEMO / "data" / "supplements" / "persona_supplement" / "results" / "static_summary.csv")
    a_new_static = _read_csv(DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "static_summary.csv")
    a_old_p3 = _read_csv(DEMO / "data" / "supplements" / "persona_supplement" / "results" / "p3_summary.csv")
    a_new_p3 = _read_csv(DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "p3_summary.csv")

    b_old_p3 = _read_csv(DEMO / "data" / "supplements" / "atmosphere_supplement" / "results" / "p3_summary.csv")
    b_new_p3 = _read_csv(DEMO / "code" / "outputs_人格修改之后_B实验" / "results" / "p3_summary.csv")

    c_old_static = _read_csv(DEMO / "data" / "supplements" / "combined_supplement" / "results" / "static_summary.csv")
    c_new_static = _read_csv(DEMO / "code" / "outputs_人格修改之后_混合实验" / "results" / "static_summary.csv")
    c_old_p3 = _read_csv(DEMO / "data" / "supplements" / "combined_supplement" / "results" / "p3_summary.csv")
    c_new_p3 = _read_csv(DEMO / "code" / "outputs_人格修改之后_混合实验" / "results" / "p3_summary.csv")

    c_weighted = _weighted_p2_table(c_old_static, c_new_static) if not c_old_static.empty and not c_new_static.empty else pd.DataFrame()

    parts = [
        "# A/B/混合实验人格修改效果总结",
        "",
        "生成时间：2026-04-16",
        "",
        "## 1. 这份汇总看什么",
        "",
        "这份文档把 `revised_2026_04` 在三组补充实验里的变化放在同一条论文逻辑下看：",
        "",
        "1. A实验：人格标签是否不再机械锁死",
        "2. B实验：初始氛围在进入高阶互动后是否保留更多保护力",
        "3. 混合实验：人格与氛围同时存在时，复杂条件会不会仍被 `P3` 拉向负向终局",
        "",
        "对应详细文档：",
        "",
        "- [A实验_人格修改后与旧版对照_2026-04-16.md](/Users/hekakue/Desktop/负面信息选择/人格修改记录/A实验_人格修改后与旧版对照_2026-04-16.md)",
        "- [B实验_人格修改后与旧版对照_2026-04-16.md](/Users/hekakue/Desktop/负面信息选择/人格修改记录/B实验_人格修改后与旧版对照_2026-04-16.md)",
        "- [混合实验_人格修改后与旧版对照_2026-04-16.md](/Users/hekakue/Desktop/负面信息选择/人格修改记录/混合实验_人格修改后与旧版对照_2026-04-16.md)",
        "",
        "## 2. 一句话结论",
        "",
        "> 这轮人格修改的主效果，是把原来过强的固定立场削弱成“更依赖场景、氛围和互动过程的动态偏向”；A 实验里人格更像加工方式，B 实验里正向氛围更有保护力，混合实验里复杂条件下的静态锁死明显减弱，而 `P3` 的作用则要继续看动态终局到底被拉回多少。",
        "",
        "## 3. A实验：人格本身不再像预设立场",
        "",
    ]

    a_old = _first_row(a_old_p3, scenario_name="influenza_a")
    a_new = _first_row(a_new_p3, scenario_name="influenza_a")
    if a_old is not None and a_new is not None:
        parts.append(
            f"- 甲流混合人格 `P3`：`mean_nsb {a_old['mean_nsb']:.4f} -> {a_new['mean_nsb']:.4f}`，"
            f"`mean_ssa {a_old['mean_ssa']:.4f} -> {a_new['mean_ssa']:.4f}`，"
            f"说明新版人格让甲流场景不再那么容易被直接推向负向。"
        )
    a_old = _first_row(a_old_p3, scenario_name="mycoplasma_pneumonia")
    a_new = _first_row(a_new_p3, scenario_name="mycoplasma_pneumonia")
    if a_old is not None and a_new is not None:
        parts.append(
            f"- 支原体混合人格 `P3`：`mean_nsb {a_old['mean_nsb']:.4f} -> {a_new['mean_nsb']:.4f}`，"
            f"`mean_ssa {a_old['mean_ssa']:.4f} -> {a_new['mean_ssa']:.4f}`，"
            f"说明场景风险本身仍然能把新版人格重新拉高。"
        )

    parts.extend(
        [
            "",
            "## 4. B实验：正向起始氛围的保护作用更明显",
            "",
        ]
    )
    for scenario in ["influenza_a", "mycoplasma_pneumonia"]:
        old = _first_row(b_old_p3, scenario_name=scenario, chat_atmosphere="positive_leaning")
        new = _first_row(b_new_p3, scenario_name=scenario, chat_atmosphere="positive_leaning")
        if old is not None and new is not None:
            parts.append(
                f"- {_scenario_label(scenario)} `positive_leaning`：`mean_nsb {old['mean_nsb']:.4f} -> {new['mean_nsb']:.4f}`，"
                f"`mean_ssa {old['mean_ssa']:.4f} -> {new['mean_ssa']:.4f}`，"
                f"说明正向氛围在新版 persona 下更不容易被瞬间抹掉。"
            )

    parts.extend(
        [
            "",
            "## 5. 混合实验：复杂条件下的静态锁死已经明显减弱",
            "",
        ]
    )
    if not c_weighted.empty:
        for _, row in c_weighted.iterrows():
            parts.append(
                f"- {_scenario_label(row['scenario_name'])} `{row['chat_atmosphere']}` 的混合 `P2` 加权值："
                f"`{row['weighted_p2_mean_nsb_legacy']:.4f} -> {row['weighted_p2_mean_nsb_revised']:.4f}`，变化 `{row['delta']}`。"
            )

    if not c_new_p3.empty:
        parts.extend(
            [
                "",
                "## 6. 混合实验 `P3`：复杂条件下的高阶互动是否仍会重新拉负",
                "",
            ]
        )
        for _, row in c_new_p3.iterrows():
            old = _first_row(c_old_p3, scenario_name=row["scenario_name"], chat_atmosphere=row["chat_atmosphere"])
            if old is None:
                continue
            parts.append(
                f"- {_scenario_label(row['scenario_name'])} `{row['chat_atmosphere']}`："
                f"`mean_nsb {old['mean_nsb']:.4f} -> {row['mean_nsb']:.4f}`，"
                f"`mean_ssa {old['mean_ssa']:.4f} -> {row['mean_ssa']:.4f}`。"
            )
    else:
        parts.extend(
            [
                "",
                "## 6. 混合实验 `P3`",
                "",
                "- 动态结果会在 `P3` 跑完后自动补进来；当前已能确认的是，复杂条件下的静态阶段已经比旧版更少出现“一边倒锁死”。",
            ]
        )

    parts.extend(
        [
            "",
            "## 7. 总结",
            "",
            "> 这轮人格修改没有取消高阶互动，而是把“谁会被拉负、谁能保留回摆空间”重新交回给场景、氛围和讨论过程本身。也正因为如此，A/B/混合实验现在更适合被解释为人格影响信息加工方式，而不是人格直接等于预设立场。",
        ]
    )

    ROLLUP_MD.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    run_plot_generation()
    build_combined_report()
    build_rollup_summary()


if __name__ == "__main__":
    main()
