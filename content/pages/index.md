# Orchpact 文档

Orchpact 是可自托管的 OrchFlow 工作流运行时。作者声明输入、执行步骤和人工审核规则。编译器在运行前检查这些约定，宿主保存进度和候选，读者可以回来继续审核或领取交付。

## 第一次使用

[安装与首次交付](/docs/getting-started/)从离线编译开始，接着在本机启动画布，发布报告助手，提交一次修改并确认修订稿。需要 Git、Python、uv 和 PostgreSQL，文本示例可用本机模型替身。

## 编写与发布工作流

| 想完成的事 | 对应文档 |
| --- | --- |
| 从空白画布搭建会议行动项工作流 | [编写第一个工作流](/docs/tutorials/first-workflow/) |
| 配置共享文本模型或安装和绑定 Word 插件 | [模型与插件](/docs/tutorials/resources/) |
| 对比试运行、交换工作流文件并发布指定快照 | [试运行、对比与发布](/docs/tutorials/releases/) |
| 让提交人补件，再由另一位成员独立审核 | [补件与独立审核](/docs/tutorials/review/) |

## 部署与接入

- [团队部署、备份与恢复](/docs/operations/)覆盖双入口 HTTPS、成员与审核岗位、模型额度、对账和配对恢复。
- [HTTP API 与表单](/docs/api/)列出作者端和读者端路由，以及会话、启动、候选操作和请求重放的约定。
- [OrchFlow 文件规范](/docs/orchflow/)描述源文件的语法、类型、指令、资源与导入导出。
- [执行架构](/docs/architecture/)解释程序摘要、运行快照、候选验收和付费回执如何落库。

## 参与开发

[开发与验收](/docs/development/)列出源码入口和验证命令。[项目规划](/docs/roadmap/)列出已实现能力、拟推进事项及验收标准。
