<div align="center">

<img src="assets/banner.svg" alt="AI Agent Handbook" width="760"/>

# AI Agent 实战手册

**模型决定上限，可靠性工程决定下限。**

不是再多学一个框架，而是回答一个更难的问题：

**你的 Agent 凭什么说自己可以承接真实任务？**

[![Stars](https://img.shields.io/github/stars/Xwh630/ai-agent-handbook?style=flat-square&color=E24B4A)](https://github.com/Xwh630/ai-agent-handbook)
[![Release](https://img.shields.io/github/v/release/Xwh630/ai-agent-handbook?style=flat-square&color=1D9E75)](https://github.com/Xwh630/ai-agent-handbook/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)](LICENSE)

</div>

---

## 30 秒：把“感觉能用”变成证据

```bash
git clone https://github.com/Xwh630/ai-agent-handbook.git
cd ai-agent-handbook

PYTHONPATH=src python -m agent_handbook.cli assess examples/12-agent-ros-reference
```

Windows PowerShell：

```powershell
$env:PYTHONPATH = "src"
python -m agent_handbook.cli assess examples/12-agent-ros-reference
```

```text
总体：E3 · 85/100
结果契约      E3
上下文供给    E3
持久状态      E3
失败恢复      E3
权限与安全    E3
可观测与回放  E3
评测与对抗    E3
单位经济      E3
```

Agent ROS 不问代码里有没有 `retry`、`checkpoint`、`permission`，而问：

- 哪个结果被声明为成功？
- 哪次运行留下了 trace？
- 哪些失败与攻击被测试过？
- 哪个 CI 门禁能阻止证据退化？

完整规范：[5 分钟上手](docs/v2-quickstart.md) · [契约与 CLI](docs/agent-ros.md) · [参考项目](examples/12-agent-ros-reference/)

---

## 为什么这是 v2，而不是第 32 章

旧版已经覆盖了足够多的框架和概念。继续加章节，只会增加维护面，不会提高可信度。

v2 把仓库的顶层问题换掉：

| 旧问题 | v2 问题 |
|---|---|
| 哪个框架最火？ | 这个任务需要什么保证与边界？ |
| 怎么把 demo 跑通？ | 怎么证明失败时仍然可控？ |
| 代码里有没有重试？ | 哪类失败重试、何时升级、有无记录？ |
| 评测集有多大？ | 它是否覆盖真实事故与对抗输入？ |
| 分数多少？ | 哪个维度最弱，下一条证据是什么？ |

所以 v2 的主线只有四个动作：

```text
声明边界 → 产生证据 → 对抗验证 → 持续门禁
```

---

## 八维模型 × 五级证据

八个维度分别评估，**总体等级取最弱项**：

| 维度 | 核心问题 |
|---|---|
| 结果契约 `outcome` | 每次运行是否有机器可检查的终态？ |
| 上下文供给 `context` | 上下文是否有来源、预算与裁剪记录？ |
| 持久状态 `state` | 崩溃或重启后能否从检查点继续？ |
| 失败恢复 `recovery` | 重试、降级、升级是否有上限和记录？ |
| 权限与安全 `authority` | 高风险动作是否默认拒绝，审批是否可审计？ |
| 可观测与回放 `observability` | trace 能否还原顺序、成本与终态？ |
| 评测与对抗 `evaluation` | 是否覆盖注入、越权、预算与恢复失败？ |
| 单位经济 `economics` | 每次任务是否有预算和超限行为？ |

五级证据：

```text
E0 未声明
E1 已声明
E2 有运行产物
E3 有对抗测试与结果
E4 持续验证（CI + 监控）
```

八维全 E3 是 `85/100`，不是满分。因为“被测过”还不等于“持续验证”。

> E3/E4 是证据整理等级，不是安全认证。静态评估器不会执行仓库代码。

---

## 核心命令

安装当前源码后：

```bash
pip install "git+https://github.com/Xwh630/ai-agent-handbook.git"

handbook assess .                    # 八维证据评估
handbook assess . --json             # 确定性机器输出
handbook report . -o review.md       # 完整评审报告
handbook assess . --min-level E2     # 门禁：低于 E2 退出码 1
```

| 命令 | 回答的问题 | 边界 |
|---|---|---|
| `handbook assess` | 哪些能力有可核对证据？ | 只读、静态、不执行项目命令 |
| `handbook report` | 缺什么、为什么、下一步做什么？ | 不代替人工安全审查 |
| `handbook doctor` | 旧版五支柱关键词扫描结果如何？ | 兼容用途，仅启发式，不能换算 E0–E4 |
| `handbook search 上下文压缩` | 手册在哪里解释过？ | 本地章节检索 |
| `handbook new my-agent` | 如何生成最小骨架？ | 生成模板不等于已验证项目 |

---

## 让弱项目过不了门禁

一个门禁只有在“坏样本确实失败”时才可信：

```bash
# 参考项目：要求 E3 / 80 分
handbook assess examples/12-agent-ros-reference \
  --min-level E3 --min-score 80 --exit-code

# 故意薄弱项目：要求 E2，必须退出 1
handbook assess examples/13-weak-agent \
  --min-level E2 --exit-code
```

GitHub Action：

```yaml
- uses: Xwh630/ai-agent-handbook@main
  with:
    mode: assess
    min-level: E3
    min-score: 80
```

---

## 三条阅读路径

### 第一次做 Agent

[快速入门](chapters/00-quickstart.md) → [基础概念](chapters/01-fundamentals.md) →
[手写 ReAct](chapters/02-reaact-from-scratch.md) → [MCP](chapters/11-mcp.md)

### 要从 demo 走向生产

[可靠性契约](chapters/25-harness-engineering.md) →
[上下文工程](chapters/27-context-engineering.md) →
[评测与回归](chapters/30-agent-evals.md) →
[可观测与回放](chapters/16-observability.md)

### 要选型或实现

先读[选型决策树](chapters/18-selection-guide.md)，再进入
[实现图鉴](docs/content-architecture.md#reference-implementation-atlas)。
框架只在约束明确后出现，不再占据主 mental model。

---

## 仓库结构

| 路径 | 作用 |
|---|---|
| `docs/agent-ros.md` | 八维契约、证据判定、命令与安全边界 |
| `chapters/25`, `27`, `30` | 可靠性、上下文、评测三条 canonical 主线 |
| `examples/12-agent-ros-reference/` | 离线、确定性、可复现的 E3 参考 |
| `examples/13-weak-agent/` | 证明 E2 门禁会失败的 E1 反例 |
| `chapters/03`–`24` | 实现图鉴与领域参考，不再逐章重复基础概念 |
| `radar/` | 带日期的行业观察，不是永久推荐 |
| `skills/agent-handbook/` | 装进 Agent 使用的手册路由 Skill |
| `docs/content-architecture.md` | canonical 归属、合并与退休规则 |
| `docs/red-team-review.md` | 误判、伪造证据与路径攻击的反例 |

当前保留 31 章作为实现与领域参考资料，但首页只负责最短决策路径。
下一轮会继续合并重复框架教程，而不是追求章节数量。

---

## 证据边界

`handbook assess` 会：

- 校验契约、引用文件、声明式断言和路径边界；
- 区分静态实现、运行产物、测试定义、结果产物和持续验证；
- 对缺失、错误、超大或不支持的证据给出稳定原因；
- 输出可重复的 JSON，可作为 CI artifact。

它不会：

- 执行被评估项目提供的命令；
- 重新运行测试或访问网络；
- 证明一条 trace 没有伪造；
- 替代沙箱、权限系统、人工审批或合规审计。

这些边界不是缺陷，而是 v2.0 的产品定义。签名 attestation、revision 绑定和
证据新鲜度在 [roadmap](https://github.com/Xwh630/ai-agent-handbook/blob/main/ROADMAP.md) 中。

---

## 参与维护

- 发现事实错误：直接开 [Issue](https://github.com/Xwh630/ai-agent-handbook/issues)。
- 想改内容：先读 [内容架构](docs/content-architecture.md) 和 [贡献指南](CONTRIBUTING.md)。
- 想改 CLI：先跑 `python -m unittest discover -s tests -v`。
- 想看发布门槛：[v2 release checklist](docs/release-checklist-v2.md)。
- 维护者操作：[MAINTAINERS.md](MAINTAINERS.md)。

英文版仍在部分翻译阶段，状态见 [TRANSLATION_STATUS](en/TRANSLATION_STATUS.md)。
中文版是当前 canonical 内容。

---

## 许可与引用

MIT License，详见 [LICENSE](LICENSE)。

```bibtex
@misc{ai_agent_handbook2026,
  title  = {AI Agent Handbook: Reliability Contract and Evidence Model},
  author = {Xwh630},
  year   = {2026},
  url    = {https://github.com/Xwh630/ai-agent-handbook},
  note   = {Eight-dimensional agent reliability model, E0-E4 evidence gates, CLI and runnable examples}
}
```

<div align="center">

[在线文档](https://xwh630.github.io/ai-agent-handbook/) ·
[更新日志](CHANGELOG.md) ·
[路线图](https://github.com/Xwh630/ai-agent-handbook/blob/main/ROADMAP.md) ·
[报告问题](https://github.com/Xwh630/ai-agent-handbook/issues)

</div>
