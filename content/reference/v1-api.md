# V1 HTTP API 与表单

V1 的读者接口跟随已发布的应用版本。浏览器先在读者入口建立会话。共享宿主使用一次性登录码，本机演示使用其浏览器身份。作者工作台使用另一个入口，读者权限按当前发布版本和审核角色校验。[共享部署与身份](/docs/v1/operations/)

| 用途 | 路径 |
| --- | --- |
| 打开应用页面 | `GET /apps/{app}/v/{version}` |
| 读取表单和版本信息 | `GET /api/apps/{app}/v/{version}` |
| 发起运行 | `POST /api/apps/{app}/v/{version}/runs` |
| 查询运行 | `GET /api/apps/{app}/v/{version}/runs/{run}` |
| 表单提交或显式确认 | `POST /api/apps/{app}/v/{version}/runs/{run}/actions` 或 `/confirm` |
| 查看身份和审核待办 | `GET /api/apps/{app}/v/{version}/me` 或 `/inbox` |

启动提交包含 `inputs`，需要调用模型时提供稳定的 `request_key`。提交审核动作时保存服务器返回的 `binding`，同时提供 `kind`、`fields` 和 `request_key`。渠道由接口确定，确认要绑定当前候选与等待点。同键重放可恢复原结果，未知的付费结果须先对账。

表单支持文本、具名或内联枚举、嵌套记录和文件。单个上传文件最多 8 MiB，启动 JSON 请求最多 32 MiB。网页动作支持表单与显式确认，流程作者应为网页等待点选择这些渠道。

这些路径属于当前浏览器宿主。程序接入前请核对鉴权、JSON 结构、错误语义及接口稳定性。[V1 接口与请求示例](https://github.com/orchpact/orchpact/blob/main/docs/http-api.md)
