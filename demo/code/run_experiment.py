from __future__ import annotations

import argparse
from copy import deepcopy
from pathlib import Path

from src.config import load_config
from src.env_utils import load_env_file
from src.exporter import ResultExporter
from src.llm_client import LLMClient, LLMDecisionParser
from src.metrics import encode_metrics
from src.persona_variants import apply_persona_variant_to_config, set_persona_variant
from src.prompts import build_system_message, build_user_prompt
from src.runner import DiscussionSimulator, ExperimentPlanner, P3ExperimentRunner, StaticExperimentRunner
from src.visualize import FigureBuilder


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="负面信息选择实验统一启动脚本")
    parser.add_argument(
        "--config",
        default="demo/code/full_experiment.yaml",
        help="单文件总配置路径",
    )
    parser.add_argument(
        "--env-file",
        default="demo/code/.env",
        help="环境变量文件路径",
    )
    parser.add_argument(
        "--family",
        default=None,
        help="只运行某个实验家族，如 main / persona_supplement / atmosphere_supplement / combined_supplement",
    )
    parser.add_argument(
        "--limit-static",
        type=int,
        default=None,
        help="静态实验最多运行多少个 cell",
    )
    parser.add_argument(
        "--limit-p3",
        type=int,
        default=None,
        help="P3 实验最多运行多少个 cell",
    )
    parser.add_argument("--enable-persona", action="store_true", help="启用 persona 补充实验")
    parser.add_argument("--enable-atmosphere", action="store_true", help="启用聊天氛围补充实验")
    parser.add_argument("--enable-combined", action="store_true", help="启用联合补充实验")
    parser.add_argument("--main-only", action="store_true", help="只保留主实验，关闭全部补充实验")
    parser.add_argument("--repeats", type=int, default=None, help="临时覆盖所有已启用实验的 repeats_per_cell")
    parser.add_argument("--timeout-seconds", type=float, default=None, help="临时覆盖模型读取超时秒数")
    parser.add_argument("--connect-timeout-seconds", type=float, default=None, help="临时覆盖模型连接超时秒数")

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("plan", help="生成实验设计清单")
    subparsers.add_parser("preview-p3", help="生成一个 P3 讨论线程预览")
    subparsers.add_parser("static", help="只运行静态实验 P1/P2")
    subparsers.add_parser("p3", help="只运行动态实验 P3")
    subparsers.add_parser("all", help="先运行静态实验，再运行 P3，并自动出图和导出")
    subparsers.add_parser("plot", help="根据结果文件生成图表")
    subparsers.add_parser("export", help="导出汇总表、图表与 manifest")
    smoke = subparsers.add_parser("smoke", help="单条模型调用诊断")
    smoke.add_argument("--condition", default="independent")
    smoke.add_argument("--scenario", default="mycoplasma_pneumonia")
    smoke.add_argument("--persona", default="baseline_open")
    smoke.add_argument("--chat-atmosphere", default="none")
    return parser


def run_plan(config: dict) -> None:
    planner = ExperimentPlanner(config)
    planner.export_plan()
    print("已生成实验设计清单。")


def run_preview(config: dict) -> None:
    planner = ExperimentPlanner(config)
    cells = planner.build_cells()
    simulator = DiscussionSimulator(config)
    simulator.export_preview(Path(config["project"]["output_dir"]), cells)
    print("已生成 P3 讨论线程预览。")


def run_static(config: dict, family: str | None, limit: int | None) -> None:
    planner = ExperimentPlanner(config)
    cells = planner.build_cells()
    runner = StaticExperimentRunner(config)
    rows = runner.run_cells(
        cells=cells,
        output_dir=Path(config["project"]["output_dir"]),
        family_filter=family,
        limit=limit,
    )
    print(f"已完成静态实验，生成 {len(rows)} 条结果。")


def run_p3(config: dict, family: str | None, limit: int | None) -> None:
    planner = ExperimentPlanner(config)
    cells = planner.build_cells()
    runner = P3ExperimentRunner(config)
    rows = runner.run_cells(
        cells=cells,
        output_dir=Path(config["project"]["output_dir"]),
        family_filter=family,
        limit=limit,
    )
    print(f"已完成 P3 实验，生成 {len(rows)} 条结果。")


