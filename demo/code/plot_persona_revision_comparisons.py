from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path("/Users/hekakue/Desktop/负面信息选择")
DEMO = ROOT / "demo"
FIG_DIR = ROOT / "人格修改记录" / "figures"

PLATFORM_ORDER = ["P1", "P2", "P3"]
SCENARIOS = ["influenza_a", "mycoplasma_pneumonia"]
SCENARIO_LABELS = {
    "influenza_a": "Influenza A",
    "mycoplasma_pneumonia": "Mycoplasma Pneumonia",
}
PERSONA_LABELS = {
    "risk_sensitive": "Risk sensitive",
    "authority_trusting": "Authority trusting",
    "neutral_prudent": "Neutral prudent",
}
ATMOS_LABELS = {
    "negative_leaning": "Negative leaning",
    "none": "None",
    "positive_leaning": "Positive leaning",
}
PERSONA_COLORS = {
    "risk_sensitive": "#C65A46",
    "authority_trusting": "#4C78A8",
    "neutral_prudent": "#72B7B2",
}
ATMOS_COLORS = {
    "negative_leaning": "#B63F3A",
    "none": "#6C7A89",
    "positive_leaning": "#4F8C61",
}
BASELINE_COLOR = "#222222"


def apply_style() -> None:
    plt.style.use("default")
    plt.rcParams["font.sans-serif"] = [
        "PingFang SC",
        "Arial Unicode MS",
        "Hiragino Sans GB",
        "SimHei",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 180


def ensure_dir() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_main_chain() -> pd.DataFrame:
    static_df = pd.read_csv(DEMO / "data" / "static_summary.csv")
    p3_df = pd.read_csv(DEMO / "data" / "p3_summary.csv")

    static_df = static_df.copy()
    static_df["platform"] = static_df["condition_name"].map({"independent": "P1", "low_feedback": "P2"})
    static_df = static_df[["scenario_name", "platform", "mean_nsb"]]

    p3_df = p3_df.copy()
    p3_df["platform"] = "P3"
    p3_df = p3_df[["scenario_name", "platform", "mean_nsb"]]
    return pd.concat([static_df, p3_df], ignore_index=True)


def load_a_revision_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    legacy_static = pd.read_csv(DEMO / "data" / "supplements" / "persona_supplement" / "results" / "static_summary.csv")
    legacy_p3 = pd.read_csv(DEMO / "data" / "supplements" / "persona_supplement" / "results" / "p3_agent_persona_summary.csv")
    revised_static = pd.read_csv(DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "static_summary.csv")
    revised_p3 = pd.read_csv(DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "p3_agent_persona_summary.csv")

    def build(static_df: pd.DataFrame, p3_df: pd.DataFrame, version: str) -> pd.DataFrame:
        static_df = static_df.rename(columns={"persona_name": "group"}).copy()
        static_df["platform"] = static_df["condition_name"].map({"independent": "P1", "low_feedback": "P2"})
        static_df["version"] = version
        static_df = static_df[["scenario_name", "group", "platform", "mean_nsb", "version"]]

        p3_df = p3_df.rename(columns={"agent_persona_name": "group"}).copy()
        p3_df["platform"] = "P3"
        p3_df["version"] = version
        p3_df = p3_df[["scenario_name", "group", "platform", "mean_nsb", "version"]]
        return pd.concat([static_df, p3_df], ignore_index=True)

    legacy = build(legacy_static, legacy_p3, "legacy")
    revised = build(revised_static, revised_p3, "revised")
    return legacy, revised


def load_b_revision_data(main_chain: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    legacy_static = pd.read_csv(DEMO / "data" / "supplements" / "atmosphere_supplement" / "results" / "static_summary.csv")
    legacy_p3 = pd.read_csv(DEMO / "data" / "supplements" / "atmosphere_supplement" / "results" / "p3_summary.csv")
    revised_static = pd.read_csv(DEMO / "code" / "outputs_人格修改之后_B实验" / "results" / "static_summary.csv")
    revised_p3 = pd.read_csv(DEMO / "code" / "outputs_人格修改之后_B实验" / "results" / "p3_summary.csv")

    p1 = main_chain[main_chain["platform"] == "P1"].copy()
    atmos = ["negative_leaning", "none", "positive_leaning"]

    def build(static_df: pd.DataFrame, p3_df: pd.DataFrame, version: str) -> pd.DataFrame:
        p1_rows = []
        for _, row in p1.iterrows():
            for atm in atmos:
                p1_rows.append(
                    {
                        "scenario_name": row["scenario_name"],
                        "group": atm,
                        "platform": "P1",
                        "mean_nsb": row["mean_nsb"],
                        "version": version,
                    }
                )
        p1_df = pd.DataFrame(p1_rows)

        static_df = static_df.copy()
        static_df["group"] = static_df["chat_atmosphere"]
        static_df["platform"] = "P2"
        static_df["version"] = version
        static_df = static_df[["scenario_name", "group", "platform", "mean_nsb", "version"]]

        p3_df = p3_df.copy()
        p3_df["group"] = p3_df["chat_atmosphere"]
        p3_df["platform"] = "P3"
        p3_df["version"] = version
        p3_df = p3_df[["scenario_name", "group", "platform", "mean_nsb", "version"]]
        return pd.concat([p1_df, static_df, p3_df], ignore_index=True)

    legacy = build(legacy_static, legacy_p3, "legacy")
    revised = build(revised_static, revised_p3, "revised")
    return legacy, revised


def _safe_read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _weighted_mean(group: pd.DataFrame, value_col: str, weight_col: str) -> float:
    return float((group[value_col] * group[weight_col]).sum() / group[weight_col].sum())


def load_combined_revision_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    legacy_persona_static = pd.read_csv(DEMO / "data" / "supplements" / "persona_supplement" / "results" / "static_summary.csv")
    revised_persona_static = pd.read_csv(DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "static_summary.csv")
    legacy_static = pd.read_csv(DEMO / "data" / "supplements" / "combined_supplement" / "results" / "static_summary.csv")
    legacy_p3 = pd.read_csv(DEMO / "data" / "supplements" / "combined_supplement" / "results" / "p3_summary.csv")
    legacy_agent = pd.read_csv(DEMO / "data" / "supplements" / "combined_supplement" / "results" / "p3_agent_persona_summary.csv")

    revised_root = DEMO / "code" / "outputs_人格修改之后_混合实验" / "results"
    revised_static = _safe_read_csv(revised_root / "static_summary.csv")
    revised_p3 = _safe_read_csv(revised_root / "p3_summary.csv")
    revised_agent = _safe_read_csv(revised_root / "p3_agent_persona_summary.csv")

    atmos = ["negative_leaning", "none", "positive_leaning"]

    def build_p1(persona_static: pd.DataFrame) -> pd.DataFrame:
        p1 = persona_static[persona_static["condition_name"] == "independent"].copy()
        p1_agg = (
            p1.groupby("scenario_name")
            .apply(lambda g: _weighted_mean(g, "mean_nsb", "n_obs"), include_groups=False)
            .reset_index(name="mean_nsb")
        )
        rows = []
        for _, row in p1_agg.iterrows():
            for atm in atmos:
                rows.append(
                    {
                        "scenario_name": row["scenario_name"],
                        "group": atm,
                        "platform": "P1",
                        "mean_nsb": row["mean_nsb"],
                    }
                )
        return pd.DataFrame(rows)

    def build_chain(p1_plot: pd.DataFrame, static_df: pd.DataFrame, p3_df: pd.DataFrame, version: str) -> pd.DataFrame:
        parts = [p1_plot.assign(version=version)]
        if not static_df.empty:
            p2 = (
                static_df.groupby(["scenario_name", "chat_atmosphere"])
                .apply(lambda g: _weighted_mean(g, "mean_nsb", "n_obs"), include_groups=False)
                .reset_index(name="mean_nsb")
                .rename(columns={"chat_atmosphere": "group"})
            )
            p2["platform"] = "P2"
            p2["version"] = version
            parts.append(p2[["scenario_name", "group", "platform", "mean_nsb", "version"]])
        if not p3_df.empty:
            p3 = p3_df.copy()
            p3["group"] = p3["chat_atmosphere"]
            p3["platform"] = "P3"
            p3["version"] = version
            parts.append(p3[["scenario_name", "group", "platform", "mean_nsb", "version"]])
        return pd.concat(parts, ignore_index=True)

    legacy_chain = build_chain(build_p1(legacy_persona_static), legacy_static, legacy_p3, "legacy")
    revised_chain = build_chain(build_p1(revised_persona_static), revised_static, revised_p3, "revised")
    return legacy_chain, revised_chain, legacy_static, revised_static, legacy_agent, revised_agent


def annotate_points(ax, xs: list[int], ys: list[float], color: str, dy: float = 0.03) -> None:
    for x, y in zip(xs, ys):
        ax.text(x, y + dy, f"{y:.2f}", ha="center", va="bottom", fontsize=8, color=color)


def plot_a_chain(legacy: pd.DataFrame, revised: pd.DataFrame, main_chain: pd.DataFrame) -> Path:
    apply_style()
    ensure_dir()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    fig.patch.set_facecolor("white")

    groups = ["risk_sensitive", "authority_trusting", "neutral_prudent"]
    for ax, scenario in zip(axes, SCENARIOS):
        ax.set_facecolor("#FBF9F5")
        for spine in ax.spines.values():
            spine.set_color("#D5D9DE")
        ax.grid(axis="y", color="#E1E5EA", linewidth=0.8, alpha=0.8)
        ax.set_axisbelow(True)

        bdf = main_chain[main_chain["scenario_name"] == scenario].copy()
        bdf["platform"] = pd.Categorical(bdf["platform"], categories=PLATFORM_ORDER, ordered=True)
        bdf = bdf.sort_values("platform")
        bxs = list(range(len(bdf)))
        bys = bdf["mean_nsb"].tolist()
        ax.plot(bxs, bys, marker="o", linestyle="--", linewidth=2.1, markersize=5, color=BASELINE_COLOR, label="Main baseline")

        for group in groups:
            color = PERSONA_COLORS[group]
            for version, linestyle, alpha, suffix in [("legacy", ":", 0.95, "(Legacy)"), ("revised", "-", 1.0, "(Revised)")]:
                source = legacy if version == "legacy" else revised
                gdf = source[(source["scenario_name"] == scenario) & (source["group"] == group)].copy()
                gdf["platform"] = pd.Categorical(gdf["platform"], categories=PLATFORM_ORDER, ordered=True)
                gdf = gdf.sort_values("platform")
                xs = list(range(len(gdf)))
                ys = gdf["mean_nsb"].tolist()
                ax.plot(xs, ys, marker="o", linestyle=linestyle, linewidth=2.0 if version == "revised" else 1.8, markersize=5, color=color, alpha=alpha, label=f"{PERSONA_LABELS[group]} {suffix}")
                if version == "revised":
                    annotate_points(ax, xs, ys, color)

        ax.set_xticks(range(3), PLATFORM_ORDER, fontsize=10)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
        ax.set_ylabel("Mean NSB", fontsize=10)
        ax.set_title(SCENARIO_LABELS[scenario], fontsize=12.5, fontweight="bold")

    handles, labels = axes[0].get_legend_handles_labels()
    seen = set()
    filtered_h = []
    filtered_l = []
    for h, l in zip(handles, labels):
        if l not in seen:
            filtered_h.append(h)
            filtered_l.append(l)
            seen.add(l)
    fig.legend(filtered_h, filtered_l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("A实验：人格修改前后 P1-P2-P3 递进对比（含主实验基线）", fontsize=16, fontweight="bold", y=1.08)
    fig.text(0.5, 0.98, "实线为修改后人格，虚点线为旧版人格，黑色虚线为主实验 baseline_open 主链条", ha="center", fontsize=10.5, color="#5F6B77")
    plt.tight_layout(rect=[0.02, 0.06, 0.98, 0.90])
    out = FIG_DIR / "a_revision_platform_chains.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_b_chain(legacy: pd.DataFrame, revised: pd.DataFrame, main_chain: pd.DataFrame) -> Path:
    apply_style()
    ensure_dir()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    fig.patch.set_facecolor("white")

    groups = ["negative_leaning", "none", "positive_leaning"]
    for ax, scenario in zip(axes, SCENARIOS):
        ax.set_facecolor("#FBF9F5")
        for spine in ax.spines.values():
            spine.set_color("#D5D9DE")
        ax.grid(axis="y", color="#E1E5EA", linewidth=0.8, alpha=0.8)
        ax.set_axisbelow(True)

        bdf = main_chain[main_chain["scenario_name"] == scenario].copy()
        bdf["platform"] = pd.Categorical(bdf["platform"], categories=PLATFORM_ORDER, ordered=True)
        bdf = bdf.sort_values("platform")
        bxs = list(range(len(bdf)))
        bys = bdf["mean_nsb"].tolist()
        ax.plot(bxs, bys, marker="o", linestyle="--", linewidth=2.1, markersize=5, color=BASELINE_COLOR, label="Main baseline")

        for group in groups:
            color = ATMOS_COLORS[group]
            for version, linestyle, suffix in [("legacy", ":", "(Legacy)"), ("revised", "-", "(Revised)")]:
                source = legacy if version == "legacy" else revised
                gdf = source[(source["scenario_name"] == scenario) & (source["group"] == group)].copy()
                gdf["platform"] = pd.Categorical(gdf["platform"], categories=PLATFORM_ORDER, ordered=True)
                gdf = gdf.sort_values("platform")
                xs = list(range(len(gdf)))
                ys = gdf["mean_nsb"].tolist()
                ax.plot(xs, ys, marker="o", linestyle=linestyle, linewidth=2.0 if version == "revised" else 1.8, markersize=5, color=color, label=f"{ATMOS_LABELS[group]} {suffix}")
                if version == "revised":
                    annotate_points(ax, xs, ys, color)

        ax.set_xticks(range(3), PLATFORM_ORDER, fontsize=10)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
        ax.set_ylabel("Mean NSB", fontsize=10)
        ax.set_title(SCENARIO_LABELS[scenario], fontsize=12.5, fontweight="bold")

    handles, labels = axes[0].get_legend_handles_labels()
    seen = set()
    filtered_h = []
    filtered_l = []
    for h, l in zip(handles, labels):
        if l not in seen:
            filtered_h.append(h)
            filtered_l.append(l)
            seen.add(l)
    fig.legend(filtered_h, filtered_l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("B实验：人格修改前后 P1-P2-P3 递进对比（含主实验基线）", fontsize=16, fontweight="bold", y=1.08)
    fig.text(0.5, 0.98, "P1 共用主实验基线；实线为修改后人格，虚点线为旧版人格，黑色虚线为主实验主链条", ha="center", fontsize=10.5, color="#5F6B77")
    plt.tight_layout(rect=[0.02, 0.06, 0.98, 0.90])
    out = FIG_DIR / "b_revision_platform_chains.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_a_delta_heatmap(legacy: pd.DataFrame, revised: pd.DataFrame) -> Path:
    apply_style()
    ensure_dir()
    merged = legacy.merge(revised, on=["scenario_name", "group", "platform"], suffixes=("_legacy", "_revised"))
    merged["delta"] = merged["mean_nsb_revised"] - merged["mean_nsb_legacy"]
    merged["col"] = merged["scenario_name"].map({"influenza_a": "Influenza", "mycoplasma_pneumonia": "Mycoplasma"}) + "-" + merged["platform"]
    pivot = merged.pivot(index="group", columns="col", values="delta").reindex(
        index=["risk_sensitive", "neutral_prudent", "authority_trusting"],
        columns=["Influenza-P1", "Influenza-P2", "Influenza-P3", "Mycoplasma-P1", "Mycoplasma-P2", "Mycoplasma-P3"],
    )

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    im = ax.imshow(pivot.values, cmap="RdBu_r", aspect="auto", vmin=-0.5, vmax=0.5)
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(list(pivot.columns), rotation=20, ha="right")
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(["Risk sensitive", "Neutral prudent", "Authority trusting"])
    ax.set_title("A实验：人格修改后相对旧版的 Mean NSB 变化热力图", loc="left", fontweight="bold")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = float(pivot.iloc[i, j])
            ax.text(j, i, f"{value:+.2f}", ha="center", va="center", fontsize=10, fontweight="bold")
    fig.colorbar(im, ax=ax, label="Revised - Legacy")
    fig.tight_layout()
    out = FIG_DIR / "a_revision_delta_heatmap.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_b_delta_heatmap(legacy: pd.DataFrame, revised: pd.DataFrame) -> Path:
    apply_style()
    ensure_dir()
    merged = legacy.merge(revised, on=["scenario_name", "group", "platform"], suffixes=("_legacy", "_revised"))
    merged = merged[merged["platform"].isin(["P2", "P3"])].copy()
    merged["delta"] = merged["mean_nsb_revised"] - merged["mean_nsb_legacy"]
    merged["col"] = merged["scenario_name"].map({"influenza_a": "Influenza", "mycoplasma_pneumonia": "Mycoplasma"}) + "-" + merged["platform"]
    pivot = merged.pivot(index="group", columns="col", values="delta").reindex(
        index=["negative_leaning", "none", "positive_leaning"],
        columns=["Influenza-P2", "Influenza-P3", "Mycoplasma-P2", "Mycoplasma-P3"],
    )

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    im = ax.imshow(pivot.values, cmap="RdBu_r", aspect="auto", vmin=-0.25, vmax=0.25)
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(list(pivot.columns))
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(["Negative leaning", "None", "Positive leaning"])
    ax.set_title("B实验：人格修改后相对旧版的 Mean NSB 变化热力图", loc="left", fontweight="bold")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = float(pivot.iloc[i, j])
            ax.text(j, i, f"{value:+.2f}", ha="center", va="center", fontsize=10, fontweight="bold")
    fig.colorbar(im, ax=ax, label="Revised - Legacy")
    fig.tight_layout()
    out = FIG_DIR / "b_revision_delta_heatmap.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_combined_chain(legacy: pd.DataFrame, revised: pd.DataFrame, main_chain: pd.DataFrame) -> Path:
    apply_style()
    ensure_dir()
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    fig.patch.set_facecolor("white")

    groups = ["negative_leaning", "none", "positive_leaning"]
    for ax, scenario in zip(axes, SCENARIOS):
        ax.set_facecolor("#FBF9F5")
        for spine in ax.spines.values():
            spine.set_color("#D5D9DE")
        ax.grid(axis="y", color="#E1E5EA", linewidth=0.8, alpha=0.8)
        ax.set_axisbelow(True)

        bdf = main_chain[main_chain["scenario_name"] == scenario].copy()
        bdf["platform"] = pd.Categorical(bdf["platform"], categories=PLATFORM_ORDER, ordered=True)
        bdf = bdf.sort_values("platform")
        bxs = list(range(len(bdf)))
        bys = bdf["mean_nsb"].tolist()
        ax.plot(bxs, bys, marker="o", linestyle="--", linewidth=2.1, markersize=5, color=BASELINE_COLOR, label="Main baseline")

        for group in groups:
            color = ATMOS_COLORS[group]
            for version, linestyle, suffix in [("legacy", ":", "(Legacy)"), ("revised", "-", "(Revised)")]:
                source = legacy if version == "legacy" else revised
                gdf = source[(source["scenario_name"] == scenario) & (source["group"] == group)].copy()
                gdf["platform"] = pd.Categorical(gdf["platform"], categories=PLATFORM_ORDER, ordered=True)
                gdf = gdf.sort_values("platform")
                xs = [PLATFORM_ORDER.index(p) for p in gdf["platform"].tolist()]
                ys = gdf["mean_nsb"].tolist()
                ax.plot(xs, ys, marker="o", linestyle=linestyle, linewidth=2.0 if version == "revised" else 1.8, markersize=5, color=color, label=f"{ATMOS_LABELS[group]} {suffix}")
                if version == "revised":
                    annotate_points(ax, xs, ys, color)

        ax.set_xticks(range(3), PLATFORM_ORDER, fontsize=10)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
        ax.set_ylabel("Mean NSB", fontsize=10)
        ax.set_title(SCENARIO_LABELS[scenario], fontsize=12.5, fontweight="bold")

    handles, labels = axes[0].get_legend_handles_labels()
    seen = set()
    filtered_h = []
    filtered_l = []
    for h, l in zip(handles, labels):
        if l not in seen:
            filtered_h.append(h)
            filtered_l.append(l)
            seen.add(l)
    fig.legend(filtered_h, filtered_l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("混合实验：人格修改前后 P1-P2-P3 递进对比（含主实验基线）", fontsize=16, fontweight="bold", y=1.08)
    fig.text(0.5, 0.98, "P1 采用 A实验的人格基线加权；P2 为混合实验静态人格×氛围加权结果；若未补跑 P3，修改后曲线会暂时停在 P2", ha="center", fontsize=10.2, color="#5F6B77")
    plt.tight_layout(rect=[0.02, 0.06, 0.98, 0.90])
    out = FIG_DIR / "combined_revision_platform_chains.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_combined_delta_heatmap(legacy_static: pd.DataFrame, revised_static: pd.DataFrame) -> Path | None:
    if legacy_static.empty or revised_static.empty:
        return None
    apply_style()
    ensure_dir()
    merged = legacy_static.merge(
        revised_static,
        on=["scenario_name", "condition_name", "persona_name", "chat_atmosphere"],
        suffixes=("_legacy", "_revised"),
    )
    merged["delta"] = merged["mean_nsb_revised"] - merged["mean_nsb_legacy"]
    merged["col"] = merged["scenario_name"].map({"influenza_a": "Influenza", "mycoplasma_pneumonia": "Mycoplasma"}) + "-" + merged["chat_atmosphere"].map(
        {"negative_leaning": "Neg", "none": "None", "positive_leaning": "Pos"}
    )
    pivot = merged.pivot(index="persona_name", columns="col", values="delta").reindex(
        index=["risk_sensitive", "neutral_prudent", "authority_trusting"],
        columns=["Influenza-Neg", "Influenza-None", "Influenza-Pos", "Mycoplasma-Neg", "Mycoplasma-None", "Mycoplasma-Pos"],
    )

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    im = ax.imshow(pivot.values, cmap="RdBu_r", aspect="auto", vmin=-1.0, vmax=1.0)
    ax.set_xticks(range(pivot.shape[1]))
    ax.set_xticklabels(list(pivot.columns), rotation=20, ha="right")
    ax.set_yticks(range(pivot.shape[0]))
    ax.set_yticklabels(["Risk sensitive", "Neutral prudent", "Authority trusting"])
    ax.set_title("混合实验：静态阶段人格 × 氛围条件下 Mean NSB 变化热力图", loc="left", fontweight="bold")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = float(pivot.iloc[i, j])
            ax.text(j, i, f"{value:+.2f}", ha="center", va="center", fontsize=10, fontweight="bold")
    fig.colorbar(im, ax=ax, label="Revised - Legacy")
    fig.tight_layout()
    out = FIG_DIR / "combined_revision_delta_heatmap.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_combined_p3_delta_heatmap(legacy_agent: pd.DataFrame, revised_agent: pd.DataFrame) -> Path | None:
    if legacy_agent.empty or revised_agent.empty:
        return None
    apply_style()
    ensure_dir()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), sharey=True)
    fig.patch.set_facecolor("white")
    persona_order = ["risk_sensitive", "neutral_prudent", "authority_trusting"]
    atmos_order = ["negative_leaning", "none", "positive_leaning"]
    persona_labels = ["Risk sensitive", "Neutral prudent", "Authority trusting"]
    atmos_labels = ["Negative", "None", "Positive"]

    merged = legacy_agent.merge(
        revised_agent,
        on=["scenario_name", "condition_name", "agent_persona_name", "chat_atmosphere"],
        suffixes=("_legacy", "_revised"),
    )
    merged["delta"] = merged["mean_nsb_revised"] - merged["mean_nsb_legacy"]

    for ax, scenario in zip(axes, SCENARIOS):
        sdf = merged[merged["scenario_name"] == scenario].copy()
        pivot = sdf.pivot(index="agent_persona_name", columns="chat_atmosphere", values="delta").reindex(index=persona_order, columns=atmos_order)
        im = ax.imshow(pivot.values, cmap="RdBu_r", aspect="auto", vmin=-0.75, vmax=0.75)
        ax.set_xticks(range(len(atmos_order)))
        ax.set_xticklabels(atmos_labels)
        ax.set_yticks(range(len(persona_order)))
        ax.set_yticklabels(persona_labels)
        ax.set_title(SCENARIO_LABELS[scenario], fontweight="bold")
        for i in range(pivot.shape[0]):
            for j in range(pivot.shape[1]):
                value = float(pivot.iloc[i, j])
                ax.text(j, i, f"{value:+.2f}", ha="center", va="center", fontsize=10, fontweight="bold")
    fig.colorbar(im, ax=axes, label="Revised - Legacy")
    fig.suptitle("混合实验：P3 人格 × 氛围终局 Mean NSB 变化热力图", fontsize=15, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = FIG_DIR / "combined_revision_p3_persona_atmosphere_heatmap.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> None:
    main_chain = load_main_chain()
    a_legacy, a_revised = load_a_revision_data()
    b_legacy, b_revised = load_b_revision_data(main_chain)
    c_legacy, c_revised, c_legacy_static, c_revised_static, c_legacy_agent, c_revised_agent = load_combined_revision_data()
    plot_a_chain(a_legacy, a_revised, main_chain)
    plot_b_chain(b_legacy, b_revised, main_chain)
    plot_a_delta_heatmap(a_legacy, a_revised)
    plot_b_delta_heatmap(b_legacy, b_revised)
    plot_combined_chain(c_legacy, c_revised, main_chain)
    plot_combined_delta_heatmap(c_legacy_static, c_revised_static)
    plot_combined_p3_delta_heatmap(c_legacy_agent, c_revised_agent)


if __name__ == "__main__":
    main()
