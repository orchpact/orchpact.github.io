# 安装与首次交付

本页用报告助手跑通一次交付。你会在本机启动作者画布，发布一个应用版本，再以读者身份修改并确认稿件。报告的文本路径使用本地示例实现，无需供应商密钥。

## 安装与编译

准备 Git、Python 3.11 或更高版本和 uv。下方命令在终端执行。

```sh
git clone --branch main https://github.com/orchpact/orchpact.git
cd orchpact
uv sync --frozen
uv run --frozen python -m orchpact compile examples/report-assistant/report-assistant.orchflow
```

终端应输出 `orchpact.ir.v1` JSON。它包含执行指令、各输入分支需要的资源和程序摘要。安装依赖后，编译可以离线进行。[OrchFlow 文件规范](https://github.com/orchpact/orchpact/blob/main/spec/orchflow-v1.md)

## 启动画布

使用 Docker 时，先准备 PostgreSQL 镜像，再启动一次性演示数据库。服务停止后，临时数据库随容器移除。

```sh
docker pull postgres:18-bookworm
uv run --frozen python examples/report-assistant/canvas.py --temporary-postgres postgres:18-bookworm
```

已有本机 PostgreSQL 时，可以准备一个专用数据库，在受控环境设置 `ORCHPACT_DEMO_DATABASE_URL`，然后从启动命令移除 `--temporary-postgres`。服务会初始化所需的表。继续审阅已有稿件时，使用原数据库、地址和浏览器。终端分别打印作者与读者的访问地址，默认端口为 8765 和 8766。[本机画布手册](https://github.com/orchpact/orchpact/blob/main/README.md#打开工作流画布)

## 发布并确认第一份报告

1. 打开终端打印的作者画布。点击「编译校验」，再打开「应用发布」并点击「发布当前版本」。新数据库的第一次发布是 `v1`。
2. 打开发布清单中的读者链接。填写报告主题「研发进展」与参考材料「已完成数据迁移，仍需回归测试」，选择纯文本并点击「生成初稿」。
3. 阅读稿件。填写「补充回归测试范围」并点击「提交修改」，等待新稿出现。
4. 核对新稿后点击「确认交付」。最终交付对应刚刚确认的候选。稿件链接含 `run` 参数，可在同一浏览器稍后打开。

需要 Word 时，在宿主安装 Word 导出 wheel，并将 `word-export` 绑定为 `word`。配置后重新打开固定版本链接，可选择 Word 并下载预览和已确认文件。[Word 插件安装与绑定](https://github.com/orchpact/orchpact/blob/main/README.md#安装插件并绑定工作空间)

## 从样例制作自己的工作流

- [会议行动项提取器](https://github.com/orchpact/orchpact/tree/main/examples/meeting-actions)演示规则复查、负责人补充及试运行导出和重新导入。配置工作空间文本模型和规则插件后，可从空白画布搭建。
- [DOC-08 补件与独立审核](https://github.com/orchpact/orchpact/tree/main/examples/doc08-review)演示两个身份分别补交、退回、批准和导出 Word。普通运行需要配置文本模型并绑定示例 Word 插件。

两个样例都提供使用隔离 PostgreSQL 和本机模型替身的离线浏览器验收。通用试运行和读者页面按声明渲染文本、枚举、记录和文件。普通工作空间应用从所选试运行快照发布。

## 团队部署与接入

- [团队部署、备份与恢复](/docs/operations/)说明共享登录、工作空间累计模型额度和恢复步骤。
- [执行架构](/docs/architecture/)说明编译、执行和人工审核边界。
- [HTTP API 与表单](/docs/api/)说明宿主路由、请求键和交互渠道。
