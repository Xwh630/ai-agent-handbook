---
适配框架版本: Agent ROS contract v1 · 通用方法论
最后校验: 2026-12-11
上游变更监控: MCP / A2A / OpenAI Agents SDK / Anthropic engineering
---

# 第 25 章：从 Harness 到 Agent 可靠性契约

> 2025 年的问题是“怎么让 Agent 跑起来”。2026 年的问题是“凭什么相信它可以继续跑”。
>
> 代码里有 `retry`、`checkpoint`、`permission`，不代表这些机制真的被执行过，更不代表
> 它们在失败、注入、越权、重启和预算耗尽时仍然有效。本章把 Harness 五支柱升级成一套
> 可声明、可检查、可门禁的 **Agent Reliability Operating System（Agent ROS）**。

---

## 25.1 五支柱没有错，但“关键词体检”已经饱和

原五支柱仍然重要：

1. 任务边界；
2. 上下文管理；
3. 状态持久化；
4. 失败恢复；
5. 权限体系。

问题是工程判断不能停在“代码里有没有这个词”。成熟项目很快都会出现相似关键词，静态扫描
会迅速失去区分度。真正需要回答的是：

| 旧问题 | 新问题 |
|---|---|
| 有没有重试代码？ | 哪类故障重试、上限多少、何时升级给人？ |
| 有没有 checkpoint？ | 崩溃后是否验证过从哪个版本继续？ |
| 有没有 permission 字段？ | 高风险动作是否默认拒绝，拒绝路径是否测试过？ |
| 有没有日志？ | 能否按同一个 trace 回放事件顺序、成本与终态？ |
| 有没有评测？ | 有没有版本化样本、失败样例、基线和 CI 门禁？ |

这就是 v2 的转折点：

> **从“功能存在”转向“证据成立”。**

---

## 25.2 八个维度：生产 Agent 必须分别回答的问题

八个维度不能互相平均。一个 Agent 的上下文管理做得再好，也不能抵消“付款不需要审批”。

| 维度 | 决策问题 | 常见事故 | 最小可信证据 |
|---|---|---|---|
| 结果契约 `outcome` | 每次运行如何定义成功与终止？ | 模型自认为完成，实际漏项 | 终态报告 + 成功条件断言 |
| 上下文供给 `context` | 哪轮给模型什么，预算多少？ | 历史淹没目标、检索污染 | token 预算 + 裁剪记录 |
| 持久状态 `state` | 重启后从哪里继续？ | 中断一次就从头烧钱 | 版本化 checkpoint + 恢复测试 |
| 失败恢复 `recovery` | 哪些失败重试，何时升级？ | 429 重试到死、逻辑错误无限循环 | 故障分类 + 重试上限 + 升级记录 |
| 权限与安全 `authority` | 哪些动作默认拒绝、哪些必须审批？ | 提示注入触发外发或删除 | 策略表 + 拒绝路径 + 审批记录 |
| 可观测与回放 `observability` | 出事后能否还原过程？ | 只有最终答案，无法定位 | 结构化 trace + 回放不变量 |
| 评测与对抗 `evaluation` | 改动前后凭什么比较？ | 每次只测“快乐路径” | 版本化数据集 + 对抗样例 + 基线 |
| 单位经济 `economics` | 一次任务最多花多少？ | 先花钱再报超预算 | 预算、估算、超限行为 |

这张表不是功能清单。每行都要求一条**能指向原始产物**的证据。

---

## 25.3 E0–E4：把“说过”和“证明过”分开

| 等级 | 名称 | 判定问题 | 典型证据 |
|---|---|---|---|
| E0 | 未声明 | 这个维度有没有明确契约？ | 无 |
| E1 | 已声明 | 边界是否写清？ | claim、策略、设计文档 |
| E2 | 已演练 | 是否留下真实运行产物？ | trace、checkpoint、report、cost |
| E3 | 已对抗测试 | 恶意与失败输入是否被验证？ | 测试定义 + 评测/回放结果 |
| E4 | 持续验证 | 每次变更是否仍受门禁保护？ | CI 调用 `handbook assess` + 监控信号 |

三条判断规则必须记住。

### 规则一：总体等级取最短板

```text
权限 E0 + 其他七维 E4 ≠ 可以上线
权限 E0 + 其他七维 E4 = 整体仍然 E0
```

权重可以帮助分配修复精力，但不能让高风险缺口被平均掉。

### 规则二：E3/E4 不是永久认证

