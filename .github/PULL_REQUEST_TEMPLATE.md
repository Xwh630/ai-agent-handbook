## 变更类型

- [ ] 📖 新增/修改章节内容
- [ ] ✏️ 修正错别字、过时信息或失效链接
- [ ] 🌐 英文翻译
- [ ] 💻 示例代码
- [ ] 🛠️ 基础设施（文档站点/CI/Docker）
- [ ] 🧭 Agent ROS 契约、证据或门禁

## 变更摘要

<!-- 用一两句话说明这个 PR 做了什么，为什么 -->

## 关联 Issue

<!-- 如有，填写：Fixes #123 -->

## 检查清单

- [ ] 新结论有可运行命令、测试或一手来源，不写死无来源的 stars/价格/benchmark。
- [ ] 文档改动已通过 `python scripts/check_docs_consistency.py`。
- [ ] 文档站点已通过 `python scripts/build_docs.py && mkdocs build --strict`。
- [ ] 代码改动已通过 `python -m unittest discover -s tests -v`。
- [ ] 安全相关测试已执行；Linux 上 symlink/FIFO 测试未被跳过。
- [ ] 强证据样例通过，弱证据样例在门禁下失败。
- [ ] 示例代码可运行（如有改动）
- [ ] 内部链接使用相对路径
- [ ] 已阅读 [CONTRIBUTING.md](../CONTRIBUTING.md)

## 补充说明

<!-- 截图、验证过程或其他信息 -->
