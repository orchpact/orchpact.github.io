# 补交材料与独立审核

从一份空的 `.orchflow` 文件开始，制作「恢复演练材料审核」。发起人提交演练记录，另一位成员可以退回并说明缺项，也可以确认当前材料。批准后，应用把获准的原文交付给发起人。本练习只交付文本，一个模型节点负责生成补件说明，审核结论由人提交。

## 准备两个读者身份

按[安装与首次交付](/docs/getting-started/)启动共享宿主，运维终端使用同一个 `ORCHPACT_DATABASE_URL`。本例沿用 `report-demo` 工作空间。用管理员身份按[插件教程](/docs/tutorials/resources/)保存本机模型连接，将文本模型绑定为 `writer`、本地待办绑定为 `inbox`。也可以在本练习的文件导入后完成绑定，务必在试运行前完成。

本练习使用回环替身支持的 `topic`、`material` 和 `title`、`body` 字段。准备两个独立浏览器配置文件，分别代表发起人和审核员。两人使用各自在读者入口的会话。

## 声明输入、候选与审核动作

在源码仓库根目录运行 `mkdir -p artifacts`，用编辑器创建空文件 `artifacts/recovery-review.orchflow`。依次写入本页三个 `text` 代码块，先写应用、候选、资源和补件提示词。

```text
orchflow 1

app recovery-review {
  title = "恢复演练材料审核"
  entry = recovery@1
  input_labels = { topic = "项目名称" material = "需补交的凭证" }
}

type Brief { record = { title = NonemptyText body = NonemptyText } }
type Material { tag = material source = Ref<Brief> payload = NonemptyText }
type TaskBinding {
  record = { instance_id = NonemptyText wait_id = NonemptyText candidate_id = NonemptyText
             source_revision = NonemptyText payload_sha256 = NonemptyText }
}
type TaskActions { list = Text }
resource writer { kind = plugin interface = model.text.generate@1 effects = [plugin.model] usage = request }
resource inbox {
  kind = plugin interface = human.task.open@1
  inputs = { binding = TaskBinding label = Text recipient = Text actions = TaskActions }
  output = NonemptyText effects = [plugin.inbox] usage = request
}
prompt brief = "根据项目名称和需补交的凭证写一份简短说明。title 为标题，body 列出应提交的材料。仅复述需求，不虚构恢复结果。"
```

`Brief` 是模型生成的补件说明。`Material` 把说明的修订引用与本轮展示的文本放在同一个候选里。预览文本会随等待点变化，依次是补件说明、发起人提交的材料或审核退回理由。只有开始时调用一次模型，退回到补件表单时复用原说明引用。三个等待点都明确选用 `inbox` 任务渠道。

继续追加动作声明和验收策略。`form` 动作提交必填文本，`explicit_confirmation` 动作要求审核员点击确认，本例没有额外字段。`reviewed` 指定只有工作空间内获分配的独立审核员可以批准当前候选。

```text
review {
  actor = instance.owner
  subjects = [Material]
  bind = [instance_id, wait_id, candidate_id, source_revision, payload_sha256]
  actions = {
    submit_material = { label = "提交材料" fields = { material = NonemptyText } via = [form] }
    return_material = { label = "退回补件" fields = { reason = NonemptyText } via = [form] }
    approve = { label = "通过材料审核" fields = {} via = [explicit_confirmation] }
  }
}
policies {
  reviewed = { actor = workspace.reviewer event = review.approve
    subject = exact_event_subject require_current_candidate = true }
}
```

`bind` 在每次操作中核对实例、等待点、候选、来源修订和预览内容的摘要。两轮审核即使文字碰巧相同，也属于两个等待点。顶层表单列出可用动作，每个等待节点再选择该处理人能做的动作。

## 接上提交、退回与验收

追加下面的流程。先沿 `prepare → collect → submitted → review_material` 读一遍数据如何传递。`prepare` 使用入口的两个字段生成一份 `Brief` 修订。`collect` 把说明的正文展示给发起人。`submitted` 从提交事件中取出材料文本，连同同一事件携带的说明引用交给审核等待。

