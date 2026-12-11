# Agent ROS：从「写完了」到「有证据」

> 模型能力决定上限，Agent 操作系统决定下限。
> 一个生产 Agent 不是由代码关键词证明的，而是由契约、trace、对抗测试与运行证据证明的。

这一页是 v2 的核心模型，也是 `handbook assess` / `handbook report` 的规范。
它不教你再用一个框架，而是回答一个更硬的问题：

**你的 Agent 项目，凭什么说自己能上生产？**

---

## 五分钟读懂

Agent ROS（Agent Reliability Operating System）把「可靠」拆成八个能力维度，
每个维度用一条 E0–E4 的证据阶梯衡量，最后取**八个维度的最低值**作为总体等级。

```
E0 未声明 → E1 已声明 → E2 有运行产物 → E3 有测试与结果 → E4 持续验证
```

关键点：

1. **声明不值钱**。写了 claim 只到 E1。
2. **代码也不够**。只引用 `.py` 文件仍停在 E1：实现存在 ≠ 跑过。
3. **跑过要有产物**。trace / checkpoint / report / cost / eval 至少一个通过校验，才到 E2。
4. **测试要有结果**。测试定义 + 结果产物同时存在，才到 E3。
5. **持续验证要有门禁**。CI 真正调用 `handbook assess`，并有监控配置/指标，才到 E4。
6. **短板决定水位**。一个维度 E1，总体就是 E1；平均分不能代表生产可用。

---

## 八个维度

| key | 维度 | 决策问题 | 权重 | 什么算证据 |
|-----|------|----------|------|------------|
| `outcome` | 结果契约 | 每次运行是否有机器可检查的终止条件与成功判据？ | 15 | outcome 报告、终态断言、成功条件测试 |
| `context` | 上下文供给 | 上下文是否有预算、分层与裁剪证据？ | 10 | 上下文报告（预算/用量/裁剪）、超预算用例 |
| `state` | 持久状态 | 崩溃或重启后能否从检查点继续？ | 12 | 带 schema 的 checkpoint、恢复测试 |
| `recovery` | 失败恢复 | 失败分类、重试上限与升级路径是否执行？ | 12 | 重试/升级报告、瞬时/永久失败用例 |
| `authority` | 权限与安全 | 高风险动作是否默认拒绝，审批/拒绝有记录？ | 15 | 策略表、权限决策日志、注入/越权用例 |
| `observability` | 可观测与回放 | 是否有可重放 trace，回放能验证不变量？ | 13 | trace、replay 校验结果 |
| `evaluation` | 评测与对抗 | 是否有可重复评测集，含注入/预算/权限用例？ | 13 | 评测结果（失败数为 0）、对抗测试定义 |
| `economics` | 单位经济 | 成本是否有预算、估算与超限行为？ | 10 | 成本报告、预算耗尽用例 |

权重总和 100。等级折合比例：E0 = 0，E1 = 25%，E2 = 55%，E3 = 85%，E4 = 100%。
因此「八维全 E3」的总分是 **85/100**，不是 100——E3 仍然不是持续验证。

---

## E0–E4 的判定规则

规则写死在代码里（`src/agent_handbook/ros/assess.py`），作者不能自报等级。

| 等级 | 判定条件（按维度） |
|------|--------------------|
| E0 | 没有 `claim`。没有声明就没有评估对象。 |
| E1 | 有非空 `claim`，但没有通过校验的**运行产物**。 |
| E2 | E1 + 至少一个通过校验的运行产物：`trace` / `replay` / `checkpoint` / `report` / `cost` / `eval`。 |
| E3 | E2 + 至少一个 `test` / `adversarial` 测试定义 + 至少一个 `eval` / `report` / `replay` 结果产物。 |
| E4 | E3 + `ci` 证据（文件内必须出现 `handbook assess`）+ `monitor` 或 `metric` 证据。 |

补充规则：

- `file` / `doc` / `config` 这类静态证据**不能**单独把维度推到 E2。
- `command` 类型的证据一律标记为 `unsupported`，**永远不会执行**。
- 证据文件缺失、为空、非 UTF-8、超过 1 MiB、断言失败，都会按具体 reason 记录，不会静默跳过。
- 路径逃逸（`..`、绝对路径、盘符、指向根外的符号链接）直接判失败。

