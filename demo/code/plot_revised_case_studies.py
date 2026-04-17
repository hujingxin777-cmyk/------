from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path("/Users/hekakue/Desktop/负面信息选择")
DEMO = ROOT / "demo"
FIG_DIR = ROOT / "人格修改记录" / "figures"


CASES = [
    {
        "key": "a_influenza_negative_to_positive",
        "title": "A实验案例：甲流场景中由偏负转为偏正",
        "subtitle": "influenza_a | none | repeat=16 | revised balanced_persona_mix",
        "source": DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "none",
        "repeat_index": 16,
        "file_name": "a_case_influenza_negative_to_positive.png",
    },
    {
        "key": "a_mycoplasma_back_to_negative",
        "title": "A实验补充案例：支原体场景重新被拉回负向",
        "subtitle": "mycoplasma_pneumonia | none | repeat=6 | revised balanced_persona_mix",
        "source": DEMO / "code" / "outputs_人格修改之后_A实验" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "none",
        "repeat_index": 6,
        "file_name": "a_case_mycoplasma_back_to_negative.png",
    },
    {
        "key": "b_influenza_positive_protected",
        "title": "B实验案例：甲流正向氛围被互动稳住",
        "subtitle": "influenza_a | positive_leaning | repeat=2 | revised baseline_open",
        "source": DEMO / "code" / "outputs_人格修改之后_B实验" / "results" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 2,
        "file_name": "b_case_influenza_positive_protected.png",
    },
    {
        "key": "b_mycoplasma_positive_lost",
        "title": "B实验补充案例：支原体正向起点仍然失守",
        "subtitle": "mycoplasma_pneumonia | positive_leaning | repeat=18 | revised baseline_open",
        "source": DEMO / "code" / "outputs_人格修改之后_B实验" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 18,
        "file_name": "b_case_mycoplasma_positive_lost.png",
    },
    {
        "key": "combined_positive_to_negative",
        "title": "混合实验案例：正向起点在复杂条件下集体转负",
        "subtitle": "mycoplasma_pneumonia | positive_leaning | repeat=4 | revised balanced_persona_mix",
        "source": DEMO / "code" / "outputs_人格修改之后_混合实验" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 4,
        "file_name": "combined_case_positive_to_negative.png",
    },
    {
        "key": "combined_negative_to_positive",
        "title": "混合实验补充案例：负向起点也可能被重新翻正",
        "subtitle": "mycoplasma_pneumonia | negative_leaning | repeat=10 | revised balanced_persona_mix",
        "source": DEMO / "code" / "outputs_人格修改之后_混合实验" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "negative_leaning",
        "repeat_index": 10,
        "file_name": "combined_case_negative_to_positive.png",
    },
]


PERSONA_LABELS = {
    "baseline_open": "baseline_open",
    "neutral_prudent": "neutral_prudent",
    "authority_trusting": "authority_trusting",
    "risk_sensitive": "risk_sensitive",
}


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


def build_case_data(case: dict) -> tuple[pd.DataFrame, list[dict]]:
    df = pd.read_csv(case["source"])
    sub = df[
        (df["scenario_name"] == case["scenario"])
        & (df["chat_atmosphere"] == case["chat_atmosphere"])
        & (df["repeat_index"] == case["repeat_index"])
        & (df["nsb"].notna())
    ].copy()
    sub = sub.sort_values(["timestep", "event_id"])

    step_mean = (
        sub.groupby("timestep", as_index=False)
        .agg(mean_nsb=("nsb", "mean"), mean_nci_comp=("nci_comp", "mean"))
        .sort_values("timestep")
    )

    endstep = (
        sub.groupby("timestep", as_index=False)
        .tail(1)[["timestep", "gcr", "ssa", "event_id"]]
        .rename(columns={"gcr": "end_gcr", "ssa": "end_ssa"})
        .sort_values("timestep")
    )
    endstep = endstep.merge(step_mean, on="timestep", how="left")

    flips = []
    for actor_id, g in sub.sort_values(["actor_id", "timestep", "event_id"]).groupby("actor_id"):
        initial = g.iloc[0]
        changed = g[g["nsb"] != initial["nsb"]]
        if not changed.empty:
            first_change = changed.iloc[0]
            flips.append(
                {
                    "actor_id": actor_id,
                    "persona": PERSONA_LABELS.get(first_change["agent_persona_name"], first_change["agent_persona_name"]),
                    "from_nsb": int(initial["nsb"]),
                    "to_nsb": int(changed.iloc[-1]["nsb"]),
                    "flip_timestep": int(first_change["timestep"]),
                }
            )
    return endstep, flips


