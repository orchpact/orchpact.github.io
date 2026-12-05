# Orchpact 官方网站

本站是 Orchpact 的官网和文档仓库。 [文档总览](https://orchpact.github.io/docs/) · [安装与首次交付](https://orchpact.github.io/docs/getting-started/) · [项目规划](https://orchpact.github.io/docs/roadmap/)

当前手册依据 2026-12-05 核对的 Python 产品工作树 `0.1.0.dev1`。相应重构位于产品提交 `5a8b34c` 之后的本地修改。手册以版本、源码相对路径和可复核的测试标识这些行为；公开仓库首页用于查找项目。

首页以显式导入的四插件报告助手说明补件、修订和确认交付。首次交付教程带读者从空工作空间导入定义、绑定资源、试运行并发布。要亲手连接节点，可跟做从空白画布搭建会议行动项的练习。[安装与首次交付](content/tutorials/getting-started.md) · [从空白画布创建工作流](content/tutorials/first-workflow.md)

Python-Markdown 生成教程、参考文档与目录，正文和导航可在关闭 JavaScript 时阅读。搜索和主题控件由 React 与 shadcn/ui 构建。

官网和文档遵循[视觉规范](design/identity/README.md)。靛蓝用于品牌与主操作，荧光黄标记示例中最终验收的交付。明暗主题、字标、图标和分享图均来自本站仓库。

文档提供本地搜索、代码复制和 Mermaid 图。包含图表的页面从本站加载固定版本的渲染器，源码保留在正文中。[第三方资源](THIRD_PARTY.md)

## 本地构建

文档构建使用 Python 3.11–3.13 和 uv。编辑交互界面时使用 Node 22.13 或更高版本和 npm。

```sh
git clone git@github.com:orchpact/orchpact.github.io.git
cd orchpact.github.io
uv sync --frozen
uv run python scripts/build.py
uv run python scripts/check.py
uv run python -m unittest discover -s tests
node --check src/assets/docs.js
node --test tests/search.test.cjs
uv run python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

打开 http://127.0.0.1:8000/ ，文档在 /docs/。dist 是生成物，不提交；构建会拒绝覆盖一个没有本项目生成标识的既有 dist 目录。

### 修改界面与品牌

React 入口位于 `frontend/src/site.jsx`，shadcn/ui 组件位于 `frontend/src/components/ui/`。修改后在仓库根目录执行以下命令，再运行上面的文档构建。纯文档修改可直接使用已有浏览器资源。

```sh
npm ci --prefix frontend
npm run --prefix frontend build
npm run --prefix frontend check
python3 design/identity/validate.py
python3 scripts/sync_identity.py --check
```

修改品牌套件后，先运行 `python3 scripts/sync_identity.py` 同步资源，再运行检查。

## 内容归属

- `src/index.html` 和 `src/assets/`：官网介绍、交互与视觉。
- `content/pages/`：文档总览等站内入口。
- `content/tutorials/`：安装、流程创作、运行发布、资源绑定和审核教程。
- `content/reference/`：架构、运维、HTTP API、OrchFlow 文件规范、开发与验收。
- `content/reference/design/`：对外的项目规划与验收范围。详细的 [Orchpact 架构设计稿](design/architecture/orchpact-architecture.md) 在 `design/architecture/` 维护，公开的执行架构与 [插件开发参考](content/reference/plugins.md) 收录在技术参考。
- `content/navigation.json`：当前发布页面的分组、标题和 URL，也是搜索索引和站点地图的范围。
- `scripts/`：静态构建和站内链接检查。

## 修改文档

Orchpact 的教程和参考在本仓库维护。新增页面时在 `content/navigation.json` 加入 `file`、`slug`、`title` 和 `section`，然后运行构建及链接检查。站内链接使用明确的 `/docs/…/` 路径。涉及代码行为时，核对产品仓库的实现与测试，机器可读契约和运行示例保存在产品仓库。

构建与 CI 只读取本站仓库。 [产品仓库](https://github.com/orchpact/orchpact)保留基本启动入口、贡献与安全政策、运行样例和测试。

编写实操教程时，先说明最终要实现的行为。每个步骤写明操作入口、输入或配置、设置依据和可观察的验证结果。成品定义和自动化验收放在练习后，供读者对照。

## GitHub Pages

仓库名 orchpact.github.io 对应组织站根路径，无额外项目名前缀。GitHub 仓库 Settings → Pages → Build and deployment 中，将 Source 设为 **GitHub Actions**。

`.github/workflows/pages.yml` 对 main 的 push 和手动运行执行独立构建、测试与上传。部署使用官方 configure-pages、upload-pages-artifact 和 deploy-pages，通过 github-pages 环境完成；不需要手工创建 PAT，不连接应用服务器。发布前会读取当前 Pages 来源；若仍是分支发布，会给出显式告警，避免将重复部署误认为正常配置。并发部署串行处理，构建或检查失败不会执行部署。

PR 只运行构建和检查，不执行发布；部署权限仅在部署 job 中授予。首次启用后，在 Actions 查看实际结果并访问目标 URL。本地构建成功不能当成远端 Pages 已发布；自定义域名不在当前配置中。

参考 [GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。

## 许可证与安全

本站采用 [MIT](LICENSE)。第三方许可见 [THIRD_PARTY.md](THIRD_PARTY.md)。不要把其他站点的 .openai 托管身份、凭据、用户内容或运行目录迁入此仓库。漏洞报告见 [SECURITY.md](SECURITY.md)。