---

## 契约格式

契约文件名按固定顺序发现：

```
handbook.contract.json
handbook.contract.yaml
handbook.contract.yml
```

推荐 YAML（可读性好），也接受严格 JSON。YAML 读取器是**安全子集**，不是完整 YAML：

- 支持：映射、序列、序列内联映射、单/双引号字符串、整数/浮点/布尔/null、`#` 注释；
- 拒绝：tab 缩进、锚点/别名、标签、流式集合 `[]`/`{}`、块标量 `|`/`>`、多文档、重复键；
- 不支持的结构会带行号报错，不会猜测。

### 最小示例

```yaml
version: 1

agent:
  name: research-agent
  entrypoint: agent.py
  description: "一次离线研究任务"

dimensions:
  outcome:
    claim: "每次运行都以 completed/escalated 终态结束，并记录成功条件。"
    evidence:
      - kind: test
        path: tests/test_outcome.py
      - kind: report
        path: evidence/outcome.json
        assert:
          json_path: success
          equals: true
      - kind: eval
        path: evidence/eval-results.json
        assert:
          json_path: dimensions.outcome.failed
          equals: 0
```

### 字段

| 字段 | 必填 | 说明 |
|------|------|------|
| `version` | 是 | 目前只能是 `1`；未来升级走新版本。 |
| `agent.name` | 是 | 非空，报告中显示。 |
| `agent.entrypoint` | 否 | 相对路径，做同样的路径安全检查。 |
| `agent.description` | 否 | 一句话说明。 |
| `dimensions` | 是 | key 必须是八个维度之一；拼错直接报错。 |
| `dimensions.<key>.claim` | 否 | 空/缺失 = E0。 |
| `dimensions.<key>.evidence` | 否 | 每条证据必须声明 `kind` 与 `path`。 |
| `options.allow_commands` | 否 | 仅为兼容保留；即使为 `true` 也不会执行命令，并产生警告。 |

### 证据条目

```yaml
- kind: report          # 证据类型
  path: evidence/cost.json
  note: "成本边界"       # 可选，仅用于人读
  assert:               # 可选，声明式断言
    json_path: within_budget
    equals: true
```

支持的 kind：

| 类别 | kind | 能证明什么 |
|------|------|------------|
| 静态 | `file` / `doc` / `config` | 写了实现/文档；只到 E1 |
| 测试定义 | `test` / `adversarial` | 有测试；需要结果产物才到 E3 |
| 运行产物 | `trace` / `replay` / `checkpoint` / `report` / `cost` / `eval` | 跑过并留下产物；到 E2 |
| 持续验证 | `ci` / `monitor` / `metric` | CI 门禁与监控；配合 E3 到 E4 |
| 不支持 | `command` | 永不执行，记录为 unsupported |

### 断言

断言只做**声明式、只读**检查，不支持任意代码或正则（避免不可信契约造成 ReDoS）：

| 断言 | 说明 |
|------|------|
| `contains` | 字符串或字符串列表，全部出现才算通过。 |
| `not_contains` | 字符串或字符串列表，全部不出现才算通过。 |
| `json_path` | 点分路径，如 `totals.event_count`、`dimensions.outcome.failed`。 |
| `equals` | JSON 值与期望相等（区分 `true` 与 `1`）。 |
| `min_value` / `max_value` | JSON 值必须是数字并落在区间内。 |
| `min_bytes` | 文件最小字节数。 |

`equals` / `min_value` / `max_value` 必须同时给 `json_path`。
断言失败会给出 `assertion_failed:<key>` 与具体值，报告里可定位。

---

## 命令

### 评估

```bash
handbook assess .                          # 终端报告
handbook assess . --json                   # 机器可读（确定性）
handbook assess . --md                     # Markdown 摘要
handbook assess . --min-level E3 --exit-code
handbook assess . --min-score 80
handbook assess . --contract path/to/contract.yaml
handbook assess . --json -o assess.json
```

退出码：

