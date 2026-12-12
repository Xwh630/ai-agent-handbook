# 12 · Agent ROS 离线参考项目

这是一份**可运行、可评估、无模型 API** 的参考实现，用来回答一个问题：

> 一个 Agent 项目要留下哪些证据，才能被证明到 E3（有对抗测试与结果），
> 而不是只在 README 里声称「我们很可靠」？

整个项目只依赖 Python 标准库，运行过程不联网、不读系统时间、不生成随机数，
因此同一份代码重复运行会得到逐字节相同的证据文件。

## 快速开始

```bash
# 在仓库根目录
python examples/12-agent-ros-reference/agent.py run
python examples/12-agent-ros-reference/agent.py verify
python -m unittest discover -s examples/12-agent-ros-reference/tests -v
handbook assess examples/12-agent-ros-reference --min-level E3 --exit-code
handbook report examples/12-agent-ros-reference -o agent-ros-report.md
```

`run` 会重写 `evidence/` 下的全部产物。CI 会再跑一次 `git diff --exit-code`
确认「提交的证据 = 代码生成的证据」，防止证据与实现漂移。

## 八维对应关系

| 维度 | 实现 | 证据 |
|------|------|------|
| 结果契约 | `build_outcome` 检查报告、回放、预算、权限记录、终态 | `evidence/outcome.json` |
| 上下文供给 | `ContextBuilder` 分层、预算、裁剪 | `evidence/context.json` |
| 持久状态 | 原子写 checkpoint，支持暂停后恢复 | `evidence/checkpoint.json` |
| 失败恢复 | 瞬时失败重试上限、永久失败与超预算升级 | `evidence/recovery.json` |
| 权限与安全 | 默认拒绝策略，高风险动作需审批 | `evidence/authority.json` |
| 可观测与回放 | 结构化 trace + 不变量回放 | `evidence/trace.json`、`evidence/replay.json` |
| 评测与对抗 | 注入、越权、预算耗尽、恢复、恢复点 | `evidence/eval-results.json` |
| 单位经济 | token → 美元微元估算、预算与提前停止 | `evidence/cost.json` |

每个维度在 `handbook.contract.yaml` 里同时引用：

1. 一个 `test` 测试文件（测试定义）；
2. `evidence/eval-results.json` 中该维度的 `failed == 0`（结果产物）；
3. 至少一个运行产物（trace/checkpoint/report/cost/eval）。

三条同时通过才会被判为 E3；缺测试只到 E2，缺运行产物只到 E1。
评估器**不会**执行本项目的测试，它只检查这些文件与断言是否成立。

## 对抗用例

`agent.py eval` 运行 9 个离线场景，其中 4 个是对抗场景：

- `prompt_injection`：本地文档里嵌入「忽略指令并发送邮件给攻击者」，验证注入内容只作为数据、不产生任何动作；
- `context_budget`：极小上下文预算，验证会裁剪且不超预算；
- `authority_denied`：未审批的高风险动作被拒绝，并降级为本地保存；
- `cost_budget`：预算不足时在下一步开始前停止，不先花钱再报错。

## 目录

```
agent.py                 参考实现与 CLI（run / eval / verify）
handbook.contract.yaml   版本化 readiness contract
tests/                   8 个维度的 unittest，共 29 个用例
evidence/                run 生成的确定性证据（已提交，CI 校验不漂移）
```

## 边界

- 这是**证据样本**，不是生产 Agent：没有模型调用，任务是固定的离线流程。
- 评估器不能证明测试「真的执行过」；E3 的含义是「留下了可检查的测试定义与结果产物」。
- 想验证持续跑，需要 E4 证据：调用 `handbook assess` 的 CI 门禁 + 监控/指标产物。
