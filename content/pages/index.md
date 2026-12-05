# Orchpact 文档

Orchpact 是可信执行的 Agent 工作流运行时。作者把输入输出、能力调用、分支和验收条件写入声明式 `.orchflow`。Python 核心编译并调度流程，PostgreSQL 保存运行到了哪里、当时调用了哪个实现、用户确认了哪份候选。作者画布和用户应用页面由独立的前端包提供。

本文档对应产品源码工作树 `0.1.0.dev1`（2026-12-05 核对）。开发版从空白工作空间开始。报告助手是可显式导入的参考应用，源码在产品仓库的 `tests/fixtures/report-assistant/report-assistant.orchflow`。跟做教程前，请核对手中的源码版本。[开发与验收](/docs/development/)

## 第一次使用

**想先看编译器如何工作**，在产品源码根目录执行以下命令。输出 JSON 包含各输入分支允许的影响、所需绑定和指令。此步可以在尚未配置模型、数据库或画布时完成。

```sh
uv sync --frozen
uv run --frozen python -m orchpact compile tests/fixtures/report-assistant/report-assistant.orchflow
```

**想得到一份可确认的 Word 报告**，按教程安装浏览器组件，导入报告助手，绑定文本模型、规则、站内人工任务和 Word 模板。缺材料时使用者会先收到补件表单。修订后的稿件进入新的等待点，确认交付的是预览过的文件。要让发布链接支持 Word，选择一次实际走过 Word 分支的试运行发布。[安装与首次交付](/docs/getting-started/)

## 按角色查找

| 角色和任务 | 阅读入口 |
| --- | --- |
| 工作流作者从空白搭建节点，把上一步的输出接到下一步，再看编译诊断 | [从空白画布创建工作流](/docs/tutorials/first-workflow/) |
| 管理员安装能力包，为工作空间配置模型连接、规则或模板 | [配置模型与插件](/docs/tutorials/resources/) |
| 插件开发者声明安装字段、运行端口和恢复方式，发布一个 Python wheel | [插件契约与开发](/docs/plugins/) |
| 工作流作者对比两次实际输出、确认发布所选记录，把流程或子流程带到另一个工作空间 | [比较、发布与交换工作流](/docs/tutorials/releases/) · [OrchFlow 文件规范](/docs/orchflow/) |
| 应用使用者补交材料，独立审核员处理自己的待办 | [补交材料与独立审核](/docs/tutorials/review/) |
| 部署人员划分作者和读者入口，管理岗位、配对备份、恢复与核对调用回执 | [团队部署、备份与恢复](/docs/operations/) |
| 客户端开发者用 API 编译、试运行、发布或消费候选事件 | [HTTP API 与表单](/docs/api/) |

## 验收范围

报告助手的离线验收包含连续三批出稿、修订和确认、等待点重启、旧稿拒绝、重复提交、模板重绑以及预览文件与下载文件的字节比对。另有会议行动项、DOC-08 独立审核和绘本媒体回归。企业十二份文档的成批交付需要独立应用验收，真实供应商和客户环境也需分别联调。[执行架构](/docs/architecture/) · [开发与验收](/docs/development/) · [项目规划](/docs/roadmap/)
