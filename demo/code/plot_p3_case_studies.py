from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE = Path("/Users/hekakue/Desktop/负面信息选择/demo")
FINAL_DIR = BASE / "data" / "final_figures"
MD_DIR = BASE / "data" / "md_images"


CASES = [
    {
        "key": "main_case_shift",
        "title": "主实验 P3 案例：社群氛围由积极转为消极",
        "subtitle": "mycoplasma_pneumonia | repeat=20 | baseline_open",
        "source": BASE / "data" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "none",
        "repeat_index": 20,
        "final_name": "主实验_P3案例_积极转消极.png",
        "md_name": "case_main_positive_to_negative.png",
    },
    {
        "key": "persona_case_shift",
        "title": "A实验 P3 案例：中立谨慎型带动社群由消极转为积极",
        "subtitle": "mycoplasma_pneumonia | repeat=14 | balanced_persona_mix",
        "source": BASE / "data" / "supplements" / "persona_supplement" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "none",
        "repeat_index": 14,
        "final_name": "A实验_P3案例_消极转积极.png",
        "md_name": "case_persona_negative_to_positive.png",
    },
    {
        "key": "persona_case_shift_back",
        "title": "A实验 P3 补充案例：多种人格在后段共同转负",
        "subtitle": "mycoplasma_pneumonia | repeat=17 | balanced_persona_mix",
        "source": BASE / "data" / "supplements" / "persona_supplement" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "none",
        "repeat_index": 17,
        "final_name": "A实验_P3补充案例_后段共同转负.png",
        "md_name": "case_persona_late_negative_shift.png",
    },
    {
        "key": "atmosphere_case_shift",
        "title": "B实验 P3 案例：正向初始氛围在互动中失守",
        "subtitle": "influenza_a | positive_leaning | repeat=14",
        "source": BASE / "data" / "supplements" / "atmosphere_supplement" / "results" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 14,
        "final_name": "B实验_P3案例_正向氛围失守.png",
        "md_name": "case_atmosphere_positive_lost.png",
    },
    {
        "key": "atmosphere_case_recover",
        "title": "B实验 P3 补充案例：正向氛围在波动后被重新拉回",
        "subtitle": "mycoplasma_pneumonia | positive_leaning | repeat=19",
        "source": BASE / "data" / "supplements" / "atmosphere_supplement" / "results" / "p3_results.csv",
        "scenario": "mycoplasma_pneumonia",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 19,
        "final_name": "B实验_P3补充案例_波动后回正.png",
        "md_name": "case_atmosphere_recover_positive.png",
    },
    {
        "key": "combined_case_shift",
        "title": "混合实验 P3 案例：正向氛围下仍出现集体转负",
        "subtitle": "influenza_a | positive_leaning | repeat=13 | balanced_persona_mix",
        "source": BASE / "data" / "supplements" / "combined_supplement" / "results" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 13,
        "final_name": "混合实验_P3案例_正向群体转负.png",
        "md_name": "case_combined_positive_to_negative.png",
    },
    {
        "key": "combined_case_rebound",
        "title": "混合实验 P3 补充案例：复杂条件下仍可能重新转正",
        "subtitle": "influenza_a | positive_leaning | repeat=7 | balanced_persona_mix",
        "source": BASE / "data" / "supplements" / "combined_supplement" / "results" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "positive_leaning",
        "repeat_index": 7,
        "final_name": "混合实验_P3补充案例_复杂条件回正.png",
        "md_name": "case_combined_rebound_positive.png",
    },
    {
        "key": "main_case_slow_shift",
        "title": "主实验 P3 补充案例：经历波动后逐步转负",
        "subtitle": "influenza_a | repeat=9 | baseline_open",
        "source": BASE / "data" / "p3_results.csv",
        "scenario": "influenza_a",
        "chat_atmosphere": "none",
        "repeat_index": 9,
        "final_name": "主实验_P3补充案例_波动后转负.png",
        "md_name": "case_main_slow_negative_shift.png",
    },
]

PERSONA_LABELS = {
    "baseline_open": "baseline_open",
    "neutral_prudent": "neutral_prudent",
    "authority_trusting": "authority_trusting",
    "risk_sensitive": "risk_sensitive",
}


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


def build_case_data(case):
    df = pd.read_csv(case["source"])
    sub = df[
        (df["scenario_name"] == case["scenario"])
        & (df["chat_atmosphere"] == case["chat_atmosphere"])
        & (df["repeat_index"] == case["repeat_index"])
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


def flip_label(flip):
    from_label = "negative" if flip["from_nsb"] == 1 else "positive"
    to_label = "negative" if flip["to_nsb"] == 1 else "positive"
    return f'{flip["actor_id"]} ({flip["persona"]}) {from_label}->{to_label} @t={flip["flip_timestep"]}'


def plot_case(case):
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
    ax1.text(x.min() + 0.1, 0.97, "GCR: majority strength only", fontsize=9, color="#3E6F98")
    ax1b.text(x.min() + 0.1, -0.92, "SSA < 0 positive | SSA > 0 negative", fontsize=9, color="#6A4A96")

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
    ax2.text(x.min() + 0.1, 0.96, "Mean NSB: share of acting agents choosing negative", fontsize=9, color="#A14B3F")
    ax2b.text(x.min() + 0.1, 0.15, "NCI_comp ranges from 0 to 4", fontsize=9, color="#4C8C47", transform=ax2b.get_xaxis_transform())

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
        "Top panel uses the code's timestep-level GCR and SSA. Bottom panel uses timestep means of acting agents' NSB and NCI_comp.",
        ha="center",
        fontsize=9,
        color="#70757D",
    )
    plt.tight_layout(rect=[0.02, 0.05, 0.98, 0.91])

    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    MD_DIR.mkdir(parents=True, exist_ok=True)
    final_path = FINAL_DIR / case["final_name"]
    md_path = MD_DIR / case["md_name"]
    plt.savefig(final_path, bbox_inches="tight")
    plt.savefig(md_path, bbox_inches="tight")
    plt.close(fig)


def main():
    apply_style()
    for case in CASES:
        plot_case(case)


if __name__ == "__main__":
    main()
