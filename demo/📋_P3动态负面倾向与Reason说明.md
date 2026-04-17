# P3动态负面倾向与Reason说明

## 1. P3 如何测量负面倾向

`P3` 不是一次性结果，而是一个时间步推进的动态过程，所以负面倾向需要分两层来看。

### 时间步层

每一条 `P3` 记录都会输出：

- `final_choice`
- `nsb`
- `reason`

其中：

- `final_choice = negative`
  表示这个 agent 在当前时间步最终更站到负向一边
- `nsb = 1`
  表示该条记录在当前时间步的负向选择偏向为负向
- `reason`
  表示这个 agent 在当前时间步为什么这样判断

所以 `P3` 的动态负面倾向可以理解为：

- 每一步、每个 agent 是否偏向负向
- 以及它此刻是因为什么线索偏向负向

### cell 层

一个 `P3 cell` 跑完后，还会聚合成：

- `mean_nsb`
- `final_nsb`
- `mean_gcr`
- `mean_ssa`
- `mean_scm`
- `stop_reason`

文件位置：

- [p3_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_results.csv)
- [p3_cell_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_cell_summary.csv)
- [p3_summary.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/p3_summary.csv)

建议这样理解：

- `mean_nsb`
  反映整个讨论过程平均有多偏负向
- `final_nsb`
  反映讨论结束时最后一步是否偏负向
- `mean_gcr`
  反映讨论中是否逐渐形成共识
- `mean_ssa`
  反映社交信号是否长期偏向负向
- `mean_scm`
  反映讨论过程中立场变化幅度有多大

一句话：

`P3` 的负面倾向不是单点值，而是“逐步选择 + 终局汇总”的组合。

## 2. 为什么要加 reason

之前 `P1 / P2 / P3` 只有：

- 选了哪边
- 信了哪边
- 愿不愿传播

但没有记录“为什么”。

现在每条模型输出都新增：

- `reason`

它的用途是：

- 帮助判断模型到底是被内容本身打动，还是被社交线索推动
- 检查 `P2` 中静态评论是否真的在影响判断
- 检查 `P3` 中 agent 每一步的偏向是沿着什么线索形成的

## 3. P1 / P2 中的 reason 怎么看

在 `P1 / P2` 中，`reason` 用来回答：

- 为什么最终更偏向报道1或报道2（研究者在统计阶段再映射回正负方向）
- 为什么愿意分享或公开表态

文件位置：

- [static_results.csv](/Users/hekakue/Desktop/负面信息选择/demo/code/outputs/results/static_results.csv)

如果后续做材料平衡性检查，`reason` 会特别有用，因为你能直接看见：

- 模型反复提到的是“门诊拥挤、恢复慢、风险被低估”
- 还是“正式通报、可控、恢复较快”

## 4. 现在建议的读法

- 看 `P1 / P2`
  先看 `final_choice + reason`
- 看 `P3`
  先看 `p3_results.csv` 中每一步的 `nsb + reason`
  再看 `p3_cell_summary.csv` 的 `mean_nsb / final_nsb / stop_reason`

这样就能同时看到：

- 最终站队结果
- 动态演化过程
- 以及每一步背后的主观理由
