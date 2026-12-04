# Orchpact V1 执行架构

V1 用 OrchFlow 源文件描述节点、连线、类型、提示词、资源和审核规则。编译器检查定义后产生 `orchpact.ir.v1` 指令表与 `program_sha256`。发布版本和运行实例都保留它们实际采用的程序。[OrchFlow 文件规范](https://github.com/orchpact/orchpact/blob/main/spec/orchflow-v1.md)

## 执行模型

| 边界 | V1 的行为 |
| --- | --- |
| 编译 | 检查类型、端口、分支覆盖、影响声明和审核证据。每个冻结输入分支记录可达指令及必需资源。 |
| 运行 | 执行器按 `CALL`、`MATCH`、`AWAIT`、`ACCEPT`、`RETURN` 推进。子流程使用自己的调用帧。模型通过明确声明的 `CALL` 生成节点结果。 |
| 等待与验收 | PostgreSQL 保存执行位置和候选。提交必须绑定当前等待、候选、修订与内容摘要，经显式确认后交付对应内容。 |
| 资源与计费 | 实例保留原付款来源及模型、插件版本。付费调用先持久化预留，结果未知时保留原调用并等待核对。 |

例如报告助手选择纯文本时，选中的分区只要求文本模型。选择 Word 时，同一编译器能在出稿前得知还需要 Word 插件。稿件进入审核后，后续画布变更不会改变该运行采用的程序和候选。[编译器](https://github.com/orchpact/orchpact/blob/main/src/orchpact/compiler.py) · [执行器](https://github.com/orchpact/orchpact/blob/main/src/orchpact/executor.py)

## 为什么 V1 没有继续用 CrewAI 执行

旧版由 Orchpact 控制工作项、权限、账务和交付，在团队工作项内创建 CrewAI 的 `Crew`、`Agent` 和 `Task`，再调用 `kickoff()`。V1 从独立的 Git 根开始，初始设计把报告助手、可编译工作流、候选绑定和幂等恢复列为第一阶段目标。当前依赖和执行入口采用 V1 自己的指令执行器。[旧版适配器](https://github.com/orchpact/orchpact/blob/1d41b6fb8bf98e1c724c6e7c5e5103c51fc3e981/src/orchpact/adapters/crewai.py) · [V1 初始设计](https://github.com/orchpact/orchpact/blob/46e81c7/README.md) · [V1 运行入口](https://github.com/orchpact/orchpact/blob/main/src/orchpact/machine.py#L304)

从实现可以看出，这种结构把执行顺序、等待点和验收条件交给可静态检查的指令表。模型完成各节点明确交给它的文本任务，生成内容仍可变化。画布校验、快照发布、重启续跑和付费回执复用由同一套执行规则约束。所查提交记录说明了新执行模型和目标，移除 CrewAI 的具体决策过程未见单独记载。CrewAI 本身也提供工作流状态和持久化能力。[CrewAI Flows](https://docs.crewai.com/en/concepts/flows)