def flip_label(flip: dict) -> str:
    from_label = "negative" if flip["from_nsb"] == 1 else "positive"
    to_label = "negative" if flip["to_nsb"] == 1 else "positive"
    return f'{flip["actor_id"]} ({flip["persona"]}) {from_label}->{to_label} @t={flip["flip_timestep"]}'


def plot_case(case: dict) -> Path:
    endstep, flips = build_case_data(case)

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(10.8, 6.6),
        sharex=True,
        gridspec_kw={"height_ratios": [2.0, 1.35]},
    )
    fig.patch.set_facecolor("white")

    x = endstep["timestep"]
    ax1.plot(x, endstep["end_gcr"], color="#4C78A8", marker="s", linewidth=2.2, label="GCR")
    ax1.set_ylim(0.45, 1.05)
    ax1.set_ylabel("GCR")
    ax1.grid(axis="y", color="#E1E5EA", linewidth=0.8)
    ax1.set_axisbelow(True)
    for spine in ax1.spines.values():
        spine.set_color("#D5D9DE")

    ax1b = ax1.twinx()
    ax1b.plot(x, endstep["end_ssa"], color="#7A4EAB", marker="D", linewidth=2.2, label="SSA")
    ax1b.set_ylim(-1.05, 1.05)
    ax1b.set_ylabel("SSA")
    ax1b.axhline(0, color="#7A7F87", linewidth=1.0, linestyle="--", alpha=0.8)

    top_handles = ax1.get_legend_handles_labels()[0] + ax1b.get_legend_handles_labels()[0]
    top_labels = ax1.get_legend_handles_labels()[1] + ax1b.get_legend_handles_labels()[1]
    ax1.legend(top_handles, top_labels, loc="upper left", frameon=False)

    ax2.plot(x, endstep["mean_nsb"], color="#C65A46", marker="o", linewidth=2.4, label="Mean NSB")
    ax2.set_ylim(-0.02, 1.05)
    ax2.set_ylabel("Mean NSB")
    ax2.set_xlabel("Timestep")
    ax2.grid(axis="y", color="#E1E5EA", linewidth=0.8)
    ax2.set_axisbelow(True)
    for spine in ax2.spines.values():
        spine.set_color("#D5D9DE")

    ax2b = ax2.twinx()
    ax2b.plot(x, endstep["mean_nci_comp"], color="#54A24B", marker="^", linewidth=2.2, label="Mean NCI_comp")
    ax2b.set_ylim(-0.1, 4.1)
    ax2b.set_ylabel("Mean NCI_comp")

    bottom_handles = ax2.get_legend_handles_labels()[0] + ax2b.get_legend_handles_labels()[0]
    bottom_labels = ax2.get_legend_handles_labels()[1] + ax2b.get_legend_handles_labels()[1]
    ax2.legend(bottom_handles, bottom_labels, loc="upper left", frameon=False)

    for idx, flip in enumerate(flips):
        ax2.axvline(flip["flip_timestep"], color="#4D4D4D", linestyle=":", linewidth=1.0, alpha=0.65)
        ax2.text(
            flip["flip_timestep"] + 0.08,
            0.92 - idx * 0.16,
            flip_label(flip),
            fontsize=8.5,
            color="#333333",
            transform=ax2.get_xaxis_transform(),
        )

    fig.suptitle(case["title"], fontsize=16, fontweight="bold", y=0.98)
    fig.text(0.5, 0.93, case["subtitle"], ha="center", fontsize=10.5, color="#5F6B77")
    fig.text(
        0.5,
        0.02,
        "Top: GCR + SSA. Bottom: Mean NSB + Mean NCI_comp. Vertical markers show first visible agent flip timesteps.",
        ha="center",
        fontsize=9,
        color="#70757D",
    )
    plt.tight_layout(rect=[0.02, 0.05, 0.98, 0.91])

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / case["file_name"]
    plt.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def main() -> None:
    apply_style()
    for case in CASES:
        plot_case(case)


if __name__ == "__main__":
    main()