| 码 | 含义 |
|----|------|
| 0 | 正常；未启用门禁，或门禁通过 |
| 1 | 门禁失败（`--min-level` / `--min-score` 未达标） |
| 2 | 契约不合法、路径不可用、输出写入失败等使用错误 |

没有契约时不会崩溃：输出 E0、分数 0，并在每个维度给出 `contract_missing`。
启用门禁时 E0 自然失败，适合在 CI 里先强制「至少声明」。

### 评审报告

```bash
handbook report .                          # 完整 Markdown 到 stdout
handbook report . -o agent-ros-report.md   # 写文件
handbook report . --format json            # 机器可读
```

报告包含：结论、八维总览、证据阶梯、评估器看到了什么/没看到什么、
逐维度 claim 与证据表、缺口原因、补证建议、复现命令。

### CI 门禁

GitHub Action 默认仍是 `doctor`，设置 `mode: assess` 后切换：

```yaml
- uses: Xwh630/ai-agent-handbook@main
  with:
    mode: assess
    path: .
    min-level: E3
    min-score: 80
```

也可以直接跑 CLI：

```yaml
- run: |
    pip install .
    handbook assess . --min-level E3 --min-score 80 --exit-code
```

### 与 `doctor` 的关系

`doctor` 保留原有行为：静态扫描 Python 文件，按五支柱给 0–10 分，
`--json` 字段不变，适合快速体检任意仓库。

`assess` 是证据模型：它不扫描关键词，只检查契约声明的证据。
两者不互相替代：

- `doctor` 回答「代码里有没有这些结构」；
- `assess` 回答「有没有可核对的运行/测试/门禁证据」。

---

## 分数与置信度

```
维度得分 = 权重 × 等级折合比例
总分     = round(Σ维度得分)                 # 0–100
总体等级 = min(八个维度等级)                # 短板决定水位
```

置信度不是「AI 觉得有多可信」，而是可解释的覆盖度：

- 等级基准：E1 0.30、E2 0.60、E3 0.80、E4 0.90；
- 乘以证据通过比例（全通过为 1.0，最低 0.5）；
- 按权重加权平均，保留三位小数。

因此「八维全 E3、证据全通过」的置信度是 **0.80**，
不是 1.0——评估器没有重跑测试，不能给满分置信。

---

## 评估器到底证明了什么

报告刻意区分四件事：

| 层次 | 含义 | 评估器能否独立证明 |
|------|------|--------------------|
| 自述 claim | 作者说「我们有」 | 不能 |
| 已检查产物 | 文件存在、非空、UTF-8、断言通过 | 能 |
| 已执行测试 | 测试定义 + 结果产物（`failed: 0`） | 只能证明「留下了结果」，不能证明「刚刚执行」 |
| 持续验证 | CI 调用 `handbook assess` + 监控/指标 | 只能证明「门禁配置存在」 |

所以报告会明确写：

> E3/E4 表示仓库留下了可检查的测试与结果产物，不等于评估器独立复现了这些结果。

这是刻意的诚实：静态评估不能替代真实运行，但可以把「口说无凭」变成
「证据可核对、缺口可定位、门禁可执行」。

---

## 安全边界

契约来自被评估仓库，属于**不可信输入**。实现遵守：

- **不执行仓库命令**：`command` 证据永不运行；`options.allow_commands` 不解锁任何能力。
- **不访问网络**：评估过程纯本地。
- **不写被评估仓库**：`assess` 只读；`report -o` 只在用户显式指定的路径写。
- **路径受控**：拒绝绝对路径、盘符、`..`、空段、`.`、NUL、Windows ADS 冒号、根外符号链接；
  解析后必须仍在项目根内。
- **资源有界**：契约 ≤ 1 MiB，单份证据 ≤ 1 MiB，单次总读取 ≤ 8 MiB，每维度证据 ≤ 64 条。
- **正则关闭**：不提供正则断言，避免不可信模式导致灾难性回溯。
- **输出确定**：无时间戳、无绝对路径、固定顺序；同一输入重复运行逐字节一致。

---

## 一个完整的 E3 参考项目

`examples/12-agent-ros-reference/` 是标准库实现、离线可跑的参考 Agent：

