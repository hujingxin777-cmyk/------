from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE = Path("/Users/hekakue/Desktop/负面信息选择/demo")
FIG_DIR = BASE / "data" / "final_figures"

PLATFORM_ORDER = ["P1", "P2", "P3"]
SCENARIO_LABELS = {
    "influenza_a": "Influenza A",
    "mycoplasma_pneumonia": "Mycoplasma Pneumonia",
}
ATMOS_LABELS = {
    "negative_leaning": "Negative leaning",
    "none": "None",
    "positive_leaning": "Positive leaning",
}
PERSONA_LABELS = {
    "risk_sensitive": "Risk sensitive",
    "authority_trusting": "Authority trusting",
    "neutral_prudent": "Neutral prudent",
}
COLORS = {
    "risk_sensitive": "#C65A46",
    "authority_trusting": "#4C78A8",
    "neutral_prudent": "#72B7B2",
    "negative_leaning": "#B63F3A",
    "none": "#6C7A89",
    "positive_leaning": "#4F8C61",
}
BASELINE_COLOR = "#222222"


def weighted_mean(group, value_col, weight_col):
    return (group[value_col] * group[weight_col]).sum() / group[weight_col].sum()


def apply_style():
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


def ensure_dir():
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_main_p1():
    df = pd.read_csv(BASE / "data" / "static_summary.csv")
    df = df[df["condition_name"] == "independent"].copy()
    df["platform"] = "P1"
    return df[["scenario_name", "platform", "mean_nsb"]]


def build_main_chain():
    static_df = pd.read_csv(BASE / "data" / "static_summary.csv")
    p3_df = pd.read_csv(BASE / "data" / "p3_summary.csv")

    static_df = static_df.copy()
    static_df["platform"] = static_df["condition_name"].map({"independent": "P1", "low_feedback": "P2"})
    static_df = static_df[["scenario_name", "platform", "mean_nsb"]]

    p3_df = p3_df.copy()
    p3_df["platform"] = "P3"
    p3_df = p3_df[["scenario_name", "platform", "mean_nsb"]]
    return pd.concat([static_df, p3_df], ignore_index=True)


def build_persona_chain():
    static_df = pd.read_csv(BASE / "data" / "supplements" / "persona_supplement" / "results" / "static_summary.csv")
    p3_df = pd.read_csv(BASE / "data" / "supplements" / "persona_supplement" / "results" / "p3_agent_persona_summary.csv")

    static_df = static_df.rename(columns={"persona_name": "group"})
    static_df["platform"] = static_df["condition_name"].map({"independent": "P1", "low_feedback": "P2"})
    static_df = static_df[["scenario_name", "group", "platform", "mean_nsb"]]

    p3_df = p3_df.rename(columns={"agent_persona_name": "group"})
    p3_df["platform"] = "P3"
    p3_df = p3_df[["scenario_name", "group", "platform", "mean_nsb"]]

    return pd.concat([static_df, p3_df], ignore_index=True)


def build_atmosphere_chain():
    p1_df = load_main_p1()
    static_df = pd.read_csv(BASE / "data" / "supplements" / "atmosphere_supplement" / "results" / "static_summary.csv")
    p3_df = pd.read_csv(BASE / "data" / "supplements" / "atmosphere_supplement" / "results" / "p3_summary.csv")

    groups = ["negative_leaning", "none", "positive_leaning"]
    p1_rows = []
    for _, row in p1_df.iterrows():
        for group in groups:
            p1_rows.append(
                {
                    "scenario_name": row["scenario_name"],
                    "group": group,
                    "platform": "P1",
                    "mean_nsb": row["mean_nsb"],
                }
            )
    p1_plot = pd.DataFrame(p1_rows)

    static_df["group"] = static_df["chat_atmosphere"]
    static_df["platform"] = "P2"
    static_plot = static_df[["scenario_name", "group", "platform", "mean_nsb"]]

    p3_df["group"] = p3_df["chat_atmosphere"]
    p3_df["platform"] = "P3"
    p3_plot = p3_df[["scenario_name", "group", "platform", "mean_nsb"]]

    return pd.concat([p1_plot, static_plot, p3_plot], ignore_index=True)


def build_combined_chain():
    persona_static = pd.read_csv(BASE / "data" / "supplements" / "persona_supplement" / "results" / "static_summary.csv")
    persona_p1 = persona_static[persona_static["condition_name"] == "independent"].copy()
    p1_agg = (
        persona_p1.groupby("scenario_name")
        .apply(lambda g: weighted_mean(g, "mean_nsb", "n_obs"), include_groups=False)
        .reset_index(name="mean_nsb")
    )
    groups = ["negative_leaning", "none", "positive_leaning"]
    p1_rows = []
    for _, row in p1_agg.iterrows():
        for group in groups:
            p1_rows.append(
                {
                    "scenario_name": row["scenario_name"],
                    "group": group,
                    "platform": "P1",
                    "mean_nsb": row["mean_nsb"],
                }
            )
    p1_plot = pd.DataFrame(p1_rows)

    combined_static = pd.read_csv(BASE / "data" / "supplements" / "combined_supplement" / "results" / "static_summary.csv")
    p2_agg = (
        combined_static.groupby(["scenario_name", "chat_atmosphere"])
        .apply(lambda g: weighted_mean(g, "mean_nsb", "n_obs"), include_groups=False)
        .reset_index(name="mean_nsb")
    )
    p2_agg = p2_agg.rename(columns={"chat_atmosphere": "group"})
    p2_agg["platform"] = "P2"

    p3_df = pd.read_csv(BASE / "data" / "supplements" / "combined_supplement" / "results" / "p3_summary.csv")
    p3_df["group"] = p3_df["chat_atmosphere"]
    p3_df["platform"] = "P3"
    p3_plot = p3_df[["scenario_name", "group", "platform", "mean_nsb"]]

    return pd.concat([p1_plot, p2_agg[["scenario_name", "group", "platform", "mean_nsb"]], p3_plot], ignore_index=True)