```text
flow recovery@1 {
  inputs = { topic = NonemptyText material = NonemptyText }
  output = Accepted<Material>
  effects = { allow = [read.args, read.review_subject, plugin.model, plugin.inbox, wait.owner, wait.reviewer, accept.reviewer] }
  entry = prepare

  node prepare {
    CALL writer(topic = $in.topic, material = $in.material) prompt brief
      result { type = Brief store = revision } -> collect(request = $out)
  }
  node collect(request = Ref<Brief>) {
    AWAIT review { type = Material source = $request payload = $request.body }
      channel inbox interaction { actor = owner label = "补交恢复演练材料" actions = [submit_material] }
      -> submitted(event = $event)
  }
  node submitted(event = Event<review>) {
    MATCH $event.action {
      submit_material -> review_material(request = $event.subject.source, material = $event.fields.material)
    }
  }
  node review_material(request = Ref<Brief>, material = NonemptyText) {
    AWAIT review { type = Material source = $request payload = $material }
      channel inbox interaction { actor = reviewer role = exercise_reviewer label = "审核恢复演练材料"
                    actions = [return_material, approve] }
      -> decision(event = $event)
  }
  node decision(event = Event<review>) {
    MATCH $event.action {
      return_material -> resubmit(request = $event.subject.source, reason = $event.fields.reason)
      approve -> accept(event = $event)
    }
  }
  node resubmit(request = Ref<Brief>, reason = NonemptyText) {
    AWAIT review { type = Material source = $request payload = $reason }
      channel inbox interaction { actor = owner label = "按退回意见补件" actions = [submit_material] }
      -> submitted(event = $event)
  }
  node accept(event = Event<review.approve>) {
    ACCEPT $event.subject evidence $event policy reviewed -> deliver(approved = $accepted)
  }
  node deliver(approved = Accepted<Material>) { RETURN $approved }
}
```

`decision` 必须覆盖审核等待列出的两个动作。退回分支从 `$event.fields.reason` 取理由，进入发起人的新等待，再把补交文本送回审核。批准分支把 `Event<review.approve>` 传给 `ACCEPT`，再交付类型为 `Accepted<Material>` 的结果。批准的候选来自 `$event.subject`，就是审核员实际确认的那一稿。

运行以下命令验证，再用 JSON 查看节点指令和 `program_sha256`。可临时删除 `decision` 中的 `approve` 分支，重新编译观察分支覆盖诊断，再恢复该行。

```sh
uv run --no-sync python -m orchpact compile artifacts/recovery-review.orchflow > artifacts/recovery-review.ir.json
```

## 在画布调整岗位并发布

1. 打开「工作空间应用」→「从文件导入」。在「工作流文件」选择刚写的 `artifacts/recovery-review.orchflow`，在「新应用标识」输入 `recovery-review`，点「导入为新应用」。如果已有同名草稿，可使用另一个标识，后续打开其对应的发布链接。
2. 选择 `collect` 节点，将「任务名称」改成「补交恢复演练凭证」，核对「处理人」为发起人，允许的动作只有 `submit_material`。
3. 选择 `review_material` 节点，将「任务名称」改成「核对恢复日志与校验结果」，「审核员角色」改为 `recovery_evidence_reviewer`。保留独立审核员身份，以及 `return_material` 和 `approve` 两个动作。这个角色写入发布快照，具体由谁承担在发布后通过 CLI 授权。
4. 点「保存草稿」和「编译校验」，再「试运行」。填项目名称「试运行恢复项目」，凭证填「恢复日志编号和数据校验结果」。点「开始运行」，确认任务标题已变成「补交恢复演练凭证」，表单只有「提交材料」。这次试运行已到达等待点。
5. 关闭试运行面板，点「发布试运行快照」。核对本次运行编号和编译摘要，点「确认发布此快照」并复制固定版本链接。 [比较、发布与交换工作流](/docs/tutorials/releases/)

## 登记发起人和审核员

运维用下列命令授予两位成员读者资格，只给 `staff02` 授予流程中选定的审核岗位。若画布上保留了原岗位 `exercise_reviewer`，请相应替换命令中的岗位名。

```sh
uv run --no-sync python -m orchpact host members grant --workspace report-demo --principal staff01 --role reader
uv run --no-sync python -m orchpact host members grant --workspace report-demo --principal staff02 --role reader
uv run --no-sync python -m orchpact roles grant --workspace report-demo --actor account:staff02 --role recovery_evidence_reviewer
uv run --no-sync python -m orchpact host sessions issue --workspace report-demo --principal staff01 --surface app
uv run --no-sync python -m orchpact host sessions issue --workspace report-demo --principal staff02 --surface app
```

将各自的登录码单独交给对应成员。双方在自己的浏览器打开同一固定版本链接，在读者入口登录。共享宿主从会话得到 `account:staff01` 或 `account:staff02`；工作流岗位授权与登录成员资格分别维护。 [团队部署、备份与恢复](/docs/operations/)

## 退回原稿并批准第二版