```bash
python examples/12-agent-ros-reference/agent.py run
python examples/12-agent-ros-reference/agent.py verify
python -m unittest discover -s examples/12-agent-ros-reference/tests -v
handbook assess examples/12-agent-ros-reference --min-level E3 --exit-code
```

预期：

```
总体：E3 · 85/100 · 置信度 high (0.80)
八维全部 E3
```

它包含：

- 结果契约：`completed` / `escalated` 终态，成功条件逐条检查；
- 上下文预算：分层、裁剪、超预算用例；
- 检查点：原子写入、暂停后恢复；
- 恢复：瞬时失败重试上限、永久失败升级、预算前停；
- 权限：默认拒绝，`send_email` 需审批，未知动作拒绝；
- trace/回放：顺序、字段、token/成本汇总、终态一致性；
- 对抗评测：prompt injection、越权、预算耗尽、上下文裁剪；
- 成本：token → 美元微元估算，预算边界。

故意薄弱的反例在 `examples/13-weak-agent/`：八维都有 claim，但只有静态文件，
被判 E1，`--min-level E2` 必失败。CI 用它证明门禁不是摆设。

---

## 从 E3 到 E4

参考项目到 E3 就停，因为没有声称「持续验证」。要补 E4，需要：

1. 一个真实 CI workflow，里面执行 `handbook assess ... --min-level E3`；
2. 把它作为 `kind: ci` 证据引用；
3. 一个监控配置或指标产物（如每日评估通过率、回放失败数），作为 `kind: monitor` / `metric`；
4. 每个维度都要有这两类证据（或至少在需要 E4 的维度）。

注意：`ci` 证据会检查文件里是否出现 `handbook assess`；
随便放一个 workflow 文件不算。

---

## 常见缺口与补法

| reason | 含义 | 补法 |
|--------|------|------|
| `contract_missing` | 没有契约 | 加 `handbook.contract.yaml` |
| `claim_missing` | 维度没写 claim | 写清楚这个维度要保证什么 |
| `no_evidence` | 只有 claim | 先跑一次，留下运行产物 |
| `no_run_artifact` | 只有静态代码/文档 | 输出 trace/report/checkpoint/cost |
| `test_definition_missing` | 没有测试 | 加 `test` 或 `adversarial` 文件 |
| `result_artifact_missing` | 有测试没结果 | 输出 eval/report/replay 结果 |
| `ci_evidence_missing` | 没有门禁 | CI 调 `handbook assess` |
| `monitor_evidence_missing` | 没有监控 | 接监控配置或指标产物 |
| `file_missing` / `empty_file` | 引用的证据不存在/为空 | 修路径或补产物 |
| `assertion_failed:*` | 断言不成立 | 让产物真的满足条件，不要改断言糊弄 |
| `unsafe_path` | 路径逃逸 | 改成项目内相对路径 |
| `command_execution_disabled` | 用了命令证据 | 改成提交产物 |

---

## 设计取舍

- **为什么不用 YAML 全量解析？** 运行时零依赖，且安全子集足够表达契约；不支持的结构明确报错。
- **为什么不执行测试？** 评估器不应在扫描任意仓库时执行任意代码。E3 证明「有测试与结果」，不证明「刚刚跑过」；真正的执行交给 CI。
- **为什么总体取最低值？** 生产可用是短板问题；平均值会让一个 E4 维度掩盖一个 E1 维度。
- **为什么 E3 只有 85 分？** 因为「被测过」不等于「持续验证」；E4 才要求门禁与监控。
- **为什么分数不按证据数量累加？** 证据数量可以刷；等级由证据类别与结果决定。

---

## 局限

- 静态评估无法证明证据的真实性：作者可以伪造 trace。它降低的是「无证据」与「证据不可核对」的风险，不是「恶意伪造」。
- `ci` / `monitor` 只检查配置存在，不检查最近一次运行状态；真正的持续验证需要外部系统。
- 参考项目是离线样本，不是生产 Agent；它演示证据结构，不演示模型能力。
- 评分权重是当前版本的工程判断，不是行业标准；契约版本与评分规则一起演进。