def annotate_points(ax, x_values, y_values, color):
    for x, y in zip(x_values, y_values):
        ax.text(x, y + 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=8.5, color=color)


def plot_chain(df, groups, title, subtitle, output_name, note=None, group_labels=None, baseline_df=None):
    apply_style()
    ensure_dir()

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    fig.patch.set_facecolor("white")

    for ax, scenario in zip(axes, ["influenza_a", "mycoplasma_pneumonia"]):
        sdf = df[df["scenario_name"] == scenario].copy()
        ax.set_facecolor("#FBF9F5")
        for spine in ax.spines.values():
            spine.set_color("#D5D9DE")
        ax.grid(axis="y", color="#E1E5EA", linewidth=0.8, alpha=0.8)
        ax.set_axisbelow(True)

        for group in groups:
            gdf = sdf[sdf["group"] == group].copy()
            gdf["platform"] = pd.Categorical(gdf["platform"], categories=PLATFORM_ORDER, ordered=True)
            gdf = gdf.sort_values("platform")
            xs = list(range(len(gdf)))
            ys = gdf["mean_nsb"].tolist()
            label = group_labels.get(group, group) if group_labels else group
            ax.plot(
                xs,
                ys,
                marker="o",
                linewidth=2.2,
                markersize=6,
                color=COLORS[group],
                label=label,
            )
            annotate_points(ax, xs, ys, COLORS[group])

        if baseline_df is not None:
            bdf = baseline_df[baseline_df["scenario_name"] == scenario].copy()
            bdf["platform"] = pd.Categorical(bdf["platform"], categories=PLATFORM_ORDER, ordered=True)
            bdf = bdf.sort_values("platform")
            bxs = list(range(len(bdf)))
            bys = bdf["mean_nsb"].tolist()
            ax.plot(
                bxs,
                bys,
                marker="o",
                linestyle="--",
                linewidth=2.0,
                markersize=5,
                color=BASELINE_COLOR,
                label="Main baseline",
                alpha=0.9,
            )
            for x, y in zip(bxs, bys):
                ax.text(x, y - 0.06, f"{y:.2f}", ha="center", va="top", fontsize=8, color=BASELINE_COLOR)

        ax.set_xticks(range(3), PLATFORM_ORDER, fontsize=10)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.0])
        ax.set_ylabel("Mean NSB", fontsize=10)
        ax.set_title(SCENARIO_LABELS[scenario], fontsize=12.5, fontweight="bold")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(groups), frameon=False, bbox_to_anchor=(0.5, 0.98))
    fig.suptitle(title, fontsize=16, fontweight="bold", y=1.04)
    fig.text(0.5, 0.95, subtitle, ha="center", fontsize=10.5, color="#5F6B77")
    if note:
        fig.text(0.5, 0.02, note, ha="center", fontsize=9.5, color="#7A6670")

    plt.tight_layout(rect=[0.02, 0.07, 0.98, 0.88])
    plt.savefig(FIG_DIR / output_name, bbox_inches="tight")
    plt.close(fig)


def main():
    main_chain = build_main_chain()

    persona_df = build_persona_chain()
    plot_chain(
        persona_df,
        groups=["risk_sensitive", "authority_trusting", "neutral_prudent"],
        group_labels=PERSONA_LABELS,
        title="A实验：人格异质性下的 P1-P2-P3 递进对比（含主实验基线）",
        subtitle="比较不同人格与主实验 baseline_open 在三平台中的负向选择偏向变化",
        output_name="A实验_P1P2P3人格递进图.png",
        note="虚线表示主实验 baseline_open 的三平台主链条，用作补充实验比较基线。",
        baseline_df=main_chain,
    )

    atmosphere_df = build_atmosphere_chain()
    plot_chain(
        atmosphere_df,
        groups=["negative_leaning", "none", "positive_leaning"],
        group_labels=ATMOS_LABELS,
        title="B实验：聊天氛围下的 P1-P2-P3 递进对比（含主实验基线）",
        subtitle="比较不同初始氛围与主实验 baseline_open 在三平台中的负向选择偏向变化",
        output_name="B实验_P1P2P3氛围递进图.png",
        note="三条氛围线在 P1 共用主实验 independent 基线；虚线是主实验 baseline_open 的完整三平台路径。",
        baseline_df=main_chain,
    )

    combined_df = build_combined_chain()
    plot_chain(
        combined_df,
        groups=["negative_leaning", "none", "positive_leaning"],
        group_labels=ATMOS_LABELS,
        title="混合实验：复杂条件下的 P1-P2-P3 递进对比（含主实验基线）",
        subtitle="在人格混合条件下，比较不同初始氛围与主实验 baseline_open 的整体负向选择偏向变化",
        output_name="混合实验_P1P2P3递进图.png",
        note="虚线表示主实验 baseline_open 主链条；混合实验的 P1 仍作为补充条件的共同起点来理解。",
        baseline_df=main_chain,
    )


if __name__ == "__main__":
    main()
