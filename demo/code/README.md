# 负面信息选择实验框架

这个目录是当前论文实验的主代码目录，用来替代 [代码_v2_oasis](/Users/hekakue/Desktop/负面信息选择/个体负面信息选择/代码_v2_oasis) 中仍混有旧 `NCI` 口径的实现。

当前版本采用“**Mesa 风格主框架 + OASIS 风格 P3 动态层**”的思路：

- 主实验负责检验 `P1 / P2 / P3` 的平台结构效应
- 主实验默认使用 `baseline_open`，即**无人格设定、agent 自由发挥**
- 当前默认只跑基础主实验
- 个性异质性、聊天氛围效应和联合实验保留为后续扩展
- `P3` 使用热启动：先注入与 `P2` 同源的预制氛围块，再进入论坛/推特式动态讨论

## 主实验与异质性

- 主实验中的 `P3` 不再给讨论 agent 预设正负立场，所有参与者从中性状态开始
- 主实验中保留的仅是活跃度分层，用来模拟真实平台里发言频率不同的用户
- 补充实验中的 persona 也不通过“预设站队方向”实现
- persona 只改变反应方式，例如：
  - 对风险线索的敏感度
  - 对权威信息的倚重程度
  - 观望与参与的阈值
  - 多数意见对自己的影响强度

一句话：

**主实验不预设方向，补充实验只改变反应机制。**

## 指标口径

- 主指标：`NSB`
  基于 `final_choice` 计算，表示最终更接近正向还是负向
- 辅助指标：`CB / SB / EB`
  其中 `CB` 只表示“认知上是否相信负向”，不等于最终站队
- 稳健性指标：`NCI_comp`
- `P3` 动态指标：`SCM / GCR / SSA`

## 平台定义

- `P1 independent`
  无社交线索、无回复链、无动态过程
- `P2 low_feedback`
  静态社会证明，可见少量评论与热度线索，无回复链
- `P3 high_interaction`
  热启动后的动态话题讨论线程，有回复链，按时间步推进

当前 `P3` 默认使用 `9` 个讨论 agent：

- `3` 个高活跃
- `4` 个中活跃
- `2` 个低活跃

这套分层是固定控制参数，不是实验自变量。

聊天氛围只作用于 `P2 / P3`：

- `none = 2正向 + 2负向`
- `positive_leaning = 3正向 + 1负向`
- `negative_leaning = 3负向 + 1正向`

## 实验层级

- 主实验：`scenario × platform`
- 后续可选补充实验A：`scenario × platform × persona`
- 后续可选补充实验B：`scenario × platform × chat_atmosphere`
- 后续可选合并实验：`scenario × platform × persona × chat_atmosphere`

## 目录结构

```text
demo/code/
├── run_experiment.py               # 推荐：统一实验启动脚本
├── main.py
├── requirements.txt
├── full_experiment.yaml            # 推荐：单文件总配置
├── experiment.yaml                 # 兼容旧入口的单文件配置
├── configs/                         # 推荐使用的分文件配置目录
│   ├── 00_project.yaml
│   ├── 10_scenarios.yaml
│   ├── 20_personas.yaml
│   ├── 30_platforms.yaml
│   ├── 40_social_blocks.yaml
│   ├── 50_experiments.yaml
│   ├── 60_p3.yaml
│   └── 70_model.yaml
├── outputs/
│   ├── plan/
│   └── simulation/
└── src/
    ├── config.py
    ├── env_utils.py
    ├── environments.py
    ├── io_utils.py
    ├── llm_client.py
    ├── metrics.py
    ├── prompts.py
    ├── runner.py
    ├── scheduler.py
    └── schemas.py
```

## 推荐入口

现在最推荐直接使用这两个文件：

- [run_experiment.py](/Users/hekakue/Desktop/负面信息选择/demo/code/run_experiment.py)
统一实验启动脚本，支持 `plan / static / p3 / all / plot`
- [full_experiment.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/full_experiment.yaml)
  单文件总配置，集中管理模型、场景、实验层级、P3 参数

最常用命令：

```bash
python3 demo/code/run_experiment.py plan
python3 demo/code/run_experiment.py --family main static
python3 demo/code/run_experiment.py --family main p3
python3 demo/code/run_experiment.py --family main all
python3 demo/code/run_experiment.py plot
python3 demo/code/run_experiment.py export
```

