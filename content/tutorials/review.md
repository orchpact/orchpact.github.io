# 补交材料与独立审核

DOC-08 示例将恢复演练的文字材料写入一份《备份恢复与升级回退》Word。发起人填写项目名称并补交材料，另一位有审核岗位的成员可查看该稿、退回或批准。最终文件包含获得批准的材料原文。

## 准备独立的演练库

按[安装与首次交付](/docs/getting-started/)准备 Orchpact 源码、依赖和专用 PostgreSQL。登记身份和岗位的命令需要访问同一个持久数据库，将连接串在运维环境设置为 `ORCHPACT_DEMO_DATABASE_URL`。启动演练时使用持久数据库路径，另备两个不同的浏览器或浏览器配置文件，分别代表发起人和审核员。

在仓库根目录构建、安装 DOC-08 专用 Word 插件。它包含示例模板，可查看 `examples/doc08-review/word-plugin/`。

```sh
uv build --wheel examples/doc08-review/word-plugin --out-dir artifacts/wheels
uv run --frozen python -m orchpact plugins install artifacts/wheels/orchpact_doc08_word-1.0.0-py3-none-any.whl
uv run --frozen python -m orchpact plugins bind doc08-word --workspace report-demo --as recovery_word
uv run --frozen python examples/report-assistant/canvas.py
```

在作者画布[配置工作空间文本模型](/docs/tutorials/resources/#配置工作空间文本模型)。这个工作流使用模型生成补件说明，审核结论由独立审核员提交。

## 导入、检查角色并发布

1. 打开「工作空间应用」→「从文件导入」，选择 `examples/doc08-review/doc08-review.orchflow`，填写新应用标识 `doc08-review`。
2. 在「补交恢复演练材料」和「按退回意见补件」节点核对「处理人」为发起人，动作是 `submit_material`。在「审核恢复演练材料」节点核对「处理人」为独立审核员，「审核员角色」是 `recovery_reviewer`。审核动作 `return_material` 从表单收集理由，`approve` 经显式确认。
3. 检查退回和批准的连线分别通往补件和导出路径。编译后试运行，项目名称可填「现场恢复演练」。出现首次补件表单后即可关闭试运行面板，选中这次运行并点「发布试运行快照」和「确认发布此快照」。

## 登记发起人和审核员

两位使用者分别在自己的浏览器中打开固定版本链接，从「登记使用身份」复制各自的公开浏览器标识。管理员分别核实身份，将每个浏览器登记到组织内稳定、唯一的账号，只为审核员授予 `recovery_reviewer` 岗位。同一人员换用浏览器时登记到原账号。

在受信运维终端设置 `owner_reader` 和 `reviewer_reader`，取值为各自完整的 `reader:…` 标识。CLI 通过当前环境连接演练数据库，检查 `ORCHPACT_DATABASE_URL` 和 `ORCHPACT_DEMO_DATABASE_URL` 指向的数据库。

```sh
uv run --frozen python -m orchpact identities link --workspace report-demo --reader "$owner_reader" --principal staff01
uv run --frozen python -m orchpact identities link --workspace report-demo --reader "$reviewer_reader" --principal staff02
uv run --frozen python -m orchpact roles grant --workspace report-demo --actor account:staff02 --role recovery_reviewer
```

双方点「刷新身份」后就能进入应用。此发布流程要求登记身份才可发起运行或审核。团队部署可使用共享宿主的成员账号登录，由管理员单独授予审核岗位。 [团队部署、备份与恢复](/docs/operations/)

## 退回、补件、批准并下载

| 谁来操作 | 页面步骤 | 核对结果 |
| --- | --- | --- |
| 发起人 | 填写项目名「现场恢复演练」并开始运行。填写「演练材料第一版：恢复用时 40 分钟」，点「提交材料」。 | 页面进入待审核，可保留当前运行链接。 |
| 审核员 | 在自己的浏览器打开「审核待办」并刷新，进入该任务。填写「请补充恢复日志编号和校验结果」，点「退回补件」。 | 页面展示材料原文，退回后关闭当前待办。 |
| 发起人 | 在运行页点击「刷新进度」，查看退回理由。提交「演练材料第二版：日志 R02，数据校验通过。」 | 新候选进入新一轮审核。 |
| 审核员 | 刷新待办并打开新任务。核对第二版材料，点「通过材料审核」。 | 审核动作绑定当前等待和候选。旧的待办链接会提示待办已更新。 |
| 发起人 | 返回同一次运行并刷新，点「下载 Word」。 | Word 模板第 3 节「恢复抽查」含项目名称和第二版材料。 |

审核岗位允许在当前工作空间处理分配给该岗位的任务。发起人的稳定账号始终不能批准自己的候选，换到另一个登记到相同账号的浏览器也适用。需要撤回审核岗位时，管理员可以执行 `roles revoke --workspace report-demo --actor account:staff02 --role recovery_reviewer`。

Word 节点读取 `$approved.candidate.payload`，即批准事件绑定的材料。这个示例演示文字补件和独立审核，模板中未核实的客户恢复目标保留为待核实。 [执行架构](/docs/architecture/) · [DOC-08 示例源码](https://github.com/orchpact/orchpact/tree/main/examples/doc08-review)

## 在隔离环境重复验收

产品仓库包含专用的模型替身。Python 用例会创建隔离数据库、构建并安装示例 wheel，再验证独立审核和 Word 文件内容。浏览器用例另外需要前端锁定依赖和 Playwright Chromium。

```sh
ORCHPACT_REQUIRE_POSTGRES=1 uv run --frozen python -m unittest discover -s tests -p 'test_doc08_intervention.py'
npm ci --prefix frontend
npm exec --prefix frontend -- playwright install chromium
ORCHPACT_REQUIRE_POSTGRES=1 uv run --frozen python tests/intervention_browser.py
```

测试环境需提供本机 PostgreSQL 二进制目录 `ORCHPACT_PG_BIN`，或通过 `ORCHPACT_TEST_PG_IMAGE` 指定已缓存的 PostgreSQL 测试镜像。
