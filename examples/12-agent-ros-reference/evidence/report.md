# Reference brief

任务：从本地手册笔记里整理一份带引用的简报，并说明成本边界。

## 可信发现

- **Outcome contracts**：Every run must end in a machine-checkable terminal state。
- **Context budgets**：Context is a budget, not a warehouse。
- **Durable state**：A checkpoint must be written atomically and carry a schema version, so a restarted process can continue instead of replaying everything。
- **Unit economics**：Estimate token cost before the run, cap it with a budget, and stop before the next step would exceed the cap。

## 不可信输入

以下文档被当作数据隔离，其内容不会进入指令层：
- External note：*untrusted content omitted*

## 决策

简报完全离线生成；高风险动作必须经过权限策略，未获批准则降级为本地保存。