def run_plot(config: dict) -> None:
    builder = FigureBuilder(Path(config["project"]["output_dir"]))
    generated = builder.build_all()
    if generated:
        print("已生成图表：")
        for name in generated:
            print(name)
    else:
        print("未找到可用于出图的结果文件。")


def run_export(config: dict) -> None:
    exported = ResultExporter(Path(config["project"]["output_dir"])).export_bundle()
    if exported:
        print("已导出文件：")
        for name in exported:
            print(name)
    else:
        print("当前没有可导出的结果文件。")


def run_smoke(config: dict, args) -> None:
    scenarios = {item["name"]: item for item in config["scenarios"]}
    personas = {item["name"]: item for item in config["personas"]}
    scenario = scenarios[args.scenario]
    persona = personas[args.persona]
    system_prompt = build_system_message(persona["profile"])
    user_prompt = build_user_prompt(
        config=config,
        scenario=scenario,
        condition_name=args.condition,
        chat_atmosphere=args.chat_atmosphere,
        persona_behavior_text="",
    )
    client = LLMClient(config)
    raw_text = client.generate_text(
        system_prompt,
        user_prompt,
        request_meta={
            "runner": "smoke",
            "scenario_name": args.scenario,
            "condition_name": args.condition,
            "persona_name": args.persona,
            "chat_atmosphere": args.chat_atmosphere,
        },
    )
    decision = LLMDecisionParser.parse_decision(raw_text)
    metrics = encode_metrics(decision)
    print("=== RAW ===")
    print(raw_text)
    print("\n=== PARSED ===")
    print(decision)
    print("\n=== METRICS ===")
    print(metrics)


def apply_cli_overrides(config: dict, args) -> dict:
    config = deepcopy(config)
    experiments = config.get("experiments", {})
    if args.main_only:
        for key in ("persona_supplement", "atmosphere_supplement", "combined_supplement"):
            if key in experiments:
                experiments[key]["enabled"] = False
    if args.enable_persona and "persona_supplement" in experiments:
        experiments["persona_supplement"]["enabled"] = True
    if args.enable_atmosphere and "atmosphere_supplement" in experiments:
        experiments["atmosphere_supplement"]["enabled"] = True
    if args.enable_combined and "combined_supplement" in experiments:
        experiments["combined_supplement"]["enabled"] = True
    if args.repeats is not None:
        for exp_cfg in experiments.values():
            if isinstance(exp_cfg, dict) and exp_cfg.get("enabled", False):
                exp_cfg["repeats_per_cell"] = args.repeats
    if args.timeout_seconds is not None:
        config.setdefault("model", {})["timeout_seconds"] = args.timeout_seconds
    if args.connect_timeout_seconds is not None:
        config.setdefault("model", {})["connect_timeout_seconds"] = args.connect_timeout_seconds
    return config


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    config = apply_cli_overrides(load_config(Path(args.config)), args)
    set_persona_variant(str(config.get("persona_runtime", {}).get("variant", "legacy")))
    config = apply_persona_variant_to_config(config)

    if args.command in {"static", "p3", "all", "smoke"}:
        load_env_file(args.env_file)

    if args.command == "plan":
        run_plan(config)
        return

    if args.command == "preview-p3":
        run_preview(config)
        return

    if args.command == "static":
        run_static(config, family=args.family, limit=args.limit_static)
        return

    if args.command == "p3":
        run_p3(config, family=args.family, limit=args.limit_p3)
        return

    if args.command == "all":
        run_static(config, family=args.family, limit=args.limit_static)
        run_p3(config, family=args.family, limit=args.limit_p3)
        run_plot(config)
        run_export(config)
        return

    if args.command == "plot":
        run_plot(config)
        return

    if args.command == "export":
        run_export(config)
        return

    if args.command == "smoke":
        run_smoke(config, args)
        return


if __name__ == "__main__":
    main()
