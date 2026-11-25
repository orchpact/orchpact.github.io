# Orchpact 官方网站

项目介绍与在线文档，官网地址为 [orchpact.github.io](https://orchpact.github.io/)。服务源码在独立的 [orchpact/orchpact](https://github.com/orchpact/orchpact) 仓库。

这是原生 HTML/CSS/JavaScript 静态网站，用 Python-Markdown 在构建时渲染 Markdown。页面包括项目介绍、教程与参考文档页面、页内目录、本地全文搜索、代码复制、来源提交链接与 404 页面。关闭 JavaScript 仍可阅读和导航。

首页采用纸白、森林绿与浅草绿的架构手册设计，介绍工作流层与 CrewAI 团队执行层、发布定义/空间安装/直接执行三个步骤，以及单主进程和配套持久化模型。代码浏览器提供团队声明、安装请求、执行请求和运行记录片段。执行事件浏览器提供正常交付、审校返工和未知结果三种本地机制示意。真实可运行的示例及其前置条件见文档中的「工作流示例与交付验证」。

首页交互以原生按钮、键盘与渐进增强实现；禁用脚本仍保留架构、契约和恢复说明，手机导航使用原生 details。尊重减少动态效果设置。`tests/runtime.test.cjs` 检查演示中的验收身份、返工代次、未知结果预留与不重放语义，演示不是实际执行记录。

文档中的 Mermaid 代码块在浏览器中渲染为流程图，采用与本站配色一致的 SVG，窄屏可在图内横向滚动。原始代码保留在“查看 Mermaid 源码”中，可展开复制；关闭 JavaScript 或渲染失败时仍显示源码。只有含图表的页面加载本地固定版本的 Mermaid，无 CDN 请求。资源版本、许可与更新步骤见 [THIRD_PARTY.md](THIRD_PARTY.md)。

品牌图形使用两条相互咬合的流程轨道组成 O 形契环。`src/assets/orchpact-logo.svg` 为已转曲的横向字标，`src/assets/mark.svg` 为圆角方形 icon，`src/assets/orchpact-avatar.png` 为 1024×1024 头像；与主仓库公开品牌素材保持一致，不依赖远程字体或相邻目录。

## 本地构建

要求 Python 3.11–3.13 和 uv；JavaScript 检查使用 Node。

```sh
git clone git@github.com:orchpact/orchpact.github.io.git
cd orchpact.github.io
uv sync --frozen
uv run python scripts/build.py
uv run python scripts/check.py
uv run python -m unittest discover -s tests
node --test tests/*.test.cjs
uv run python -m http.server 8000 --bind 127.0.0.1 --directory dist
```

打开 http://127.0.0.1:8000/ ，文档在 /docs/。dist 是生成物，不提交；构建会拒绝覆盖一个没有本项目生成标识的既有 dist 目录。

## 内容归属

- `src/index.html` 和 `src/assets/`：官网介绍、交互与视觉。
- `content/pages/`：文档总览等站内入口。
- `content/tutorials/`：从安装到运维的操作教程，发布在 `/docs/tutorials/`。
- `content/reference/`：架构、工作流协议、API、部署与设计原文。导航中标明 `file` 的页面直接在本仓库编辑。
- `content/navigation.json`：分组、标题和稳定 URL。`former_source` 将历史源码链接映射到官网页面。
- `source-docs.json`：少数随代码维护的项目政策、契约索引和示例索引的源码提交与快照哈希。构建核对这些快照，并链接其原文。
- `scripts/`：静态构建、链接检查和剩余快照的显式同步。

## 修改文档

教程、架构、API、运维和设计页直接在本仓库修改。新增页面时在 `content/navigation.json` 加入 `file`、`slug`、`title` 和 `section`，然后运行构建及链接检查。文件里的站内链接使用明确的 `/docs/…/` 路径。涉及代码行为时，核对主仓库实现与测试，把机器可读契约和运行示例继续放在主仓库。

仍随代码维护的页面用导航字段 `source` 登记，当前只有贡献、安全、契约索引和示例索引。它们更新后，从干净且已提交的源码检出导入：

```sh
uv run python scripts/sync_docs.py --source /absolute/path/to/orchpact
uv run python scripts/build.py
uv run python scripts/check.py
```

同步只读取上述 `source` 带入的已提交文件。已经迁到官网的原文不再同步。构建与 CI 只读取本站仓库，源码示例链接指向可核对的提交。搜索索引不访问用户实例。

## GitHub Pages

仓库名 orchpact.github.io 对应组织站根路径，无额外项目名前缀。GitHub 仓库 Settings → Pages → Build and deployment 中，将 Source 设为 **GitHub Actions**。

`.github/workflows/pages.yml` 对 main 的 push 和手动运行执行独立构建、测试与上传。部署使用官方 configure-pages、upload-pages-artifact 和 deploy-pages，通过 github-pages 环境完成；不需要手工创建 PAT，不连接应用服务器。发布前会读取当前 Pages 来源；若仍是分支发布，会给出显式告警，避免将重复部署误认为正常配置。并发部署串行处理，构建或检查失败不会执行部署。

PR 只运行构建和检查，不执行发布；部署权限仅在部署 job 中授予。首次启用后，在 Actions 查看实际结果并访问目标 URL。本地构建成功不能当成远端 Pages 已发布；自定义域名不在当前配置中。

参考 [GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。

## 许可证与安全

本站采用 [MIT](LICENSE)。第三方许可见 [THIRD_PARTY.md](THIRD_PARTY.md)。不要把其他站点的 .openai 托管身份、凭据、用户内容或运行目录迁入此仓库。漏洞报告见 [SECURITY.md](SECURITY.md)。
