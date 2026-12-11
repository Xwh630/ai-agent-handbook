---
适配框架版本: 通用方法论 · 项目快照不写死
最后校验: 2026-12-11
上游变更监控: GitHub API / 项目 release / Radar 周报
---

# 第 28 章：2026 项目雷达 — 把热度变成可验证判断

> GitHub 上的“顶流”每小时都在变化。真正值得带走的不是一份 star 排名，而是
> 一套判断项目的框架：它解决哪一层问题、有哪些失效模式、证据是否支持把它放进
> 你的生产系统。

---

## 28.1 Star 是信号，不是证据

Star 至少混入了五种东西：

1. 真实使用；
2. 收藏与观望；
3. 活动与话题效应；
4. 发布时间窗口；
5. 机器人或异常增长。

所以本章不写死 star 数。仓库的 [`data/stars.json`](https://github.com/Xwh630/ai-agent-handbook/blob/main/data/stars.json) 可以作为
带日期的快照，但推荐决策必须结合：

| 维度 | 要检查什么 |
|---|---|
| 问题边界 | 它解决的是模型、框架、工具、数据还是交互层？ |
| 维护活性 | 最近 release、issue 响应、破坏性变更和迁移路径 |
| 可复现性 | 最小示例能否在干净环境运行？ |
| 安全边界 | 工具权限、沙箱、提示注入、依赖与供应链 |
| 可观测性 | trace、错误、成本、回放是否进入一等接口 |
| 可替换性 | 数据与状态能否导出，是否被私有格式锁死 |
| 许可证 | 商用、修改、分发与托管限制 |
| 生产证据 | 是否有运行、测试、发布和事故复盘，而不只是 demo |

只要一个项目回答不了其中三项，就不应仅凭“大家都在用”进入生产。

---

## 28.2 六种项目形态，而不是六家公司

下面这些项目可以当案例，但请把它们当作**形态代表**，而不是永久冠军。

### 1. 成长型记忆与个人 Agent

代表目录：[`NousResearch/hermes-agent`](https://github.com/NousResearch/hermes-agent)

它代表的是“跨会话状态”这一层：用户偏好、历史任务和长期上下文如何存储、检索、
纠错与遗忘。

要追问：

- 记忆是工作记忆、情景记忆还是用户级事实？
- 错误记忆如何撤销？
- 冲突记忆如何处理？
- 隐私删除能否传播到索引、缓存和备份？
- 记忆是否成为提示注入的持久载体？

对应：[第 14 章](14-memory-state.md)、[第 25 章](25-harness-engineering.md)、
[第 27 章](27-context-engineering.md)。

### 2. Web 数据与抓取基建

代表目录：[`firecrawl/firecrawl`](https://github.com/firecrawl/firecrawl)

它代表的是“把原始网页变成 Agent 可消费数据”的一层。抓取、清洗、规范化、缓存
和反爬是独立工程问题，不应在每个 Agent 里重复实现。

要追问：

- 原始来源和抓取时间是否保留？
- 失败页面与空内容是同一件事吗？
- 提示注入内容是否被当作数据隔离？
- 缓存更新、版权与隐私边界如何处理？

对应：[第 6 章](06-llamaindex-rag.md)、[第 19 章](19-agent-toolkit.md)、
[第 30 章](30-agent-evals.md)。

### 3. 工程品味与编码 Agent 约束

代表目录：[`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail)

它代表“把团队工程品味写成 Agent 约束”的方向。与其要求模型更聪明，不如明确：

- 优先删除代码，而不是增加抽象；
- 每个新依赖必须证明必要性；
- 不写未请求的功能；
- 先复现 bug，再修改；
- 变更后必须运行验证。

这类规则适合放进 Skill、AGENTS.md、系统提示词或代码审查策略，但需要测试其
触发率与误伤率。对应：[第 26 章](26-agent-skills.md)、
[第 27 章](27-context-engineering.md)。

### 4. 角色化 Subagent 与责任边界

代表目录：[`msitarzewski/agency-agents`](https://github.com/msitarzewski/agency-agents)

它代表“把不同职责拆成不同 Agent”的分发方式。角色名不是关键，关键是：

- 每个角色的输入与输出合同；
- 谁拥有最终决策权；
- 谁可以调用哪些工具；
- 冲突时如何仲裁；
- 能否回放一次完整协作。

角色越多，协调成本、上下文重复和权限扩散越高。对应：
[第 13 章](13-collaboration-patterns.md)、[第 4 章](04-crewai.md)。

### 5. 可视化编排与低代码

代表目录：[`langflow-ai/langflow`](https://github.com/langflow-ai/langflow)

它代表“把 Agent 结构变成可视化画布”的一层。画布能降低原型门槛，但也容易让
人只看到节点，看不到：

- 状态在哪里持久化；
- 失败在哪里升级；
- 权限在哪里生效；
- trace 是否能还原；
- 版本变化后旧画布是否仍可运行。

对应：[第 7 章](07-dify.md)、[第 18 章](18-selection-guide.md)。

### 6. 系统提示词与行为语料

代表目录：
[`x1xhlol/system-prompts-and-models-of-ai-tools`](https://github.com/x1xhlol/system-prompts-and-models-of-ai-tools)

这类仓库适合做模式研究，不适合直接复制。阅读重点是：

- 如何声明工具边界；
- 如何安排上下文顺序；
- 如何要求引用与拒绝；
- 如何避免工具选择歧义；
- 如何把安全规则写成可执行约束。

提示词是行为代码，不是“灵感文案”。复制前要确认来源、许可证、版本和适用场景。
对应：[第 2 章](02-reaact-from-scratch.md)、[第 26 章](26-agent-skills.md)、
[第 27 章](27-context-engineering.md)。

---

## 28.3 用 Agent ROS 评估一个热门项目

不要问“值不值得学”，先问“能不能被证据评估”。

| 维度 | 对开源项目的检查 |
|---|---|
| 结果契约 | 文档是否定义成功、失败与不支持场景？ |
| 上下文供给 | 是否说明上下文来源、预算和裁剪？ |
| 持久状态 | checkpoint、恢复和 schema 迁移是否公开？ |
| 失败恢复 | 重试、熔断、升级是否可配置并测试？ |
| 权限与安全 | 默认权限、审批、沙箱与注入防护是否清晰？ |
| 观测回放 | trace 是否是一等数据，而非调试日志？ |
| 评测 | 是否有版本化测试集、基线和对失败样例的回归？ |
| 单位经济 | 是否提供 token/延迟/成本的预算与度量？ |

如果项目只是框架或 SDK，某些维度应由使用方实现。报告时应写“责任边界”，不要
把框架不负责的能力当作缺陷。

---

## 28.4 一张项目评估备忘录

```markdown
## Project memo

- Project / revision / date:
- Problem layer:
- Licence:
- Smallest reproducible example:
- Tool and data boundaries:
- State ownership:
- Failure and human escalation:
- Trace and replay:
- Evaluation evidence:
- Cost model:
- Adoption / exit plan:
```

每次引入新依赖前写一页。六个月后，团队会感谢这份“为什么选它、何时该退出”的
记录。

---

## 28.5 什么时候不该追新项目

- 当前问题只是提示词或流程问题；
- 新项目只替代了一层薄封装；
- 无法导出状态与数据；
- 没有明确的退出路径；
- 许可证或供应链不可接受；
- 为了“跟上趋势”而增加一个长期维护面。

最成熟的选择经常是：用现有系统 + 一个更清楚的契约 + 一条更强的证据门禁。

---

## 28.6 本章小结

- 热度是信号，不是证据。
- 先判断项目属于哪一层，再判断它是否适合你的约束。
- 用八维可靠性模型评估项目，但尊重框架与应用的职责边界。
- 项目 memo 比 star 列表更保值。
- 趋势应该沉淀成测试、协议和运维能力，而不是永久增加依赖。

## 延伸阅读

- [内容架构与退休规则](../docs/content-architecture.md)
- [第 18 章 · 选型决策树](18-selection-guide.md)
- [第 25 章 · 可靠性契约](25-harness-engineering.md)
- [Agent Radar](../radar/README.md)：带日期的观察，不是永久推荐

> 最后校验：2026-12-11。项目状态、许可证和版本以各项目官方仓库当期信息为准。
