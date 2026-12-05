# 插件契约与开发

工作流按别名调用能力。以报告的 Word 分支为例，流程声明 `word` 的接口、两个文本端口、返回类型和允许的影响。运维人员安装提供该接口的 wheel，工作空间管理员将 `word` 绑定到具体入口和模板。作者在画布上只需把当前稿件的标题、正文接到这两个端口。[工作空间配置教程](/docs/tutorials/resources/)

## 选择交付形式

| 形式 | 适用场景 | 接入方式 |
| --- | --- | --- |
| 受信任的 Python wheel | 计算、文件处理、规则校验或已支持回执协议的模型调用 | 在宿主环境安装 wheel；通过 `orchpact.plugins` 入口发现插件，再为工作空间绑定别名。Python 插件在宿主进程内运行。 |
| `.orchflow` 工作流库 | 用已有能力封装一段可复用的流程、提示词与验收规则 | 声明带版本的 `plugin` 和命名 `exports`；用 `plugins install-flow` 登记到工作空间，作者在画布选择公开入口，或在另一个文件中用 `use` 声明依赖。 |

工作流库在编译前展开，它所引用的原生能力仍需由目标工作空间绑定。安装库、把库放到草稿、运行需要调用插件的节点，是三次不同的操作。[OrchFlow 文件规范](/docs/orchflow/) · [试运行与导出](/docs/tutorials/releases/)

## 首版四个能力包

| 发行包和入口 | 安装或绑定输入 | 调用与结果 |
| --- | --- | --- |
| `orchpact-text-model` · `text-model` | 先保存工作空间的服务地址、模型标识和可选密钥，再以 `connection` 引用该连接修订 | `model.text.generate@1` 使用节点选定的提示词、业务输入和结果记录类型。写作和修订可共用绑定；模型返回结构由宿主校验。 |
| `orchpact-field-rules` · `nonempty-text`、`enum-text` | 可选 `field` 设置问题字段名，默认 `value` | 前者检查 `value` 去掉首尾空白后是否有内容；后者增加 `allowed` 端口，每行一个允许值。输出 `FieldCheck`，含 `verdict`、`field`、`reason`、`issues`。流程可以按 `pass` 或 `needs_input` 分支。 |
| `orchpact-local-inbox` · `local-inbox` | 将站内渠道绑定到工作空间 | `AWAIT … channel inbox` 使用当前候选的五项绑定、标签、接收人和动作清单打开站内待办。渠道返回引用并接收表单回传；服务端核验身份、当前等待和候选后消费事件。 |
| `orchpact-word-export` · `word-template`、`word-export` | `word-template` 接收带 DOCX MIME 和 base64 数据的安装字段 `template`；通用入口 `word-export` 可零配置 | `document.word.template@1` 接收当前稿件的 `title`、`body`，填入模板正文里的 `{{title}}`、`{{body}}`；`document.word.render@1` 生成通用排版。两者输出 DOCX 文件。 |

同一 wheel 可提供多个入口。同一入口可按别名绑定不同的配置。模板槽位不合规时，绑定会指出问题；选中缺少 Word 绑定的分区时，运行会在模型出稿前指出缺项。批准已经预览的文件时，运行交付已保存的字节。

## 写一个可安装的文本处理插件

以下示例去除文本首尾的空白。它可以在事务回滚后安全重放。新建目录 `trim-text/`，把以下两段分别保存为该目录的 `pyproject.toml` 和 `src/orchpact_trim_text/__init__.py`。

```toml
[project]
name = "orchpact-trim-text"
version = "1.0.0"
requires-python = ">=3.11"
dependencies = ["orchpact>=0.1.0.dev1,<0.2"]

[project.entry-points."orchpact.plugins"]
trim-text = "orchpact_trim_text:provide"

[build-system]
requires = ["uv_build>=0.13.6,<0.14"]
build-backend = "uv_build"
```

```python
from orchpact.plugins import Plugin


def trim(*, prompt, args):
    return args["value"].strip()


def provide():
    return Plugin(
        name="去除首尾空白",
        interface="text.trim@1",
        inputs={"value": "Text"},
        output="Text",
        types={},
        effects=("plugin.trim",),
        usage="request",
        recovery="replay_safe",
        invoke=trim,
    )
```

在产品根目录执行以下命令，假设 `trim-text/` 位于当前目录下。安装前确认宿主的 Python 环境已有对应的开发版核心。最后两条命令使用 `ORCHPACT_DATABASE_URL` 指向的工作空间数据库。

```sh
uv build --wheel ./trim-text --out-dir artifacts/wheels
uv run --no-sync python -m orchpact plugins install artifacts/wheels/orchpact_trim_text-1.0.0-py3-none-any.whl
uv run --no-sync python -m orchpact plugins list
uv run --no-sync python -m orchpact plugins bind trim-text --workspace team --as clean
uv run --no-sync python -m orchpact plugins list --workspace team
```

将下面的文件保存为 `trim-demo.orchflow`。可以先执行 `uv run --no-sync python -m orchpact compile trim-demo.orchflow` 核对端口和影响，再在 `team` 工作空间导入文件试运行。输入 `"  验收通过  "`，返回值应为 `"验收通过"`。整个流程可以在没有模型连接的情况下运行。

```text
orchflow 1
app trim-demo { entry = main@1 }

resource clean {
  kind = plugin
  interface = text.trim@1
  inputs = { value = Text }
  output = Text
  effects = [plugin.trim]
  usage = request
}

flow main@1 {
  inputs = { raw = Text }
  output = Text
  effects = { allow = [read.args, plugin.trim] }
  entry = strip
  node strip { CALL clean(value=$in.raw) -> done(value=$out) }
  node done(value=Text) { RETURN $value }
}
```

## 安装配置、运行数据和恢复

- **安装字段。** 有配置的插件用 `install_inputs` 描述字段，`configure(config)` 在绑定时校验这些值并生成处理器。SDK 检查安装字段与运行端口重名。已有模型连接使用工作空间内的修订引用；把密钥作为业务端口会使它进入实际运行数据。
- **运行端口。** 普通插件用 `inputs`、`output` 和 `types` 声明数据契约。输出中包含文件时还须声明 `artifact.create`。文本模型接口允许每个调用声明不同的提示词与记录类型；`usage` 是契约里的使用单位。
- **回滚与未知结果。** `replay_safe` 要求本地处理器确定、可重放。发通知、扣款等不可重放的远程操作需要相应的恢复协议。当前支持 `provider_receipt` 的接口是 `model.text.generate@1`；已知成功读取回执，结果未知时用原调用号核实，然后按允许的路径继续。[回执与对账](/docs/operations/)
- **发布与撤权。** 运行和发布会固定所用实现的内容指纹及配置修订。相同 wheel 仍获授权时，重绑新模板后可以解析原修订。若撤权或原实现缺失，需要该能力的后续调用会被阻止。导出的 `.orchflow` 携带接口契约、业务提示词及流程内容；目标环境重新建立自己的授权。

SDK 位于产品源码 `src/orchpact/plugins.py`。四个完整实现分别在 `plugins/text-model/`、`plugins/field-rules/`、`plugins/local-inbox/` 和 `plugins/word-export/`。可用 `tests/test_plugin_configuration.py` 核对绑定修订和模板校验，用 `tests/test_text_model_plugin.py` 核对外部调用的恢复行为。
