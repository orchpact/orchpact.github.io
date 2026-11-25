# 04 · 多角色与多步骤协作

本页从仓库自带的部门协作示例开始，让分析员和撰稿员交接，再由另一个团队审校。先准备管理员会话和支持 JSON 的文本模型。实际运行会调用模型。

## 第一步：明确岗位和工作项

例子把两条原始记录的金额汇总为 8。它包含两个工作项，实际流程如下：

| 工作项 | 谁来做 | 交付 |
| --- | --- | --- |
| `writer` | 分析组的 `analyst` 先核对数据，`writer` 根据上下文写结果 | `result.json` |
| `review` | 独立审校组的 `checker` 重新核算并检查引用 | `audit.json` |

同一工作项中的岗位顺序写在 `participants`。不同工作项之间用 `depends_on` 表示先后，审校项依赖 `writer`。岗位先后和业务步骤先后由不同字段控制。

## 第二步：登记已有的完整定义

1. 在下载的主仓库打开 `examples/workflows/department-review.json`，复制整个文件。也可从 [GitHub 示例文件](https://github.com/orchpact/orchpact/blob/85f1ca19969b57eaf5a391db14bc4b2c3103b59d/examples/workflows/department-review.json) 复制。
2. 想先验证 JSON 时，在主仓库目录运行 `uv sync --frozen`，再执行：

```sh
uv run orchpact workflow-check examples/workflows/department-review.json
```

3. 在管理台「工作流目录」点「登记工作流」，用刚复制的整份 JSON 替换弹窗内容，点「保存」。应看到 **Department collaboration**，标识是 `department-review`。
4. 点「预览与安装资源」，保持目标 Workspace，给 `reasoning` 选择已启用的文本模型配置 ID，保存预览并确认安装。若之前已安装相同修订及绑定，沿用原安装。

## 第三步：运行并查看交接

在这张卡点击「直接运行」，替换 JSON 后保存一次：

```json
{
  "operation": "calculate",
  "input": {
    "records": [
      {"id": "source-a", "amount": 3},
      {"id": "source-b", "amount": 5}
    ]
  },
  "context": {}
}
```

进入执行详情后点击刷新，查看「实际工作与交付」。确认生产项的 `result.json` 中 `total` 为 8，来源集合含两个 ID。独立审校的 `audit.json` 应指向本次实际结果的产物 ID。项目「已完成」表示满足这份定义配置的验收条件。

若审校发现问题，可能按定义定向返工。核对最终接受的是哪一次生成的文件。重新出稿有新产物 ID，需要从新代次重新验证。

## 第四步：改成自己的两步流程

1. 在新文件里复制整个示例，先换顶层 `id` 与名称，或在原目录卡片上发布新修订。
2. 查找 `units`。每组的稳定 `key` 和 `crew.members` 描述角色分工。保留角色 `key`，先修改角色名称、职责和指令。
3. 查找 `operations.calculate`。按业务输入修改 `input_schema`，明确最终文件名和 `output_schema`。同时对齐节点 `outputs` 中对应文件的契约。
4. 查找 `execution_plan.nodes`。改业务描述时保留依赖，确保 `participants` 引用同一团队的角色。新节点要有唯一 key，并明确下游是否等待它。
5. 如有独立验收，保留审校对生产节点的依赖。改文件名或节点 key 时一起核对 `depends_on`、`repair_from`、`rules` 和 `result_node` 中的引用。
6. 在本机用 `orchpact workflow-check` 校验。登记、安装到试用空间，然后跑一条正常和一条边界输入。原有空间需要显式升级才会采用新的定义。

管理台「高级管理」→「组织与角色」能编辑实例中的组织和角色。维护可迁移的工作流时，将角色和步骤改动写进工作流定义并发布修订，再安装到目标空间。

## 常见问题

- **找不到岗位**：检查 `participants` 是否引用本节点所属团队的岗位 key。
- **结果文件生成了但项目未完成**：打开审校工作项，核对产物 ID、依赖和审校理由。
- **修改定义后仍按旧规则运行**：看当前空间安装的修订，按[版本教程](/docs/tutorials/revisions/)显式升级。

进一步阅读[团队声明与执行](/docs/teams/)和[交付验证实操](/docs/tutorials/verification/)。