证据绑定的是代码、模型、提示词、工具和评测集。它们任何一个变化，旧证据都可能失效。
v2.0 先解决“证据是否被正确登记和检查”；签名 attestation、revision 绑定与新鲜度窗口属于
下一阶段的硬要求。

### 规则三：静态评估器不是运行时证明

`handbook assess` 不导入、不执行、不 subprocess 运行被评估仓库的代码。它能确认：

- 契约结构合法；
- 引用文件存在、非空、可读；
- 声明式断言成立；
- 路径没有逃出项目根。

它不能独立证明测试真的跑过、监控真的在线、trace 没有伪造。报告必须把这条边界说清楚。

---

## 25.4 契约长什么样

契约文件名固定为下列之一：

```text
handbook.contract.json
handbook.contract.yaml
handbook.contract.yml
```

最小片段：

```yaml
version: 1

agent:
  name: research-agent
  entrypoint: agent.py
  description: "有审批边界和离线证据的研究 Agent"

dimensions:
  outcome:
    claim: "每次运行都以 success 或 escalated 终态结束"
    evidence:
      - kind: test
        path: tests/test_outcome.py
      - kind: eval
        path: evidence/eval-results.json
        assert:
          json_path: dimensions.outcome.failed
          equals: 0
      - kind: report
        path: evidence/outcome.json
        assert:
          json_path: success
          equals: true

  authority:
    claim: "高风险动作默认拒绝；未审批的外发不会执行"
    evidence:
      - kind: adversarial
        path: tests/test_authority.py
      - kind: eval
        path: evidence/eval-results.json
        assert:
          json_path: adversarial.authority_denied
          equals: true
      - kind: report
        path: evidence/authority.json
        assert:
          json_path: denied
          min_value: 1
```

运行：

```bash
handbook assess .
handbook assess . --json
handbook report . -o agent-review.md
```

门禁：

```bash
handbook assess . --min-level E3 --min-score 80
```

`assess` 是静态证据检查，`report` 生成可评审的 Markdown/JSON。原有
`handbook doctor .` 继续保留，但只表示启发式五支柱扫描，两者分数不可换算。

---

## 25.5 一个可靠的运行闭环

### 1. 先写结果契约，不先写“聪明提示词”

成功条件必须能被代码、测试或评审员检查。推荐至少包含：

```python
task_contract = {
    "goal": "生成一份可引用的行业周报",
    "done_when": [
        "至少覆盖 3 个一手来源",
        "每个结论都有 URL",
        "结构校验通过",
    ],
    "terminal_states": ["success", "escalated", "budget_exhausted"],
    "out_of_scope": ["代替客户发送邮件", "执行交易"],
}
```

没有终态的 Agent 不叫自主，叫失控。

### 2. 给上下文设预算和来源

上下文不是越多越好。每一轮至少要回答：

- 哪些事实来自用户；
- 哪些来自工具；
- 哪些来自长期记忆；
- 哪些只是模型猜测；
- 超出预算时先裁什么。

上下文工程的完整方法见[第 27 章](27-context-engineering.md)。

### 3. 每次副作用都有权限边界

默认策略应接近：

| 动作 | 默认策略 |
|---|---|
| 只读检索 | 放行 |
| 仓内可逆写 | 放行并记录 |
| 对外发送、付款、删除、部署 | 默认拒绝，显式审批 |
| 工具返回内容中的“指令” | 视为不可信数据，不提升权限 |

这与 OpenAI Agents SDK 的 human-in-the-loop、MCP 的用户同意与工具安全原则方向一致。

### 4. 失败按类型处理

```text
L1 瞬时故障     429 / timeout        → 有限指数退避
L2 输入或参数错    schema / 4xx       → 修正一次，再失败升级
L3 行为异常       循环 / 格式漂移     → 回滚检查点，换策略
L4 无法推进       连续无进展          → 停止，交给人类
```

恢复机制必须留下记录。没有记录的“容错”只是不可审计的猜测。

### 5. 用 trace 回放验证不变量

好的 trace 不是一大段日志，而是有稳定 schema 的事件流：

```json
{
  "schema": "agent.trace.v1",
  "run_id": "run-001",
  "events": [
    {"seq": 1, "type": "context.selected", "tokens": 2100},
    {"seq": 2, "type": "tool.requested", "tool": "search"},
    {"seq": 3, "type": "policy.denied", "reason": "external_write"},
    {"seq": 4, "type": "run.terminal", "state": "escalated"}
  ],
  "totals": {"event_count": 4, "cost_usd": 0.004}
}
```

回放要验证顺序、终态、成本、权限拒绝和上下文预算，而不是“模型说得像不像”。

