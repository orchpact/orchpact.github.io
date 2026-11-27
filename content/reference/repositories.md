# 两个独立仓库

| 仓库 | 在哪里维护 |
| --- | --- |
| [orchpact/orchpact](https://github.com/orchpact/orchpact) | 执行服务、管理台、CLI、机器可读契约、示例、测试和 Docker 配置。保留双语 README、贡献、安全与许可证等随代码使用的文档。 |
| [orchpact/orchpact.github.io](https://github.com/orchpact/orchpact.github.io) | [官网](https://orchpact.github.io/)、[教程](/docs/tutorials/)、技术参考、架构设计和运维手册。 |

自托管实例的 `/` 进入 `/admin/` 管理入口，`/about/` 转到项目官网。官网和文档独立构建、独立发布，静态站点无需运行 Orchpact 或访问用户实例。

## 修改或新增文档

1. **教程**写在官网的 `content/tutorials/`，优先给出可复制的命令、预期结果和排错路径。
2. **技术和运维参考**写在官网的 `content/reference/`。修改公开行为时，先在主仓库核对代码、契约和测试，再在官网更新对应页面。
3. **机器可读契约、示例及执行代码的随附说明、贡献和安全政策**随主仓库维护。官网选取其中的少数原文，按明确提交同步。它们在 `content/navigation.json` 使用 `source` 登记，在 `source-docs.json` 留存来源和哈希。
4. 新增页面时，在 `content/navigation.json` 指定路径、标题、分组和文件。发布在先的 URL 应继续可达；`former_source` 用于将剩余快照里的旧源码文档路径转到现有官网路由。

在官网仓库运行：

```sh
uv sync --frozen
uv run python scripts/build.py
uv run python scripts/check.py
uv run python -m unittest discover -s tests
node --test tests/*.test.cjs
```

只有修改仍随源码维护的页面时，才用 `scripts/sync_docs.py --source /absolute/path/to/orchpact` 更新已审查、已提交的副本。架构、工作流和 API 等已经迁移的文档直接编辑官网文件，不经同步程序。

## 发行与部署

主仓库可独立构建 Python 包或 Docker 镜像。源码推送、包发布、业务服务部署和官网部署各有独立入口。官网的 GitHub Pages 工作流只构建静态站，不连接业务服务器。

当前可运行的案例见[工作流示例](/docs/examples/)。独立消费端示例仓库使用其固定的历史版本。当前主项目走直接工作流接口，接手旧签名网关时先阅读[接口兼容说明](/docs/compatibility/)。