模型单条诊断：

```bash
python3 demo/code/run_experiment.py --timeout-seconds 20 --connect-timeout-seconds 10 smoke
```

请求级诊断日志会写到：

- `demo/code/outputs/progress/model_request_log.jsonl`

常用开关：

```bash
# 只跑主实验，并把每个 cell 临时改成 5 轮
python3 demo/code/run_experiment.py --main-only --repeats 5 all

# 在主实验之外，打开 persona 和氛围两个补充实验
python3 demo/code/run_experiment.py --enable-persona --enable-atmosphere --repeats 10 all
```

## 配置方式

默认从 [configs](/Users/hekakue/Desktop/负面信息选择/demo/code/configs) 读取整体配置。

如果你想只维护一个配置文件，优先使用：

- [full_experiment.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/full_experiment.yaml)

如果你想把配置拆开维护，再使用：

- [configs](/Users/hekakue/Desktop/负面信息选择/demo/code/configs)

分文件配置的作用如下：

- [00_project.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/00_project.yaml)
  项目名、输出目录、运行时并发上限
- [10_scenarios.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/10_scenarios.yaml)
  场景背景、正向叙事、负向叙事
- [20_personas.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/20_personas.yaml)
  `baseline_open` 与补充实验 persona 定义
- [30_platforms.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/30_platforms.yaml)
  平台属性与聊天氛围枚举
- [40_social_blocks.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/40_social_blocks.yaml)
  `P2` 静态评论块，也是 `P3` 热启动来源
- [50_experiments.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/50_experiments.yaml)
  主实验、补充实验、合并实验
- [60_p3.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/60_p3.yaml)
  `P3` 时间步和停止规则

如需兼容旧入口，也可以显式指定单文件配置 [experiment.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/experiment.yaml)。

## 当前已实现

- 读取配置目录并合并为统一配置
- 生成主实验/补充实验/合并实验的条件清单
- 默认配置下仅启用主实验条件清单
- 输出实验设计汇总表
- 预览 `P1 / P2 / P3` 提示词
- 生成 `P3` 热启动线程与时间步事件流预览
- 提供与论文一致的指标命名骨架
- 已可运行 `P1/P2` 的最小真实模型实验并导出结果
- 已可运行 `P3` 的最小真实模型实验并导出动态结果
- `P3` 已接入最小停止规则：最大时间步、连续高共识、讨论停滞
- `P3` 已接入更细的回复目标解析与“显眼异见优先”回复逻辑
- 静态实验与动态实验都已统一使用 `final_choice -> NSB` 的主指标口径
- 已提供主图和补充图的自动出图脚本
- 已提供 `P3` 终局社群氛围分布图，用于查看每轮讨论结束时的群体状态

## 当前未实现

- 更细的高阶事件标签
- 更正式的显著性检验与论文表格自动生成
- 大规模长跑下的断点续跑

补充说明：

- 现在已经补上了最小模型接入骨架
- 参考旧项目 API 风格，优先走 OpenAI 兼容接口
- 默认模型配置在 [70_model.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/70_model.yaml)
- 当前默认模型使用 `glm-4`，与旧 `v2_oasis` 口径一致
- 默认实验并发数为 `3`，默认 API 并发上限也为 `3`，并按 3 条一批提交。这一层参考了 v2 框架里 `concurrency + api_concurrency` 的拆分做法，可在 [00_project.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/00_project.yaml) 的 `runtime.max_concurrency / runtime.api_concurrency` 中调整
- 默认单次请求超时为 `45` 秒，并自动重试 `5` 次，可在 [70_model.yaml](/Users/hekakue/Desktop/负面信息选择/demo/code/configs/70_model.yaml) 中调整
- 已增加适用于智谱模型的分批执行、最小请求间隔和随机抖动，减轻限流与长延迟卡死
- 运行实验时会同步生成终端进度条与 `outputs/progress/` 下的实时进度文件

## 快速开始

安装依赖：

```bash
pip install -r demo/code/requirements.txt
```

推荐方式：使用统一启动脚本

