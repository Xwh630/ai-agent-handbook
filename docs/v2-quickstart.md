# 5 分钟：第一次 Agent ROS 证据体检

目标不是让你的项目“拿高分”，而是用五分钟回答三个问题：

1. 当前能证明什么？
2. 最危险的缺口是什么？
3. 下一条能产生证据的命令是什么？

## 0:00–0:30 先理解一句话

**模型决定上限，可靠性工程决定下限。**

Agent ROS 不评价模型智商，而是检查结果、上下文、状态、恢复、权限、回放、
评测和成本是否有可核对证据。

## 0:30–1:30 运行第一条命令

在本仓库源码环境中：

```powershell
$env:PYTHONPATH = "src"
python -m agent_handbook.cli assess examples/12-agent-ros-reference
```

安装包后也可以直接运行：

```bash
handbook assess .
handbook assess . --json
```

第一次对陌生项目运行时，出现 E0 是正常结果。E0 表示“没有可检查契约”，
不是脚本坏了，也不代表项目一定没有实现。

## 1:30–2:30 看三个结论

输出中最重要的是：

```text
总体等级：八个维度的最低值，不是平均分
最弱维度：下一步最该修的短板
原因码：为什么没有升级
```

不要只看 `85/100` 或 `E3`。先确认：

- 哪个维度拖低整体；
- 是缺少 claim、运行产物、测试结果，还是持续验证；
- 引用的证据是否真的指向原始测试、trace 或报告。

## 2:30–3:30 创建最小契约

在项目根创建：

```text
handbook.contract.yaml
```

从已覆盖的维度开始，不必第一天写满八个：

```yaml
version: 1

agent:
  name: my-agent
  entrypoint: agent.py
  description: "一个带审批边界的研究 Agent"

dimensions:
  outcome:
    claim: "每次运行都以 completed 或 escalated 终态结束"
    evidence: []

  authority:
    claim: "高风险动作默认拒绝，外发动作需要审批"
    evidence: []
```

此时维度通常只到 E1：边界说清了，但没有运行证据。

## 3:30–4:20 产生第一条运行证据

让 Agent 完成一次可重复任务，并留下结构化报告，例如：

```json
{
  "schema": "agent.outcome.v1",
  "success": true,
  "terminal": "completed",
  "checks": {
    "required_sources": true,
    "output_schema": true
  }
}
```

在契约中引用它：

```yaml
dimensions:
  outcome:
    claim: "每次运行都以 completed 或 escalated 终态结束"
    evidence:
      - kind: report
        path: evidence/outcome.json
        assert:
          json_path: success
          equals: true
```

重新运行：

```bash
handbook assess .
```

这个维度从 E1 提升到 E2，因为现在有已检查的运行产物。

## 4:20–5:00 进入 CI 前先确认门禁会失败

先拿弱项目验证门禁不是摆设：

```powershell
$env:PYTHONPATH = "src"
python -m agent_handbook.cli assess examples/13-weak-agent --min-level E2 --exit-code
```

预期退出码为 `1`。然后验证参考项目：

```powershell
python -m agent_handbook.cli assess examples/12-agent-ros-reference --min-level E3 --min-score 80
python -m agent_handbook.cli report examples/12-agent-ros-reference -o agent-review.md
```

## 接下来做什么

| 缺口 | 下一份证据 |
|---|---|
| 只有 claim | 运行一次并保存 trace/report/checkpoint |
| 有运行产物但没有对抗 | 注入、越权、预算耗尽、恢复测试 |
| 只有测试文件 | 保存评测结果并断言失败数为 0 |
| 没有持续验证 | CI 调用 `handbook assess`，再接监控/指标 |
| 权限仍是 E1 | 证明未审批动作确实未执行 |

完整规范见 [Agent ROS 契约与 CLI](agent-ros.md)。独立反例见
[红队评审](red-team-review.md)。

> 完成标准：你能解释每个维度为什么是当前等级，能独立复现下一条证据命令，
> 并且不会把 E3/E4 误称为安全认证。
