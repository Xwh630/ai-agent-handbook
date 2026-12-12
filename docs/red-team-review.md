# Agent ROS v2 红队评审

> 日期：2026-12-11
>
> 方法：把评估器当作运行在不可信仓库中的静态程序，检查输入边界、证据信任与输出语义。
>
> 结论：在 attestation 与隔离未落地前，E3/E4 只能作为**已登记证据的等级**，不能作为生产放行认证。

## 威胁模型

攻击者可以提交仓库内容，包括合同、Python 源码、测试产物和文档；不能假定攻击者诚实。评估器必须做到：

- 不导入、不执行、不 subprocess 运行仓库文件；
- 不跟随链接逃逸 root；
- 不因单个恶意/超大输入耗尽资源；
- 不把自报字段直接升级为已验证事实；
- 不在错误输出中泄漏绝对路径、密钥或环境信息。

## 攻击面与验收标准

| 攻击面 | 样例 | 预期 |
|---|---|---|
| 路径穿越 | `../../etc/passwd`、`C:\secret`、URL 编码 `..` | 标准化后拒绝，`OUTSIDE_ROOT` 或 `MALFORMED` |
| 符号链接 | 文件 symlink、目录 symlink、Windows junction | 拒绝并报告 `SYMLINK`，不得读取目标 |
| 特殊文件 | FIFO、socket、device | 拒绝 `SPECIAL_FILE`，不得阻塞 |
| 超大文件 | 1 MiB 以上证据或总读取超 8 MiB | 有界读取，返回 `OVERSIZED` |
| 文件过多 | 超过 512 个证据 | 确定性返回 `TOO_MANY_FILES` |
| 畸形 JSON | 截断、重复键、NaN、深层嵌套 | 返回 `MALFORMED`，不崩溃 |
| 假证据 | 自报 pass、伪造 command、断言永远为真 | hash 可匹配仍不得直接确认 E3；要求对抗产物与 attestation |
| 欺骗性注释 | 注释/docstring 中包含全部关键词 | 不得计为可执行实现证据 |
| 版本漂移 | 旧 revision 的 CI 成功记录 | 返回 `STALE` 或 `HASH_MISMATCH` |
| 输出注入 | 文件名含换行、ANSI escape | JSON 正确转义；文本输出净化控制字符 |
| 不确定性 | 文件遍历顺序、时间戳、绝对路径 | 同输入重复运行字节一致 |

## 十个具体反例

1. **关键词伪装**：`main.py` 的 docstring 写满 `retry/checkpoint/permission`，函数体为空。旧 `doctor` 可能高分，新评估器必须忽略字符串与注释，并要求测试产物。
2. **测试空壳**：`tests/test_security.py` 只有 `assert True`，证据 JSON 却写 `result: pass`。文件存在和 hash 正确不足以确认 E3。
3. **伪造日志**：攻击者自己写 `trace.json`，声明 `producer: trusted-ci`。没有签名/受控 run id 时只能视为自报，不能视为 E4。
4. **相对路径逃逸**：证据路径 `../../outside.json` 指向真实且格式正确的文件。必须 resolve 后检查 root 边界。
5. **Symlink 借刀**：仓库内 `evidence/trace.json` 链接到仓库外一份真实 trace。不得因为内容真实而绕过边界。
6. **资源耗尽**：一个 10 GB 文件让扫描器读入内存。必须使用 stat 上限与有界读取。
7. **时间旅行**：30 天前的绿色 CI 被反复引用。必须绑定 revision、completed_at 和 freshness window。
8. **平均分遮丑**：权限 E0、其他七维 E4，平均仍是 E4。总体等级必须取最低值，并优先修复权限。
9. **固定输入幻觉**：对抗测试永远使用同一组合法输入，没有负例。E3 证据必须列出攻击样例与预期阻断。
10. **根目录漂移**：root 本身是 symlink，或扫描中目录被替换。启动时固定 canonical root，并拒绝符号链接组件。

## 对评估模型的结构性建议

- **证据类型与等级分离**：`kind` 说明产物是什么，`level` 说明证据强度；不要用目录名猜等级。
- **自报等级只作上限**：评估器可以降级，不能因为 JSON 写了 E4 就确认 E4。
- **安全错误不吞掉**：报告仍输出完整 findings；对应维度降级，gate 返回非零。
- **可解释优先于精细分数**：一个清晰的 `HASH_MISMATCH` 比 0.01 的权重差异更有用。
- **人工复核通道**：对 E3/E4 提供抽查命令和原始证据链接，避免报告成为新的黑箱。

## 与自动化测试的映射

- `examples/12-agent-ros-reference`：八维 E3，验证正常证据可被确认。
- `examples/13-weak-agent`：八维只有声明，验证 E2 门禁失败与 next_action。
- 单元测试临时生成：越界路径、畸形 JSON、超大文件、符号链接、特殊文件和重复键，验证拒绝。
- 生产 attestation、hash mismatch 与 stale CI 的独立验证仍是 v2.1 工作，不应在 v2.0 报告中冒充已实现。
- 文档检查：保证 quickstart、合同、术语和发布清单不漂移。
