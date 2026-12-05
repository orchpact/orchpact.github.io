# 仓储环境监控设备交付

交付方为不同客户安装同一类仓储环境监控系统。每次交付填一份现场 Excel，附上登记过的照片，按固定模板生成 12 份可编辑的 Word 文档。包内保留原始工作簿、照片、自动检查报告和文件摘要。示例中的企业、现场、设备、测试值和照片为演示资料。

## 在电脑上生成一套文档

安装 Python 3.11 或更高版本，解压示例，打开终端进入解压目录，然后依次执行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python handover.py sample/现场资料.xlsx sample/photos --output 我方交付包.zip
```

Windows 将 `python3` 改为 `py -3`，将 `.venv/bin/python` 改为 `.venv\Scripts\python.exe`。Word 或 WPS 可编辑 DOCX。模板首选 Hiragino Sans GB，可在 Office 中换成本机的简体中文字体。输出文件名必须未被使用。

再用退回样本试一次：

```sh
.venv/bin/python handover.py sample/返工资料.xlsx sample/photos --output 返工输出.zip
```

程序指出 `T-04` 温度偏差 0.80°C 超过 0.50°C，退出码为 2，目录里没有 `返工输出.zip`。换成复测资料再生成，合格样本的 T-04 偏差是 0.40°C。

## 为下一个客户复用

1. 复制 `sample/现场资料.xlsx`。在「项目」填写新项目编号、客户、现场、日期、交付方、质保与连续运行采样统计。
2. 更新「设备」和「调试」。用设备编号关联调试行，序列号与端口标签各自唯一。每个区域有一台网关和至少一支探头。支持 2–30 台设备。
3. 在「告警」为每个区域填一次实际触发、通知和恢复记录；「未结项」填实际分级、负责人、期限和状态。同时满足阻断项已关闭，开放的一般项在交付时未逾期。
4. 替换照片文件，在「照片」改文件名、关联范围、日期和说明。至少有一张现场总览，最多六张。可关联设备编号或区域。上传前将 JPEG/PNG 压缩至每张 200 KB 以内。
5. 保留表名和列名。填原始事实，将公式粘贴为值。设备和照片编号填文本，读数填数字。把新 Excel、照片目录和新 ZIP 名交给 `handover.py`。模板版本固定文档结构、规则和签字栏。

| 自动核验 | 放行标准 |
| --- | --- |
| 台账 | 型号、标签、分区和调试设备可对应，外观和包装完好，无开放阻断项 |
| 调试 | 温度偏差 ≤ 0.50°C，网关通信成功率 ≥ 99% |
| 告警 | 触发值超过阈值，30 秒内收到通知并有恢复记录，每区一条 |
| 连续运行 | 至少 24 小时，按探头采样周期复算应收数，完整率 ≥ 99% |
| 照片 | 文件与登记表一一对应，关联范围存在，格式和尺寸有效 |
| 出包 | 12 份 Word 齐全，清单中的 SHA-256 与包内文件一致 |

自动通过后还需要验收人对照照片、现场设备和原始记录，确认一般项的处理责任。客户和交付方在《客户验收单》签认，模板中的签字栏保持空白。

## 旧宿主集成的复现记录

本目录保留了仓储设备交付的独立 Python 示例。`handover.py` 和合成材料可以按前文在本机生成示例包。下列 `workflow.json`、管理接口、远程工具服务与运行脚本对应历史宿主。当前 `0.1.0.dev1` 开发版的应用使用声明式 `.orchflow`，在工作空间绑定插件；报告助手和 DOC-08 有各自的回归验收。这份设备样例的 ZIP 与企业十二文档的逐篇回传、重新确认和整批验收属于不同场景。[当前版本的安装与首次交付](https://orchpact.github.io/docs/getting-started/)

使用包含 [ZIP 交付修复](https://github.com/orchpact/orchpact/commit/1d41b6fb8bf98e1c724c6e7c5e5103c51fc3e981) 的 Orchpact 修订。使用专门的测试实例。文件登记服务与该示例空间配对，令牌只交给能访问该空间的运营者。本服务可读取原始现场资料，私有目录应随同备份与保留策略管理。用可信 HTTPS 证书，在 Orchpact 进程和操作电脑都能信任该证书的前提下启动工具服务。对于本地自签测试证书，将证书加入两端信任库，保持证书校验开启。

```sh
# 在本机 shell 中安全读入至少 32 字符的新工具令牌。
read -rs HANDOVER_TOOL_SECRET
export HANDOVER_TOOL_SECRET
.venv/bin/python tool_server.py --cert /private/cert.pem --key /private/key.pem --data-dir ./private-sources
```

打开另一个终端。以同一台电脑部署本机 Orchpact 为例：

```sh
.venv/bin/python orchpact_run.py install --tool-url https://127.0.0.1:9443
```

脚本提示读取实例管理员密码和工具令牌。它发布或读取工作流修订，创建示例 Workspace，绑定四个工具，并为交付验收组开启独立验收。工具令牌会通过管理配置 API 保存。使用 Docker 时把工具地址换成容器可达且证书匹配的 HTTPS 地址。首次运行要求发起账号至少拥有正的可用平台积分以通过准入，示例工具计价为 0。

从安装结果复制 Workspace ID。运行下面的命令，替换其中的 `WORKSPACE_ID`：

```sh
.venv/bin/python orchpact_run.py run --workspace WORKSPACE_ID --tool-url https://127.0.0.1:9443 sample/现场资料.xlsx sample/photos
```

脚本把 Excel 和照片登记到私有工具服务，只把资料 SHA-256 引用送进工作流。相同内容重复提交会回读原运行。打开脚本打印的运行链接，核对三个检查节点，再选「最终交付」。待验收时可下载候选，核验后点「验收此版本」，填写依据并提交。交付通过后下载 ZIP。同样运行返工资料可以在「复算调试与告警」节点下载检查报告。查看偏差后请现场复测，再提交改过的资料作为新运行。

工作流由确定性工具节点执行，生成过程中不调用模型。可执行定义为 `workflow.json`，固定文档模板在 `handover.py`。
