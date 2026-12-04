# 执行架构

Orchpact 用 OrchFlow 源文件描述节点、连线、类型、提示词、资源和审核规则。编译器检查定义后产生 `orchpact.ir.v1` 指令表与 `program_sha256`。发布版本和运行实例都保留它们实际采用的程序。[OrchFlow 文件规范](https://github.com/orchpact/orchpact/blob/main/spec/orchflow-v1.md)

## 执行模型

| 边界 | 行为 |
| --- | --- |
| 编译 | 检查类型、端口、分支覆盖、影响声明和审核证据。每个冻结输入分支记录可达指令及必需资源。 |
| 运行 | 执行器按 `CALL`、`MATCH`、`AWAIT`、`ACCEPT`、`RETURN` 推进。子流程使用自己的调用帧。模型通过明确声明的 `CALL` 生成节点结果。 |
| 等待与验收 | PostgreSQL 保存执行位置和候选。提交必须绑定当前等待、候选、修订与内容摘要，经显式确认后交付对应内容。 |
| 资源与计费 | 实例保留原付款来源及模型、插件版本。付费调用先持久化预留，结果未知时保留原调用并等待核对。 |

例如报告助手选择纯文本时，选中的分区只要求文本模型。选择 Word 时，同一编译器能在出稿前得知还需要 Word 插件。稿件进入审核后，后续画布变更不会改变该运行采用的程序和候选。[编译器](https://github.com/orchpact/orchpact/blob/main/src/orchpact/compiler.py) · [执行器](https://github.com/orchpact/orchpact/blob/main/src/orchpact/executor.py)

[指令解释器](https://github.com/orchpact/orchpact/blob/main/src/orchpact/machine.py) · [完整执行架构](https://github.com/orchpact/orchpact/blob/main/docs/architecture.md)
