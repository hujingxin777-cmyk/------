from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from .io_utils import write_csv


class FigureBuilder:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.results_dir = output_dir / "results"
        self.figures_dir = output_dir / "figures"
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self._apply_publication_style()

    def _apply_publication_style(self) -> None:
        plt.rcParams.update(
            {
                "font.family": "sans-serif",
                "font.sans-serif": ["Hiragino Sans GB", "Arial Unicode MS", "STHeiti", "Songti SC"],
                "axes.unicode_minus": False,
                "font.size": 10,
                "axes.titlesize": 12,
                "axes.labelsize": 10,
                "xtick.labelsize": 9,
                "ytick.labelsize": 9,
                "legend.fontsize": 9,
                "axes.spines.top": False,
                "axes.spines.right": False,
                "axes.linewidth": 0.8,
                "grid.linewidth": 0.6,
                "grid.alpha": 0.25,
                "figure.facecolor": "white",
                "axes.facecolor": "white",
                "savefig.bbox": "tight",
            }
        )

    @staticmethod
    def _platform_label(name: str) -> str:
        mapping = {
            "independent": "P1 独立决策",
            "low_feedback": "P2 静态社会证明",
            "high_interaction": "P3 高阶互动",
        }
        return mapping.get(name, name)

    @staticmethod
    def _atmosphere_label(name: str) -> str:
        mapping = {
            "none": "平衡氛围",
            "positive_leaning": "正向倾斜",
            "negative_leaning": "负向倾斜",
        }
        return mapping.get(name, name)

    def build_all(self) -> list[str]:
        generated: list[str] = []
        merged = self._load_merged_results()
        if merged is None or merged.empty:
            return generated

        if self._plot_platform_nsb(merged):
            generated.append("fig1_platform_nsb.png")
        if self._plot_p3_dynamics():
            generated.append("fig2_p3_dynamics.png")
        if self._plot_persona_heterogeneity(merged):
            generated.append("figS1_persona_heterogeneity.png")
        if self._plot_chat_atmosphere(merged):
            generated.append("figS2_chat_atmosphere.png")
        if self._plot_nci_robustness(merged):
            generated.append("figS3_nci_comp_robustness.png")
        if self._plot_combined_heatmap(merged):
            generated.append("figS4_combined_heatmap.png")
        if self._plot_p3_stop_heatmap():
            generated.append("figS5_p3_stop_heatmap.png")
        if self._plot_p3_terminal_metrics():
            generated.append("figS6_p3_terminal_metrics.png")
        if self._plot_p3_terminal_atmosphere():
            generated.append("figS7_p3_terminal_atmosphere.png")
        if self._plot_p3_individual_trajectories():
            generated.append("figS8_p3_individual_trajectories.png")
        return generated

    def _load_merged_results(self) -> Optional[pd.DataFrame]:
        frames: list[pd.DataFrame] = []
        static_path = self.results_dir / "static_results.csv"
        p3_path = self.results_dir / "p3_results.csv"
        if static_path.exists():
            frames.append(pd.read_csv(static_path))
        if p3_path.exists():
            frames.append(pd.read_csv(p3_path))
        if not frames:
            return None
        merged = pd.concat(frames, ignore_index=True, sort=False)
        merged["condition_name"] = merged["condition_name"].astype(str)
        merged["experiment_family"] = merged["experiment_family"].astype(str)
        return merged

    def _plot_platform_nsb(self, df: pd.DataFrame) -> bool:
        subset = df[df["experiment_family"] == "main"].copy()
        if subset.empty or "nsb" not in subset.columns:
            return False
        # 主图只保留主实验三平台，直接对应 H1/H2/H3。
        summary = (
            subset.groupby("condition_name", as_index=False)
            .agg(mean_nsb=("nsb", "mean"), n=("nsb", "size"))
        )
        order = ["independent", "low_feedback", "high_interaction"]
        summary["condition_name"] = pd.Categorical(summary["condition_name"], categories=order, ordered=True)
        summary = summary.sort_values("condition_name")

        fig, ax = plt.subplots(figsize=(8, 5))
        labels = [self._platform_label(item) for item in summary["condition_name"].astype(str)]
        colors = ["#4C78A8", "#72B7B2", "#E45756"]
        ax.bar(labels, summary["mean_nsb"], color=colors, width=0.62)
        ax.set_ylabel("平均 NSB")
        ax.set_xlabel("平台条件")
        ax.set_title("图1 三平台负向选择偏向（NSB）比较", loc="left", fontweight="bold")
        ax.set_ylim(0, 1)
        ax.grid(axis="y")
        for i, row in enumerate(summary.to_dict(orient="records")):
            ax.text(i, row["mean_nsb"] + 0.02, f"{row['mean_nsb']:.2f}", ha="center")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "fig1_platform_nsb.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "fig1_platform_nsb_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_p3_dynamics(self) -> bool:
        p3_path = self.results_dir / "p3_results.csv"
        if not p3_path.exists():
            return False
        df = pd.read_csv(p3_path)
        if df.empty:
            return False
        # P3 只报告时间轨迹，不把 P1/P2 伪装成动态过程。
        summary = (
            df.groupby("timestep", as_index=False)
            .agg(mean_gcr=("gcr", "mean"), mean_ssa=("ssa", "mean"), mean_scm=("scm", "mean"))
        )
        fig, axes = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
        axes[0].plot(summary["timestep"], summary["mean_gcr"], marker="o", color="#4C78A8", linewidth=1.8)
        axes[0].set_ylabel("GCR")
        axes[0].set_title("图2A 群体共识比率（GCR）时间轨迹", loc="left", fontweight="bold")
        axes[0].axhline(0.9, color="gray", linestyle="--", linewidth=1)
        axes[0].grid(axis="y")

        axes[1].plot(summary["timestep"], summary["mean_ssa"], marker="o", color="#E45756", linewidth=1.8)
        axes[1].set_ylabel("SSA")
        axes[1].set_title("图2B 社交信号非对称性（SSA）时间轨迹", loc="left", fontweight="bold")
        axes[1].grid(axis="y")

        axes[2].plot(summary["timestep"], summary["mean_scm"], marker="o", color="#54A24B", linewidth=1.8)
        axes[2].set_ylabel("SCM")
        axes[2].set_xlabel("时间步")
        axes[2].set_title("图2C 立场变化幅度（SCM）时间轨迹", loc="left", fontweight="bold")
        axes[2].grid(axis="y")

        fig.tight_layout()
        fig.savefig(self.figures_dir / "fig2_p3_dynamics.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "fig2_p3_dynamics_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_persona_heterogeneity(self, df: pd.DataFrame) -> bool:
        static_summary_path = self.results_dir / "static_summary.csv"
        p3_persona_path = self.results_dir / "p3_agent_persona_summary.csv"
        frames: list[pd.DataFrame] = []
        if static_summary_path.exists():
            static_df = pd.read_csv(static_summary_path)
            static_df = static_df[static_df["experiment_family"] == "persona_supplement"].copy()
            if not static_df.empty:
                static_df = static_df.rename(columns={"persona_name": "persona_axis"})[
                    ["persona_axis", "condition_name", "mean_nsb"]
                ]
                frames.append(static_df)
        if p3_persona_path.exists():
            p3_df = pd.read_csv(p3_persona_path)
            p3_df = p3_df[p3_df["experiment_family"] == "persona_supplement"].copy()
            if not p3_df.empty:
                p3_df = p3_df.rename(columns={"agent_persona_name": "persona_axis"})[
                    ["persona_axis", "condition_name", "mean_nsb"]
                ]
                frames.append(p3_df)
        if not frames:
            return False
        summary = pd.concat(frames, ignore_index=True)
        summary = summary.groupby(["persona_axis", "condition_name"], as_index=False).agg(mean_nsb=("mean_nsb", "mean"))
        pivot = summary.pivot(index="persona_axis", columns="condition_name", values="mean_nsb").fillna(0)

        fig, ax = plt.subplots(figsize=(8, 5))
        im = ax.imshow(pivot.values, cmap="YlOrRd", aspect="auto", vmin=0, vmax=1)
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels([self._platform_label(item) for item in pivot.columns], rotation=15)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index)
        ax.set_title("图S1 个性异质性热力图", loc="left", fontweight="bold")
        fig.colorbar(im, ax=ax, label="平均 NSB")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS1_persona_heterogeneity.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS1_persona_heterogeneity_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_chat_atmosphere(self, df: pd.DataFrame) -> bool:
        static_summary_path = self.results_dir / "static_summary.csv"
        p3_summary_path = self.results_dir / "p3_summary.csv"
        frames: list[pd.DataFrame] = []
        if static_summary_path.exists():
            static_df = pd.read_csv(static_summary_path)
            static_df = static_df[static_df["experiment_family"] == "atmosphere_supplement"].copy()
            if not static_df.empty:
                frames.append(static_df[["chat_atmosphere", "condition_name", "mean_nsb"]])
        if p3_summary_path.exists():
            p3_df = pd.read_csv(p3_summary_path)
            p3_df = p3_df[p3_df["experiment_family"] == "atmosphere_supplement"].copy()
            if not p3_df.empty:
                frames.append(p3_df[["chat_atmosphere", "condition_name", "mean_nsb"]])
        if not frames:
            return False
        summary = pd.concat(frames, ignore_index=True)
        summary = summary.groupby(["chat_atmosphere", "condition_name"], as_index=False).agg(mean_nsb=("mean_nsb", "mean"))
        order = ["none", "positive_leaning", "negative_leaning"]
        summary["chat_atmosphere"] = pd.Categorical(summary["chat_atmosphere"], categories=order, ordered=True)
        summary = summary.sort_values(["chat_atmosphere", "condition_name"])

        fig, ax = plt.subplots(figsize=(8, 5))
        platforms = list(summary["condition_name"].drop_duplicates())
        x = range(len(order))
        width = 0.35
        palette = {"low_feedback": "#72B7B2", "high_interaction": "#E45756"}
        for idx, platform in enumerate(platforms):
            platform_data = summary[summary["condition_name"] == platform].set_index("chat_atmosphere").reindex(order)
            ax.bar(
                [item + (idx - 0.5) * width for item in x],
                platform_data["mean_nsb"],
                width=width,
                label=self._platform_label(platform),
                color=palette.get(platform, "#4C78A8"),
            )
        ax.set_xticks(list(x))
        ax.set_xticklabels([self._atmosphere_label(item) for item in order])
        ax.set_ylabel("平均 NSB")
        ax.set_xlabel("聊天氛围")
        ax.set_title("图S2 聊天氛围效应", loc="left", fontweight="bold")
        ax.legend(frameon=False)
        ax.grid(axis="y")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS2_chat_atmosphere.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS2_chat_atmosphere_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_nci_robustness(self, df: pd.DataFrame) -> bool:
        if "nci_comp" not in df.columns:
            return False
        summary = (
            df.groupby("condition_name", as_index=False)
            .agg(mean_nci_comp=("nci_comp", "mean"))
        )
        order = ["independent", "low_feedback", "high_interaction"]
        summary["condition_name"] = pd.Categorical(summary["condition_name"], categories=order, ordered=True)
        summary = summary.sort_values("condition_name")

        fig, ax = plt.subplots(figsize=(8, 5))
        labels = [self._platform_label(item) for item in summary["condition_name"].astype(str)]
        ax.bar(labels, summary["mean_nci_comp"], color="#A0CBE8", width=0.62)
        ax.set_ylabel("平均 NCI_comp")
        ax.set_xlabel("平台条件")
        ax.set_title("图S3 复合负向选择指标（NCI_comp）稳健性检验", loc="left", fontweight="bold")
        ax.grid(axis="y")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS3_nci_comp_robustness.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS3_nci_comp_robustness_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_combined_heatmap(self, df: pd.DataFrame) -> bool:
        static_summary_path = self.results_dir / "static_summary.csv"
        p3_persona_path = self.results_dir / "p3_agent_persona_summary.csv"
        frames: list[pd.DataFrame] = []
        if static_summary_path.exists():
            static_df = pd.read_csv(static_summary_path)
            static_df = static_df[static_df["experiment_family"] == "combined_supplement"].copy()
            if not static_df.empty:
                static_df["persona_atmosphere"] = static_df["persona_name"].astype(str) + " | " + static_df["chat_atmosphere"].astype(str)
                frames.append(static_df[["persona_atmosphere", "condition_name", "mean_nsb"]])
        if p3_persona_path.exists():
            p3_df = pd.read_csv(p3_persona_path)
            p3_df = p3_df[p3_df["experiment_family"] == "combined_supplement"].copy()
            if not p3_df.empty:
                p3_df["persona_atmosphere"] = p3_df["agent_persona_name"].astype(str) + " | " + p3_df["chat_atmosphere"].astype(str)
                frames.append(p3_df[["persona_atmosphere", "condition_name", "mean_nsb"]])
        if not frames:
            return False
        summary = pd.concat(frames, ignore_index=True)
        summary = summary.groupby(["persona_atmosphere", "condition_name"], as_index=False).agg(mean_nsb=("mean_nsb", "mean"))
        pivot = summary.pivot(index="persona_atmosphere", columns="condition_name", values="mean_nsb").fillna(0)

        fig, ax = plt.subplots(figsize=(9, 6))
        im = ax.imshow(pivot.values, cmap="YlOrRd", aspect="auto", vmin=0, vmax=1)
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels([self._platform_label(item) for item in pivot.columns], rotation=15)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index)
        ax.set_title("图S4 联合补充实验热力图", loc="left", fontweight="bold")
        fig.colorbar(im, ax=ax, label="平均 NSB")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS4_combined_heatmap.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS4_combined_heatmap_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_p3_stop_heatmap(self) -> bool:
        p3_path = self.results_dir / "p3_cell_summary.csv"
        if not p3_path.exists():
            return False
        df = pd.read_csv(p3_path)
        if df.empty or "stop_reason" not in df.columns:
            return False
        summary = (
            df.groupby(["chat_atmosphere", "stop_reason"], as_index=False)
            .size()
            .rename(columns={"size": "count"})
        )
        pivot = summary.pivot(index="chat_atmosphere", columns="stop_reason", values="count").fillna(0)

        fig, ax = plt.subplots(figsize=(8, 5))
        im = ax.imshow(pivot.values, cmap="Blues", aspect="auto")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns, rotation=15)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels([self._atmosphere_label(item) for item in pivot.index])
        ax.set_title("图S5 P3 平台停止原因分布热力图", loc="left", fontweight="bold")
        fig.colorbar(im, ax=ax, label="频数")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS5_p3_stop_heatmap.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS5_p3_stop_heatmap_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_p3_terminal_metrics(self) -> bool:
        p3_path = self.results_dir / "p3_cell_summary.csv"
        if not p3_path.exists():
            return False
        df = pd.read_csv(p3_path)
        if df.empty:
            return False
        summary = (
            df.groupby(["chat_atmosphere", "cell_persona_design"], as_index=False)
            .agg(mean_final_nsb=("final_nsb", "mean"), mean_final_gcr=("final_gcr", "mean"))
        )
        order = ["none", "positive_leaning", "negative_leaning"]
        summary["chat_atmosphere"] = pd.Categorical(summary["chat_atmosphere"], categories=order, ordered=True)
        summary = summary.sort_values(["cell_persona_design", "chat_atmosphere"])

        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        labels = [
            f"{self._atmosphere_label(atm)}\n({design})"
            for atm, design in zip(summary["chat_atmosphere"].astype(str), summary["cell_persona_design"].astype(str))
        ]
        axes[0].bar(labels, summary["mean_final_nsb"], color="#E45756", width=0.62)
        axes[0].set_title("图S6A P3终局负向选择偏向", loc="left", fontweight="bold")
        axes[0].set_ylabel("终局 NSB")
        axes[0].set_ylim(0, 1)
        axes[0].grid(axis="y")

        axes[1].bar(labels, summary["mean_final_gcr"], color="#4C78A8", width=0.62)
        axes[1].set_title("图S6B P3终局共识比率", loc="left", fontweight="bold")
        axes[1].set_ylabel("终局 GCR")
        axes[1].set_ylim(0, 1)
        axes[1].grid(axis="y")

        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS6_p3_terminal_metrics.png", dpi=300)
        plt.close(fig)
        write_csv(
            self.figures_dir / "figS6_p3_terminal_metrics_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_p3_terminal_atmosphere(self) -> bool:
        p3_path = self.results_dir / "p3_cell_summary.csv"
        if not p3_path.exists():
            return False
        df = pd.read_csv(p3_path)
        if df.empty or "terminal_community_atmosphere" not in df.columns:
            return False

        summary = (
            df.groupby(["chat_atmosphere", "terminal_community_atmosphere"], as_index=False)
            .size()
            .rename(columns={"size": "count"})
        )
        pivot = summary.pivot(
            index="chat_atmosphere",
            columns="terminal_community_atmosphere",
            values="count",
        ).fillna(0)

        order = ["none", "positive_leaning", "negative_leaning"]
        atmosphere_order = ["positive_leaning", "negative_leaning", "mixed", "quiet", "unclear"]
        pivot = pivot.reindex(order).fillna(0)
        pivot = pivot.reindex(columns=[c for c in atmosphere_order if c in pivot.columns] + [c for c in pivot.columns if c not in atmosphere_order])

        fig, ax = plt.subplots(figsize=(9, 5))
        im = ax.imshow(pivot.values, cmap="YlGnBu", aspect="auto")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns, rotation=15)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels([self._atmosphere_label(item) for item in pivot.index])
        ax.set_title("图S7 P3终局社群氛围分布热力图", loc="left", fontweight="bold")
        fig.colorbar(im, ax=ax, label="频数")
        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS7_p3_terminal_atmosphere.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS7_p3_terminal_atmosphere_data.csv",
            summary.to_dict(orient="records"),
        )
        return True

    def _plot_p3_individual_trajectories(self) -> bool:
        p3_path = self.results_dir / "p3_results.csv"
        if not p3_path.exists():
            return False
        df = pd.read_csv(p3_path)
        if df.empty or "actor_id" not in df.columns:
            return False

        cell_summary = (
            df.groupby(["scenario_name", "repeat_index"], as_index=False)
            .agg(final_timestep=("timestep", "max"), mean_nsb=("nsb", "mean"))
        )
        if cell_summary.empty:
            return False

        representative_rows: list[dict] = []
        for scenario in sorted(cell_summary["scenario_name"].dropna().unique()):
            subset = cell_summary[cell_summary["scenario_name"] == scenario].copy()
            median_timestep = subset["final_timestep"].median()
            subset["dist_to_median"] = (subset["final_timestep"] - median_timestep).abs()
            representative_rows.append(
                subset.sort_values(["dist_to_median", "repeat_index"]).iloc[0].to_dict()
            )

        if not representative_rows:
            return False

        fig, axes = plt.subplots(
            len(representative_rows),
            1,
            figsize=(10, 3.8 * len(representative_rows)),
            sharex=False,
        )
        if len(representative_rows) == 1:
            axes = [axes]

        export_rows: list[dict] = []
        palette = [
            "#4C78A8",
            "#F58518",
            "#E45756",
            "#72B7B2",
            "#54A24B",
            "#EECA3B",
            "#B279A2",
            "#FF9DA6",
            "#9D755D",
        ]

        for ax, rep in zip(axes, representative_rows):
            scenario = rep["scenario_name"]
            repeat_index = int(rep["repeat_index"])
            subset = df[(df["scenario_name"] == scenario) & (df["repeat_index"] == repeat_index)].copy()
            subset = subset.sort_values(["actor_id", "timestep"])
            actor_ids = [item for item in sorted(subset["actor_id"].dropna().unique())]

            for idx, actor_id in enumerate(actor_ids):
                actor_df = subset[subset["actor_id"] == actor_id].copy()
                ax.plot(
                    actor_df["timestep"],
                    actor_df["nsb"],
                    marker="o",
                    linewidth=1.6,
                    markersize=3.8,
                    color=palette[idx % len(palette)],
                    label=actor_id,
                    alpha=0.95,
                )
                for row in actor_df.to_dict(orient="records"):
                    export_rows.append(
                        {
                            "scenario_name": scenario,
                            "repeat_index": repeat_index,
                            "actor_id": actor_id,
                            "timestep": row["timestep"],
                            "nsb": row["nsb"],
                            "action_type": row.get("action_type"),
                            "final_choice": row.get("final_choice"),
                        }
                    )

            title_scenario = "甲流" if scenario == "influenza_a" else "支原体肺炎"
            ax.set_title(
                f"图S8 {title_scenario}：代表性轮次中的个体 NSB 轨迹（repeat={repeat_index}）",
                loc="left",
                fontweight="bold",
            )
            ax.set_ylabel("个体 NSB")
            ax.set_ylim(-0.05, 1.05)
            ax.set_yticks([0, 1])
            ax.set_yticklabels(["偏报道1", "偏报道2"])
            ax.grid(axis="y")
            ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18))
            ax.set_xlabel("时间步")

        fig.tight_layout()
        fig.savefig(self.figures_dir / "figS8_p3_individual_trajectories.png", dpi=300)
        plt.close(fig)

        write_csv(
            self.figures_dir / "figS8_p3_individual_trajectories_data.csv",
            export_rows,
        )
        return True
