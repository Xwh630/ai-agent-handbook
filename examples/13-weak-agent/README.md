# 13 · 故意薄弱的 Agent（反例）

这个目录**不是**教学项目，而是 Agent ROS 门禁的负样本：

- 八个维度都写了 claim，所以不是 E0；
- 只有一个静态代码文件作为证据，没有 trace、测试结果、检查点、成本记录；
- 因此最高只能到 E1（已声明），无法通过 `--min-level E2`。

```bash
# 预期：报告 E1，门禁失败，退出码 1
handbook assess examples/13-weak-agent --min-level E2 --exit-code
```

CI 用它证明评估器不会因为「写得很像」就给分。不要把这个目录修好。