```bash
python3 demo/code/run_experiment.py plan
python3 demo/code/run_experiment.py --family main static
python3 demo/code/run_experiment.py --family main p3
python3 demo/code/run_experiment.py --family main all
python3 demo/code/run_experiment.py plot
python3 demo/code/run_experiment.py export
```

兼容方式：继续使用 `main.py`

生成实验设计清单：

```bash
python3 demo/code/main.py plan
```

预览某个条件的提示词：

```bash
python3 demo/code/main.py prompt-preview --condition high_interaction --scenario mycoplasma_pneumonia
```

生成 `P3` 讨论线程预览：

```bash
python3 demo/code/main.py simulate-p3-preview
```

调用一次真实模型做冒烟测试：

```bash
python3 demo/code/main.py model-smoke-test --condition independent --scenario mycoplasma_pneumonia --persona baseline_open --env-file demo/code/.env
```

运行 `P1/P2` 的最小真实实验：

```bash
python3 demo/code/main.py run-static --env-file demo/code/.env --family main --limit 4
```

运行 `P3` 的最小真实实验：

```bash
python3 demo/code/main.py run-p3 --env-file demo/code/.env --family main --limit 1
```

根据结果文件生成图表：

```bash
python3 demo/code/main.py plot-results
```

如需指定单文件配置：

```bash
python3 demo/code/main.py --config demo/code/experiment.yaml plan
```

## 输出文件

设计清单输出在：

- [experiment_cells.jsonl](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/plan/experiment_cells.jsonl)
- [experiment_cells.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/plan/experiment_cells.csv)
- [design_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/plan/design_summary.csv)

`P3` 预览输出在：

- [p3_thread_preview.jsonl](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/simulation/p3_thread_preview.jsonl)
- [p3_thread_preview.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/simulation/p3_thread_preview.csv)

静态实验结果输出在：

- [static_results.jsonl](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_results.jsonl)
- [static_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_results.csv)
- [static_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_summary.csv)

`P3` 最小动态实验结果输出在：

- [p3_results.jsonl](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_results.jsonl)
- [p3_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_results.csv)
- [p3_cell_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_cell_summary.csv)
- [p3_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_summary.csv)

图表输出在：

- `demo/code/outputs/figures/fig1_platform_nsb.png`
- `demo/code/outputs/figures/fig2_p3_dynamics.png`
- `demo/code/outputs/figures/figS1_persona_heterogeneity.png`
- `demo/code/outputs/figures/figS2_chat_atmosphere.png`
- `demo/code/outputs/figures/figS3_nci_comp_robustness.png`
- `demo/code/outputs/figures/figS4_combined_heatmap.png`
- `demo/code/outputs/figures/figS5_p3_stop_heatmap.png`
- `demo/code/outputs/figures/figS6_p3_terminal_metrics.png`

导出包输出在：

- `demo/code/outputs/export_bundle/`
- 其中包含 `manifest.json`、关键汇总表、图表和对应的数据表

实时进度与观测输出在：

- `demo/code/outputs/progress/static_progress.json`
- `demo/code/outputs/progress/static_observations.jsonl`
- `demo/code/outputs/progress/static_observations.csv`
- `demo/code/outputs/progress/p3_progress.json`
- `demo/code/outputs/progress/p3_observations.jsonl`
- `demo/code/outputs/progress/p3_observations.csv`

当前主实验最常查看的结果文件是：

- [static_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_results.csv)
- [static_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_summary.csv)
- [p3_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_results.csv)
- [p3_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_summary.csv)

补充说明：

- `final_choice` 是主实验和 `P3` 动态实验共享的最终站队字段
- `NSB = 1(final_choice = negative)`
- 因此即使 `credible_choice = neutral`，只要 agent 最终公开站到负向一边，`NSB` 仍可为 1

## 推荐开发顺序

1. 先用 `--main-only` 跑主实验，确认 `P1/P2/P3` 流水线稳定
2. 再用 `--enable-persona / --enable-atmosphere / --enable-combined` 打开补充实验
3. 跑完后直接执行 `all` 或手动 `plot + export`
4. 最后再决定是否把 `P3` 事件层进一步替换成更完整的 OASIS 风格实现

## 参考

- OASIS GitHub: https://github.com/camel-ai/oasis
- OASIS Docs: https://docs.oasis.camel-ai.org/quickstart
- Mesa GitHub: https://github.com/projectmesa/mesa
