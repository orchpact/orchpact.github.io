# 从安装到第一份交付

这篇教程适用于保留了旧版 Docker 项目源码的读者。安装当前 `main` 请使用 [V1 试用与部署指南](/docs/v1/)。

这篇教程从一台没有 Orchpact 的电脑开始。完成后，你会从后台下载一份经过校验的多仓订单履约计划。想先了解平台如何处理并行检查、返工和放行，可以打开官网的[设备交付实战示例](/docs/equipment-handover/)。本教程实际运行后台内置的多仓订单履约。

## 1. 准备工具

- macOS 或 Windows 安装并启动 [Docker Desktop](https://docs.docker.com/get-docker/)。Linux 安装 Docker Engine 和 Compose 插件。
- 安装 [Git](https://git-scm.com/install/) 和 [Python 3](https://www.python.org/downloads/)。
- 要实际运行工作流，还需要一个支持 JSON 输出和 OpenAI 兼容 Chat Completions 的文本模型。备好供应商的 HTTPS 基础地址、模型名和 API 密钥。只安装和登录可以先跳过模型。

打开终端，运行 `docker info`。如果能看到 Server 信息，就可以继续。

## 2. 在终端启动

逐行复制，按回车执行。Windows 若没有 `python3` 命令，把最后一行换成 `py -3 docker/start.py`。

```sh
cd /path/to/legacy-orchpact
python3 docker/start.py
```

第一次会拉取构建依赖、启动 PostgreSQL，并提示为 `admin` 设置密码。密码至少 12 个字符，输入时终端不显示字符。想换个账号名，可以运行 `python3 docker/start.py --admin my-admin`，账号用 3–64 个允许的英文字母、数字或标点，例如 `my-admin`。

等终端打印「启动完成」，打开它给出的地址，默认是 [http://127.0.0.1:8780/](http://127.0.0.1:8780/)。用刚才的账号和密码登录，看到工作流画布即完成安装。数据库配置自动保存在 `docker/.env`。

## 3. 连接模型并运行订单示例

1. 点「工作流库 → 内置示例」，在「多仓订单履约」卡片点「打开示例画布」。选中节点可以先看每一步要交付什么，准备好后点「运行示例」。
2. 如果出现「连接文本模型」，按供应商控制台填写三项。
    - **接口地址**：填 HTTPS 基础地址，常见形式为 `https://供应商域名/v1`。Orchpact 会追加 `/chat/completions`。
    - **模型名**：照供应商的模型 ID 填写。
    - **API 密钥**：粘贴到后台表单，点击「保存并继续」。密钥保存在该实例，之后无需重填。
3. 订单数据已预填。确认弹窗中的文本模型、付款账号和积分计价。已有多个可用模型时，选择本次使用的一项。
4. 新账号的可用积分为 0 时，表单会显示试用额度，可调整后点「补充积分并运行」。已有额度时点「确认运行」。这些积分是 Orchpact 内部用量额度，模型供应商可能另行计费。
5. 页面跳到运行详情并自动更新。规则检查通过后，在「最终交付」点「下载」，得到 `release.json`。检查 `deliveries` 是否包含 8 笔订单，`shipments` 是各批次的发货安排。具体批次数会随模型给出的可行方案而变。

如果未出现最终交付，先看运行详情里哪个工作项失败。配置错误先到「模型与工具」核对地址、模型名和密钥；余额不足可通过「成员与账号」调整。业务校验失败会保留证据，工作流会在配置的次数内返工；用尽次数后可从[执行与排错教程](/docs/tutorials/delivery/)继续检查。

## 4. 试试人工验收，或者做自己的流程

- 在「工作流库 → 内置示例」运行**闭馆后的第七声钟响**。到独立验收时，打开「待处理」，核对内容后提交验收，再下载最终 JSON。
- 要处理自己的输入，可以跟着[制作第一个工作流](/docs/tutorials/first-workflow/)在画布上创建工单摘要。

运行遇到 Docker、端口或账号初始化问题，查看[安装排错](/docs/tutorials/install/)。已有数据的实例升级前请先看[备份与恢复](/docs/tutorials/backup/)和[升级步骤](/docs/tutorials/upgrade/)。
