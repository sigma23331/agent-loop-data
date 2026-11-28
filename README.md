# Coding agent 轨迹试标交付

这批材料用于审核固定预算下 agent 如何利用可见反馈。20 个任务来自 20 个仓库。中文标注由 Codex 在云端根据作者发布的轨迹制作，作者提供的是消息、动作、工具输出及最终验收字段。未运行题目、训练模型或估算训练效果。完整百题排重仍待核。

## 文件

- pilot.zh.md 是中文审核表。表中 D、S 分别表示 DeNovoSWE、SWE-smith，消息号从 1 起。
- pilot.json 保存全部试标、定位字段、列名与版本。retests 中每项为调用消息号、返回消息号、输出摘录。空数组表示未观察到对应复测。
- manifest.json 记录每条上游整行和解析后 messages 的内容哈希、工具配对数及筛选状态。Suor/funcy 仅作审核留档。其余 19 条是结构检查通过的候选，仍需审核。
- restore.py 用 Python 3.11+、PyArrow 及 CPU 读取固定版本的公开数据。SHA256SUMS 校验本次交付文件。上游内容哈希以 UTF-8 紧凑 JSON、排序键且保留非 ASCII 字符计算。

## 另一台服务器上取回

在本目录建立 Python 环境并运行以下命令。使用正常 Python 模式以启用断言。默认会下载 12 MB 的 JSONL 前缀和约 249 MB 的 Parquet 分片，需 HTTPS、临时磁盘空间及可容纳一个 Parquet 行组的内存。

```sh
sha256sum -c SHA256SUMS
python -m venv .venv
. .venv/bin/activate
python -m pip install pyarrow==26.0.1
python restore.py
python restore.py --export-raw candidates.raw.jsonl
```

最后一条是可选的原始数据导出，目标必须是新文件。每行含 source、task_id、raw，保留上游字段；此文件仅在运行脚本的服务器生成。已有缓存可加 --cache DIR，提供 d.raw 和 s.parquet。脚本先逐条验证全部 20 条再按 manifest 的审核规则导出 19 条。GitHub 轻量包不含上游轨迹全文。

## 两个数据源及实测

- DeNovoSWE 来自 AweAI-Team/DeNovoSWE-Trajectory-Filtered 固定修订 cf1442b9b22ba8a88d472aec399e60ee40a7795d 的 denovoswe_traj_filtered.jsonl，按 1 起算行号。10 条均 success=true 且 score=1。原始 system 和 tools 在顶层，messages 已是列表。10 条共有 580 个助手回合、645 个调用和 645 个返回，其中 32 个回合一次发出多个调用。调用没有 ID，按同回合的列表次序与紧随的工具消息配对。脚本验证连续性和数量，原始格式没有提供更强的 ID 校验。
- 例如 keis/base58 第 5 行的 user 消息要求从零构建 /workspace/base58。第 19 条消息中首个 execute_bash 的 command 是 cd /workspace/base58 && printf "hello world" | python -m base58。第 20 条消息报告 AttributeError: 'Namespace' object has no attribute 'file'。本回合共有四个调用，返回占第 20–23 条消息。第 26 条修改参数名，28→29 同输入输出 StV1DL6CwTryKyV。
- SWE-smith 来自 SWE-bench/SWE-smith-trajectories 固定修订 08e109b4a59eaeebf80e4675cd125d42e7ac99a4 的 data/tool-00000-of-00008.parquet，按 0 起算行号，仅用 tool 表示。10 条均 resolved=true。messages 列需要 JSON 解码，user/tool 内容是带 type=text 的块列表。10 条有 207 个助手调用，197 个返回能按 ID 精确配对。每条最后一个 submit 都无返回。
- 例如 google/textfsm 第 13 行的 user 消息给出 /testbed 和表格排序任务。第 11 条调用 bash，command 为 cd /testbed && python reproduce_error.py，id 为 toolu_01Tf7fnSEX6J4oXaGhtBDdeM。第 12 条 tool_call_ids 含同一 ID，输出 UnboundLocalError: local variable 'result' referenced before assignment。第 13 条修改初始化顺序，15→16 复测输出 Table sorted successfully!。

## SFT 适配范围

这 19 条可用于构建动作监督样本。建议以原始 user 请求、此前动作及当时已返回的工具输出为上下文，下一次 assistant 的 function.name 和解析后的 arguments 为目标。同一回合的多个调用要一起预测。SWE-smith 的最后一次 submit 可作终止动作，保留无返回状态。DeNovoSWE 有 1 个无 tool_calls 的助手回合，动作监督应跳过该目标。

按选定模型的工具模板序列化并验证 label mask。仅对当前助手动作计算损失。DeNovoSWE 的上游 loss_mask 是消息级，不能直接用于动作级监督。SWE-smith 的 thought、action 与 content 存在不同表示，结构化动作应只取 tool_calls。两种格式均可保留原始行以审计，但构造动作目标时不要直接拼入原始助手推理。将工具结果保留在其产生之后，避免把最终补丁、作者验收和中文标注泄漏给早先动作。预算 B、tokenizer、上下文截断和具体训练器尚未指定，未测试 token 长度、训练器加载或训练效果。

上游数据卡标示 DeNovoSWE 为 CC BY 4.0，SWE-smith trajectories 为 MIT。引用与许可信息见各自固定版数据卡。

- https://huggingface.co/datasets/AweAI-Team/DeNovoSWE-Trajectory-Filtered/blob/cf1442b9b22ba8a88d472aec399e60ee40a7795d/README.md
- https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/blob/08e109b4a59eaeebf80e4675cd125d42e7ac99a4/README.md

