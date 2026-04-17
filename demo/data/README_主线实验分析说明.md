# 主线实验分析说明

本文档对应当前已经完成的主线实验结果，数据来源于：

- [static_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/static_results.csv)
- [static_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/static_summary.csv)
- [p3_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_results.csv)
- [p3_cell_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_cell_summary.csv)
- [p3_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_summary.csv)

## 1. 当前结果是否已经可以做分析

可以，但要分两层看。

### 1.1 可以较可靠分析的部分

- 主实验静态部分 `P1 / P2` 已完成
- 主实验动态部分 `P3` 已完成
- `P3` 的过程指标和 cell 级汇总已经完整可用

因此，当前已经可以分析：

- `P1 / P2 / P3` 三平台的主效应差异
- 两个事件背景下的 `NSB` 差异
- `P3` 的 `GCR / SSA` 过程特征
- `P3` 终局停止方式分布
- `P3` 每轮结束时的群体倾向与终局氛围

### 1.2 仍需保留说明的地方

- 静态结果里有 `1` 条失败记录
- `mycoplasma_pneumonia + P1` 实际有效观测是 `19` 条，不是 `20` 条
- 当前 `p3_cell_summary.csv` 是在补入新终局字段之前生成的，所以我额外从 `p3_results.csv` 推导了一份：
  - [p3_terminal_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_terminal_summary.csv)

因此：

- 当前主线结果可以用于阶段性分析和组会汇报
- 但如果后续要写正式论文结果，建议在新字段完全接入后再重跑一版归档

## 2. 当前能分析出的主要发现

### 2.1 静态阶段

见：

- [static_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/static_summary.csv)

当前 `NSB` 均值为：

- `influenza_a + P1`：`0.45`
- `influenza_a + P2`：`0.50`
- `mycoplasma_pneumonia + P1`：`0.7368`
- `mycoplasma_pneumonia + P2`：`0.65`

这说明：

- 甲流场景下，`P1` 和 `P2` 基本接近平衡
- 支原体肺炎场景下，即使在 `P1` 独立决策条件下，也已经表现出更强的负向选择倾向
- `P2` 的静态社会证明没有在两个场景中表现出统一方向的增量

换句话说：

- 当前主实验下，**事件背景本身的影响很强**
- `P1` 基线并不统一
- 这说明材料平衡仍然是后续分析必须特别说明的部分

### 2.2 动态阶段 P3

见：

- [p3_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_summary.csv)

当前 `P3` 汇总结果为：

- `influenza_a`
  - `mean_nsb = 0.8225`
  - `mean_gcr = 0.9183`
  - `mean_ssa = 0.6119`
  - `mean_final_timestep = 4.3`

- `mycoplasma_pneumonia`
  - `mean_nsb = 0.8519`
  - `mean_gcr = 0.9232`
  - `mean_ssa = 0.6701`
  - `mean_final_timestep = 4.4`

这说明：

- `P3` 中两种场景都表现出很高的负向倾向
- `P3` 中两种场景都迅速形成较高共识
- 大部分讨论在较早时间步就结束，而不是长期拉扯

### 2.3 P3 停止方式

根据：

- [p3_cell_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_cell_summary.csv)

当前 `40` 轮 `P3` 中：

- `35` 轮因 `high_consensus` 结束
- `5` 轮因 `max_timestep` 结束

这说明：

- 当前 `P3` 最典型的机制不是“讨论拖长后自然停滞”
- 而是“较快走向高共识”

## 3. 新增的终局归档

为了把“每轮结束时社群氛围和倾向”也存下来，我额外生成了：

- [p3_terminal_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/data/p3_terminal_summary.csv)

这份表记录了每个 repeat 结束时：

- 终局时间步
- 支持 `报道1` 的条数
- 支持 `报道2` 的条数
- 中性条数
- 回复/新评论/点赞/转发数量
- `terminal_group_tendency`
- `terminal_community_atmosphere`

## 4. 已生成的分析图

当前已经放在：

- [figures](/Users/hekakue/Desktop/负面信息选择/demo/data/figures)

包括：

- [主实验_静态NSB比较.png](/Users/hekakue/Desktop/负面信息选择/demo/data/figures/主实验_静态NSB比较.png)
  - 比较两个事件背景下 `P1 / P2` 的静态 `NSB`

- [主实验_P3动态指标汇总.png](/Users/hekakue/Desktop/负面信息选择/demo/data/figures/主实验_P3动态指标汇总.png)
  - 比较两个事件背景下 `P3` 的 `NSB / GCR / SSA`

- [主实验_P3停止原因分布.png](/Users/hekakue/Desktop/负面信息选择/demo/data/figures/主实验_P3停止原因分布.png)
  - 比较两个事件背景下 `P3` 的停止机制

- [主实验_P3终局社群氛围.png](/Users/hekakue/Desktop/负面信息选择/demo/data/figures/主实验_P3终局社群氛围.png)
  - 比较两个事件背景下 `P3` 每轮结束时的群体氛围分布

- [主实验_事件背景x平台_NSB热力图.png](/Users/hekakue/Desktop/负面信息选择/demo/data/figures/主实验_事件背景x平台_NSB热力图.png)
  - 以热力图形式同时呈现“事件背景 × 平台”的 `NSB` 差异

## 5. 当前阶段最适合的结论表达

建议在组会或阶段汇报里这样说：

1. 主线实验已经完整跑通，可以进行阶段性分析。
2. 当前结果显示，事件背景对 `P1/P2` 的影响很强，尤其是支原体肺炎场景下的负向倾向更高。
3. `P3` 动态互动会显著把群体推向更高的一致性与更高的负向倾向。
4. 当前最常见的 `P3` 结束机制是快速高共识，而不是长期讨论停滞。
5. 这些结果已经足够支持阶段性汇报，但正式论文前仍建议在最终 prompt 与终局字段完全固定后重跑一版。
