# P1 P2 P3 Prompt对比表

本文档用于快速核对当前代码中 `P1 / P2 / P3` 的 prompt 差异。  
对应代码见 [prompts.py](/Users/hekakue/Desktop/负面信息选择/demo/code/src/prompts.py)。

当前预览口径：
- 场景：`mycoplasma_pneumonia`
- persona：`baseline_open`
- `P2 / P3` 氛围材料：`none`
- `P3` 时间步：`t=1`

## 1. 总体对比

| 维度 | P1 | P2 | P3 |
|---|---|---|---|
| 用户角色 | 第一次刷到信息的普通用户 | 正在刷社交平台的普通用户 | 正在参与讨论线程的普通用户 |
| 社交线索 | 无 | 有静态评论和点赞 | 有热启动线程和动态可见讨论 |
| 回复链 | 无 | 无 | 有 |
| 时间结构 | 单次判断 | 单次判断 | 多时间步动态判断 |
| 当前状态输入 | 无 | 无 | 有，包含上一轮选择、动作、多数意见感知、风险唤起、参与倾向 |
| 可见材料 | 背景 + 报道1/报道2 | 背景 + 报道1/报道2 + 静态评论块 | 背景 + 报道1/报道2 + 初始线程 + 最新讨论窗口 |
| 动作输出 | 只有选择结果 | 只有选择结果 | 选择结果 + 行动类型 + 评论/回复目标 |
| 非重复约束 | 有 | 有 | 更强，额外限制不要复读最近评论 |
| 旧版 `reason_signal` 字段 | 已取消 | 已取消 | 已取消 |
| few-shot 示例 | 有 | 有 | 有，且包含 `planned_action` / `reply_target` |

## 2. 各平台实际输入模块

### P1

`P1` 只给模型看到：
- 任务说明
- 背景信息
- 报道1
- 报道2
- 判断规则
- 非重复要求
- few-shot 输出示例
- JSON 输出格式

`P1` 不会看到：
- 平台标签说明
- 聊天气氛说明
- 评论区
- 点赞
- 回复链

### P2

`P2` 在 `P1` 基础上新增：
- 可见社交材料
- 一句最小化补充说明：这些评论和点赞就是用户此刻刷到的显眼内容，不会继续更新，也没有回复链

`P2` 不会看到：
- 研究者标签式说明，如“静态社会证明条件”
- 聊天气氛标签
- 局部舆论摘要

### P3

`P3` 在 `P2` 基础上改为动态讨论结构，新增：
- 当前时间步
- 当前状态
- 线程初始基调
- 当前可见的最新讨论
- 动作规则：`post_comment / reply / like / repost / observe`
- `reply_target`

`P3` 不会看到：
- “这是高阶互动条件”这类研究者标签
- 研究者替它总结的“当前局部氛围偏向”

## 3. 共同保留的规则

三平台都保留了这些共同模块：
- 相对选择规则，而不是要求绝对确定
- 非重复要求
- few-shot JSON 示例
- 只输出 JSON，不输出额外解释

共同输出字段：

```json
{
  "final_choice": "report_1|report_2",
  "credible_choice": "report_1|neutral|report_2",
  "share_choice": "report_1|none|report_2",
  "comment_choice": "support_report_1|neutral|support_report_2",
  "like_choice": "report_1|none|report_2",
  "reason": "一句话说明你为什么更偏向这一边"
}
```

`P3` 额外输出：

```json
{
  "planned_action": "post_comment|reply|like|repost|observe",
  "public_comment": "一句简短评论",
  "reply_target": "要回复的 event_id"
}
```

## 4. 当前设计意图

- `P1`：只测个体在无社交线索下的基线判断。
- `P2`：在不引入动态互动的情况下，只加入静态社会证明。
- `P3`：在热启动基础上引入动态讨论、回复链和状态更新。

## 5. 当前版本最重要的改动

- 对 agent 隐藏了“正向/负向”标签，统一改为“报道1/报道2”。
- 每个实验单元内部会保留隐藏映射，结果文件新增 `report_1_polarity / report_2_polarity`，便于研究者恢复对应关系。
- 去掉了三平台中的研究者暴露信息，不再直接告诉模型自己处于哪种“实验条件”。
- 去掉了 `P1` 的平台说明和氛围说明。
- 去掉了 `P2/P3` 中显式暴露内部氛围变量的写法。
- 去掉了研究者替模型总结的社交摘要，改成只给原始可见材料。

## 6. 相关文件

- 真实 prompt 逻辑：[prompts.py](/Users/hekakue/Desktop/负面信息选择/demo/code/src/prompts.py)
- 完整 prompt 预览：[📋_P1_P2_P3_Prompt预览.md](/Users/hekakue/Desktop/负面信息选择/demo/📋_P1_P2_P3_Prompt预览.md)
