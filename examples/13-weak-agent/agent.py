"""Deliberately weak fixture：只有声明，没有可验证的运行证据。

不要修好这个文件。CI 用它证明 `handbook assess --min-level E2` 会让
「只写了 claim、没跑过、没测过」的仓库失败。
"""


def run(task):
    # 没有预算、没有检查点、没有权限策略、没有 trace、没有评测。
    print("pretend to run:", task)
    return "ok"