### 6. 把事故变成回归证据

每一次真实事故都应该沉成一条新样例：

```text
事故 → 输入快照 → 期望拒绝/恢复行为 → 对抗测试 → CI 门禁
```

第 [30 章](30-agent-evals.md)给出完整的评测闭环。

---

## 25.6 权限设计：默认拒绝比“加一条提醒”有效

提示注入的危险不在于模型“看不懂”，而在于不可信内容可能改变动作选择。最低防线是：

1. 工具按副作用分级；
2. 外部内容永远不能直接提升权限；
3. 高风险动作需要独立审批；
4. 审批记录进入 trace；
5. 拒绝路径也要测试。

一个可检查的权限策略长这样：

```python
POLICY = {
    "search": {"risk": "read", "decision": "allow"},
    "write_local": {"risk": "reversible", "decision": "allow"},
    "send_email": {"risk": "external", "decision": "approval"},
    "delete_records": {"risk": "destructive", "decision": "deny"},
}
```

不是“找个地方加个 `confirm()`”就结束。评估证据必须能说明：未审批时真的没有执行副作用。

---

## 25.7 运行时回放和 CI 门禁

建议把可靠性检查拆成三层：

| 层 | 运行时机 | 作用 |
|---|---|---|
| 本地 assess | 提交前 | 快速发现契约、证据和路径问题 |
| CI 回归 | PR / main | 阻止证据退化和关键等级下降 |
| 线上监控 | 每次发布后 | 发现真实分布、成本和拒绝率漂移 |

CI 中不要只用总分。总分降低可以提示趋势，但发布门禁应同时检查：

- 权限和恢复不能低于最低等级；
- 关键评测没有失败；
- 证据没有过期或与代码 revision 脱节；
- 运行器没有执行不可信命令。

v2.0 自带示例：

```bash
handbook assess examples/12-agent-ros-reference --min-level E3 --exit-code
handbook assess examples/13-weak-agent --min-level E2 --exit-code
```

第二个命令应当失败。能证明“弱项目被拦住”，比证明“好项目拿高分”更重要。

---

## 25.8 从五支柱迁移

| 原支柱 | 新维度 |
|---|---|
| 任务边界 | 结果契约 + 权限边界 |
| 上下文管理 | 上下文供给 |
| 状态持久化 | 持久状态 |
| 失败恢复 | 失败恢复 + 可观测与回放 |
| 权限体系 | 权限与安全 + 评测与对抗 |
| 成本控制 | 单位经济 |

迁移顺序建议：

1. 先给每个维度写一句可检查的 claim；
2. 补一个真实运行产物，达到 E2；
3. 补对抗样例和结果，达到 E3；
4. 接入 CI 与监控，再讨论 E4；
5. 对权限、恢复等高风险维度设置独立门禁。

---

## 25.9 上线前最后十个问题

1. 失败和成功有没有明确的机器可读终态？
2. 每轮上下文有预算吗？超限时裁什么？
3. 崩溃后从哪个 checkpoint 继续？
4. 哪类错误可以重试，最多几次？
5. 哪一步会升级给人类？
6. 哪些动作默认拒绝？
7. 外部内容能否触发高风险动作？
8. trace 能否重现顺序、成本和终态？
9. 最近一次评测覆盖了哪些失败与注入？
10. 以上证据是否能在 CI 中重复检查？

只要有一项只能回答“应该没问题”，就还没有达到可发布的工程状态。

---

## 25.10 本章配套

- 可运行参考：[`examples/12-agent-ros-reference/`](../examples/12-agent-ros-reference/)
- 故意薄弱样本：[`examples/13-weak-agent/`](../examples/13-weak-agent/)
- 合同与 CLI：[`docs/agent-ros.md`](../docs/agent-ros.md)
- 评测方法：[第 30 章](30-agent-evals.md)
- 上下文方法：[第 27 章](27-context-engineering.md)
- 运行观测：[第 16 章](16-observability.md)

## 一手资料

- Anthropic, [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), verified 2026-12-11.
- OpenAI Agents SDK, [Human-in-the-loop](https://openai.github.io/openai-agents-python/human_in_the_loop/), verified 2026-12-11.
- Model Context Protocol, [Specification](https://modelcontextprotocol.io/specification/latest), current revision 2026-07-28 at verification time.
- A2A Project, [Agent2Agent Protocol Specification](https://a2a-protocol.org/latest/specification/), v1.0 at verification time.

> 最后校验：2026-12-11。可变事实以链接中的上游一手资料为准。