| 操作者 | 页面操作 | 应看到的结果 |
| --- | --- | --- |
| 发起人 | 填项目名称「现场恢复演练」，凭证填「恢复日志编号和数据校验结果」，点「开始运行」。在「提交材料」中输入「演练材料第一版：恢复用时 40 分钟」，提交后保留当前运行链接。 | 页面提示已进入独立审核待办，只能「刷新进度」。发起人打开自己的「审核待办」时看不到这条任务。 |
| 审核员 | 打开「审核待办」→「刷新待办」→「核对恢复日志与校验结果」。保留这条任务的地址，核对第一版文本，填写「请补充恢复日志编号和校验结果」，点「退回补件」。 | 回到待办列表，原任务已关闭。 |
| 发起人 | 返回原运行，点「刷新进度」，核对退回理由。提交「演练材料第二版：日志 R02，数据校验通过。」 | 应用进入新的审核等待。 |
| 审核员 | 先打开上一轮保存的任务链接。返回「审核待办」，刷新并打开新任务，核对第二版材料，点「通过材料审核」。 | 旧链接提示待办已更新，新任务可批准并从待办中移除。 |
| 发起人 | 返回同一次运行并刷新。 | 「运行结果」显示第二版材料原文。 |

可在第一版进入待审时，额外验证发起人兼有审核岗位的情况。在隔离演练库中临时为发起人授予 `recovery_evidence_reviewer`。

```sh
uv run --no-sync python -m orchpact roles grant --workspace report-demo --actor account:staff01 --role recovery_evidence_reviewer
```

发起人刷新自己的「审核待办」，仍然看不到自己发起的这条运行。核对后撤回临时授权，由另一位审核员继续演练。

```sh
uv run --no-sync python -m orchpact roles revoke --workspace report-demo --actor account:staff01 --role recovery_evidence_reviewer
```

## 扩展为 Word 交付

完成文本练习后，可以让同一个审核流程交付 DOC-08 Word 文件。目标是把审过的原文送入模板，审批以前仍只展示文本。这个扩展用 DOC-08 专用测试插件，接口接受「项目名和审核材料」。先从产品源码的测试夹具构建该插件，再在演练库绑定。若构建输出不同的文件名，使用终端打印的实际路径。

```sh
uv build --wheel tests/fixtures/workflows/doc08-review/word-plugin --out-dir artifacts/wheels
uv run --no-sync python -m orchpact plugins install artifacts/wheels/orchpact_doc08_word-1.0.0-py3-none-any.whl
uv run --no-sync python -m orchpact plugins bind doc08-word --workspace report-demo --as recovery_word
```

1. 在编辑器中把自己写的 `recovery-review.orchflow` 另存为 `recovery-word-review.orchflow`。把 `app` 标识改为 `recovery-word-review`，把 `review_material` 的角色改为已经授予审核员的 `recovery_evidence_reviewer`。将下面的类型和资源声明加在流程之前。它告诉宿主，插件需要项目名与审核材料，返回 DOCX。

   ```text
   type Docx { file_media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document" }
   resource recovery_word {
     kind = plugin
     interface = document.recovery.word@1
     inputs = { project = NonemptyText material = NonemptyText }
     output = Docx
     effects = [plugin.word, artifact.create]
     usage = request
   }
   ```

2. 在 `flow recovery@1` 将 `output` 改成 `Docx`，在现有 `effects.allow` 里加上 `plugin.word` 和 `artifact.create`。把原来的 `accept` 和 `deliver` 替换为下方三段。批准事件先产生 `Accepted<Material>`，模板节点再从这个值里读取获准的候选原文。

   ```text
   node accept(event = Event<review.approve>) {
     ACCEPT $event.subject evidence $event policy reviewed -> generate(approved = $accepted)
   }
   node generate(approved = Accepted<Material>) {
     CALL recovery_word(project = $in.topic, material = $approved.candidate.payload) -> deliver(file = $out)
   }
   node deliver(file = Docx) { RETURN $file }
   ```

3. 运行 `uv run --no-sync python -m orchpact compile artifacts/recovery-word-review.orchflow` 检查新文件，再按上文将它导入为新应用、编译、试运行和发布。试运行能到达补件等待时，前置资源已可用；看到缺少 `recovery_word` 时，核对插件装在宿主环境并已绑定到当前工作空间。
4. 从新发布链接重复上面的退回与补件。批准第二版后，发起人刷新原运行，点击「下载 Word」。检查文档的「恢复抽查」段是否有项目名称和第二版材料，例如日志 `R02`。只有批准路径能到达 `generate`，因此先前退回的文字不会写入文件。

业务模板和专用实现位于产品源码 `tests/fixtures/workflows/doc08-review/word-plugin/`。该应用示例用于本地验收；核心提供等待、当前候选绑定和验收指令，独立岗位与 DOC-08 文本由工作流声明。 [OrchFlow 文件规范](/docs/orchflow/)
