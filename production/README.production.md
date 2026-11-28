# 正式训练候选

每批 D/S 各 50 条，唯一键为 source + task_id。每行的 task、trajectory 和 sources.json 共同定位两条完整原始行。Python 3.11+ 安装 pyarrow==26.0.1 后执行 python restore.py batch-01.jsonl --cache downloads --export recovered。JSONL 字节区间及换行整体做 SHA-256，Parquet 按零起算行组与组内行取完整原始列，再用 UTF-8 紧凑排序键 JSON 算 SHA-256。batch-NN-summary.json 给出累计计数及批哈希。

D 的 start 是任务表 parent_commit，镜像另有自己的 HEAD，执行目录由 clean.sh 准备。作者 task 行保留 image、test_patch、passed_ptp 和二进制夹具。AweAgent 的 evaluate(instance, agent_patch, runtime) 评分；run.py --mode debug --validate-run 可校验环境。S 的 start 是 start_repo 中的具体实例分支，评测器检出该分支并用 HEAD~1 恢复测试。作者任务行保留 FAIL_TO_PASS 和 PASS_TO_PASS，预测补丁须由可核验的实际助手编辑恢复。S 原始行 patch 列存在跨仓库错配，不可直接应用；每批补丁审计列出与实际编辑/submit 预览路径的交集，路径相同也不能证明内容正确。submit 预览可能包含随后删除的测试脚本。原始完整行照存，训练目标仅用助手动作。两个固定评测器版本和入口见 sources.json。

exclusions.txt 保留仓库/家族及别名。common.py 比对大小写、标点、仓库叶名和 D 的包名候选，另对课程和常见派生库名作保守子串排除。selection-extra.txt 记录额外跳过的争议项目。先按仓库轮转，再按不同任务取样。funcy 及 funcy-pipe 均排除。

工具消息号从 1 起。手核的 pilot_review 保留试点结论。feedback.py 从工具动作和返回定位明确失败、探索报错、依赖/路径问题及仅有输出的复现。subsequent_edits 仅陈述后续编辑。same_command 表示再次执行相同命令；脚本可能被改写。shared_assertion 仅表示部分断言相同，具体失败行和因果需查原文。空复测列表表示规则未确认。规则可能漏掉改写的脚本、非 Python 命令及正常退出但语义错误的输出，不能将观察到的异常一概视为实现错误。训练时保留 user 任务、当时可见的历史动作/返回，监督下一步 assistant.tool_calls。D 按顺序关联工具返回，S 先解码 messages 再按调用 ID 配对。勿输入验收、未来反馈、中文摘要或助手内部推理。

代表样本 keis/base58 在作者镜像 sha256:a5f0b8f553a5023d75ad668cf7c8543136058c50eb8555715f703bbcea39937c，按轨迹编辑重建包、应用作者 test_patch、验证导入路径后运行 python -m pytest -q test_base58.py，28 passed in 6.02s。仅表示实际测试回放。google/textfsm 作者镜像 sha256:b065f17ac76d96fe26cc4d26341d46366cb5789aeb82d9379e84f8aa72478ed9 已下载，Docker vfs 创建容器时 ENOSPC，未执行测试。其余 not_rerun。author_acceptance 始终为上游状态。

补充执行：google/textfsm 作者实例分支 b54ec9a65f0059ad48463bb2151e7c3f8d372769 的 HEAD~1 为 08d5b1d8082b17d25c30b7ed34d63d88f94c7182。另在无网络 CPU Python 容器使用该源代码运行两项 FAIL_TO_PASS，均先失败。只应用 submit 预览中的 textfsm/texttable.py 后两项均通过（2 passed in 0.02s）。原始 patch 列指向 deepdiff/delta.py，实际无法应用。此记录补充第一批 execution 字段，非完整官方评分。
