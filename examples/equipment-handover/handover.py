"""Render a repeatable equipment handover from a fixed Excel contract."""
from argparse import ArgumentParser
from base64 import b64decode, b64encode
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from PIL import Image

VERSION = "1.0.0"
MIB = 1024 ** 2
CHECKS = ("inventory", "commissioning", "photos")
FIELDS = {
    "项目": "字段 值",
    "设备": "设备编号 序列号 类型 型号 区域 安装位 端口标签 外观包装 附件 采样秒数",
    "调试": "设备编号 核验项 参考值 实测值 单位 调试人 调试日期",
    "告警": "区域 触发设备 告警限值 触发测量 通知秒数 已恢复",
    "照片": "照片编号 文件名 关联范围 拍摄日期 说明",
    "未结项": "编号 描述 分级 状态 负责人 完成期限",
}
PROJECT_FIELDS = (
    "项目编号 项目名称 客户 交付方 现场 交付日期 运维联系人 质保月数 "
    "观察开始 观察结束 应收采样数 实收采样数"
).split()
LIMITS = {
    "probe_deviation_c": Decimal("0.5"), "gateway_success_pct": Decimal("99"),
    "alarm_seconds": 30, "soak_hours": 24, "sample_ratio_pct": Decimal("99"),
}
TOOL_LABELS = {
    "inventory": "台账和范围", "commissioning": "调试和告警", "photos": "现场照片",
}
DOCUMENTS = (
    "交付文件索引", "项目交付说明", "设备资产台账", "到货开箱记录",
    "安装位置与接线记录", "参数配置交接表", "点位调试记录", "告警联动测试记录",
    "连续运行报告", "现场照片记录", "遗留事项与质保交接", "客户验收单",
)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()

NUMERIC_FIELDS = {
    "质保月数", "应收采样数", "实收采样数", "采样秒数", "参考值", "实测值",
    "告警限值", "触发测量", "通知秒数",
}


def rows_for(book, sheet):
    table = book[sheet]
    keys = FIELDS[sheet].split()
    require(table.max_row <= 101 and table.max_column == len(keys), f"{sheet}表行数或列数不符合模板")
    rows = iter(table.iter_rows(max_row=table.max_row, max_col=len(keys)))
    require([cell.value for cell in next(rows)] == keys, f"{sheet}表表头与模板不一致")
    result = []
    for line, cells in enumerate(rows, 2):
        if all(cell.value is None for cell in cells):
            continue
        require(all(cell.data_type != "f" for cell in cells), f"{sheet}第 {line} 行含公式，请粘贴为值")
        values = []
        for key, cell in zip(keys, cells):
            field = str(cells[0].value).strip() if sheet == "项目" and key == "值" else key
            raw = cell.value
            if isinstance(raw, datetime) and field in {"观察开始", "观察结束"}:
                raw = raw.strftime("%Y-%m-%d %H:%M")
            elif isinstance(raw, (datetime, date)) and field in {"交付日期", "调试日期", "拍摄日期", "完成期限"}:
                raw = (raw.date() if isinstance(raw, datetime) else raw).isoformat()
            if field in NUMERIC_FIELDS:
                valid = isinstance(raw, (int, float)) and not isinstance(raw, bool)
            else:
                raw = raw.strip() if isinstance(raw, str) else raw
                valid = isinstance(raw, str) and 0 < len(raw) <= 180
            require(valid, f"{sheet}第 {line} 行 {field} 为空、格式无效或内容过长")
            values.append(raw)
        result.append(dict(zip(keys, values)))
    return result

def unique(rows, key, label):
    values = [row[key] for row in rows]
    require(len(values) == len(set(values)), f"{label}重复")
    return set(values)

def value(row, key):
    number = row[key]
    require(isinstance(number, (int, float)) and not isinstance(number, bool), f"{key}必须是数字单元格")
    number = Decimal(str(number))
    require(number.is_finite(), f"{key}缺少有限数值")
    return number

def integer(row, key):
    number = value(row, key)
    require(number >= 0 and number == number.to_integral_value(), f"{key}必须是非负整数")
    return int(number)

def load_input(raw):
    require(len(raw) <= MIB, "Excel 超过 1 MiB")
    with ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        require(len(entries) <= 100 and sum(e.file_size for e in entries) <= 5 * MIB, "Excel 解压后超过限制")
        require(not any("vbaProject" in e.filename for e in entries), "请使用无宏 XLSX")
    book = load_workbook(BytesIO(raw), read_only=False, keep_links=False)
    try:
        require(set(book.sheetnames) == set(FIELDS), "工作簿须包含项目、设备、调试、告警、照片、未结项六张表")
        sheets = {name: rows_for(book, name) for name in FIELDS}
    finally:
        book.close()
    unique(sheets["项目"], "字段", "项目字段")
    project = {row["字段"]: row["值"] for row in sheets.pop("项目")}
    require(set(project) == set(PROJECT_FIELDS), "项目信息字段与模板不一致")
    return project, sheets

def validate_inventory(project, sheets, _photos):
    for key in PROJECT_FIELDS[:7]:
        require(isinstance(project[key], str) and len(project[key]) <= 72, f"{key}须为不超过 72 字的文本")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{2,47}", project["项目编号"]), "项目编号仅用字母、数字和连字符")
    deliver = date.fromisoformat(project["交付日期"])
    require(1 <= integer(project, "质保月数") <= 60, "质保月数须为 1–60")
    assets = sheets["设备"]
    require(2 <= len(assets) <= 30, "资产须为 2–30 台")
    for field in ("设备编号", "序列号", "端口标签"):
        unique(assets, field, field)
    zones = {row["区域"] for row in assets}
    for zone in zones:
        kinds = [row["类型"] for row in assets if row["区域"] == zone]
        require(kinds.count("网关") == 1 and "探头" in kinds, f"{zone}应有 1 台网关和至少 1 支探头")
    for row in assets:
        ident = row["设备编号"]
        require(row["类型"] in {"网关", "探头"}, f"{ident}设备类型超出模板")
        require(row["外观包装"] == "完好", f"{ident}外观或包装状态不合格")
        require(10 <= integer(row, "采样秒数") <= 3600, f"{ident}采样周期超出允许范围")
    unique(sheets["未结项"], "编号", "未结项编号")
    for row in sheets["未结项"]:
        require(row["分级"] in {"一般", "阻断"} and row["状态"] in {"待跟进", "已关闭"}, f"{row['编号']}的分级或状态不在约定范围")
        due = date.fromisoformat(row["完成期限"])
        require(row["状态"] == "已关闭" or (row["分级"] == "一般" and due >= deliver),
                f"{row['编号']}仍有阻断事项或已过完成期限")
    return f"{len(assets)} 台设备及 {len(zones)} 个区域已对齐，未发现未关闭的阻断项。"

def validate_commissioning(project, sheets, _photos):
    devices = {row["设备编号"]: row for row in sheets["设备"]}
    measures = sheets["调试"]
    require(unique(measures, "设备编号", "调试设备编号") == set(devices), "调试记录与设备台账应一一对应")
    deliver = date.fromisoformat(project["交付日期"])
    for row in measures:
        ident = row["设备编号"]
        require(date.fromisoformat(row["调试日期"]) <= deliver, f"{ident}的调试日期晚于交付日期")
        target, actual = value(row, "参考值"), value(row, "实测值")
        if devices[ident]["类型"] == "网关":
            require(row["核验项"] == "通信成功率" and row["单位"] == "%", f"{ident}的调试项或单位错误")
            require(target == 100 and LIMITS["gateway_success_pct"] <= actual <= 100, f"{ident}的通信成功率低于 99% 或数据无效")
        else:
            require(row["核验项"] == "温度校准" and row["单位"] == "°C", f"{ident}的调试项或单位错误")
            deviation = abs(target - actual)
            require(deviation <= LIMITS["probe_deviation_c"], f"{ident}温度偏差 {deviation:.2f} °C，超过 0.50 °C")
    alarms = sheets["告警"]
    require(unique(alarms, "区域", "告警区域") == {row["区域"] for row in devices.values()}, "每个区域须有一条告警触发与恢复记录")
    for row in alarms:
        device = devices.get(row["触发设备"])
        require(device and device["区域"] == row["区域"] and device["类型"] == "探头", f"{row['区域']}的告警触发设备与台账不符")
        require(value(row, "触发测量") > value(row, "告警限值") and
                0 <= integer(row, "通知秒数") <= LIMITS["alarm_seconds"] and row["已恢复"] == "是", f"{row['区域']}告警或恢复不合格")
    start = datetime.strptime(project["观察开始"], "%Y-%m-%d %H:%M")
    end = datetime.strptime(project["观察结束"], "%Y-%m-%d %H:%M")
    require(end.date() <= deliver and (end-start).total_seconds() >= LIMITS["soak_hours"]*3600, "连续运行记录不足 24 小时或晚于交付日")
    expected, actual = integer(project, "应收采样数"), integer(project, "实收采样数")
    calculated = sum(int((end-start).total_seconds()) // integer(row, "采样秒数")
                     for row in devices.values() if row["类型"] == "探头")
    require(expected == calculated > 0 and 0 <= actual <= expected and Decimal(actual)*100/expected >= LIMITS["sample_ratio_pct"],
            "应收采样数与探头周期不一致，或采样完整率低于 99%")
    return f"{len(measures)} 项点检、{len(alarms)} 项告警和连续运行检查通过。"

def validate_photos(project, sheets, photos):
    entries = sheets["照片"]
    require(1 <= len(entries) <= 6 and any(row["关联范围"] == "现场总览" for row in entries), "至少需要一张现场总览照片，最多六张")
    unique(entries, "照片编号", "照片编号")
    require(unique(entries, "文件名", "照片文件名") == set(photos), "照片表和照片文件不一一对应")
    ranges = {"现场总览"} | {row["区域"] for row in sheets["设备"]} | {row["设备编号"] for row in sheets["设备"]}
    for row in entries:
        name = row["文件名"]
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}\.(jpg|jpeg|png)", name), f"{name}文件名或类型超出模板")
        require(row["关联范围"] in ranges and date.fromisoformat(row["拍摄日期"]) <= date.fromisoformat(project["交付日期"]),
                f"{name}关联范围无效或拍摄日期晚于交付")
        raw = photos[name]
        require(len(raw) <= 200_000, f"{name}超过 200 KB，请先压缩")
        with Image.open(BytesIO(raw)) as picture:
            require(picture.format == ("PNG" if name.endswith(".png") else "JPEG") and max(picture.size) <= 4096,
                    f"{name}的媒体类型或尺寸无效")
            picture.verify()
    return f"{len(entries)} 张照片通过格式、大小和关联核验。照片内容由验收人复核。"

VALIDATORS = {
    "inventory": validate_inventory, "commissioning": validate_commissioning, "photos": validate_photos,
}

def run_checks(raw, photos):
    project, sheets = load_input(raw)
    findings = {}
    for key, validator in VALIDATORS.items():
        try:
            findings[key] = {"status": "PASS", "message": validator(project, sheets, photos)}
        except (ValueError, OSError, ZeroDivisionError) as error:
            findings[key] = {"status": "FAIL", "message": str(error)}
    return project, sheets, findings

def select(rows, fields):
    return [[row[key] for key in fields] for row in rows]

def metric_rows(sheets):
    result = []
    for row in sheets["调试"]:
        note = ("下限 99%" if row["单位"] == "%" else
                f"偏差 {abs(value(row, '实测值') - value(row, '参考值')):.2f} °C")
        result.append(list(row.values()) + [note])
    return result

def sections(project, sheets):
    assets, alarms, issues = (sheets[key] for key in ("设备", "告警", "未结项"))
    sampling = Decimal(project["实收采样数"])*100/Decimal(project["应收采样数"])
    open_issues = [row for row in issues if row["状态"] == "待跟进"]
    scope = "交付范围"
    return [
        ("交付索引", ["用本页核对提交范围。验收结论在第 12 份文件签认。"],
         ["编号", "文件"], [[f"{i:02d}", title] for i,title in enumerate(DOCUMENTS, 1)]),
        (scope, [f"本项目在{project['现场']}部署仓储环境监控设备，覆盖 {len({row['区域'] for row in assets})} 个区域。交付包含安装、参数、调试、告警和连续运行记录。",
                 "交接后由接收方确认现场条件及日常运维责任。"],
         ["范围", "内容"], [["系统", "区域温度监测与告警通知"], ["安装", "台账所列网关和温度探头"], ["运维", project["运维联系人"]]]),
        ("已交付设备", ["设备编号、序列号与区域对应现场资产标签。"],
         ["设备编号", "序列号", "类型", "型号", "区域"], select(assets, ("设备编号","序列号","类型","型号","区域"))),
        ("到货清点", ["外观与随附配件按现场清点表逐项登记。"],
         ["设备编号", "型号", "外观包装", "附件"], select(assets, ("设备编号","型号","外观包装","附件"))),
        ("安装位置与端口", ["按区域和端口标签定位现场设备，变更接线时同步更新台账。"],
         ["设备编号", "区域", "安装位", "端口标签"], select(assets, ("设备编号","区域","安装位","端口标签"))),
        ("运行参数", ["移交采样周期和区域告警限值。设备口令及网络访问凭据由接收方另行保管。"],
         ["设备编号", "区域", "采样周期 秒", "区域限值 °C"],
         [[row["设备编号"], row["区域"], row["采样秒数"], next(a["告警限值"] for a in alarms if a["区域"]==row["区域"])] for row in assets]),
        ("调试测量", ["探头偏差 ≤ 0.50 °C，网关通信成功率 ≥ 99%。该表逐条引用调试工作表。"],
         FIELDS["调试"].split() + ["核验"], metric_rows(sheets)),
        ("触发与恢复", ["测量值须超过阈值，30 秒内收到通知，并确认恢复。"],
         FIELDS["告警"].split(), [list(row.values()) for row in alarms]),
        ("观察窗口与结果", ["连续运行至少 24 小时，采样完整率至少 99%。"],
         ["指标", "现场记录"], [["观察开始", project["观察开始"]], ["观察结束", project["观察结束"]],
         ["应收 / 实收", f"{project['应收采样数']} / {project['实收采样数']}"], ["采样完整率", f"{sampling:.2f}%"]]),
        ("现场佐证", ["照片用于复核安装范围、标签和现场状态。关联关系按现场资料登记。"],
         ["照片", "关联范围", "拍摄日期", "说明"], select(sheets["照片"], ("照片编号","关联范围","拍摄日期","说明"))),
        ("遗留事项", [f"质保期为 {project['质保月数']} 个月，起算日以双方签认日期为准。",
                     f"运维接收方联系岗位为{project['运维联系人']}。关闭记录由相应负责人留档。"],
         FIELDS["未结项"].split(), [list(row.values()) for row in issues]),
        ("验收条件", [f"自动核对已通过。请现场复核设备和照片，并确认 {len(open_issues)} 项一般遗留事项的跟进责任。",
                     "客户代表和交付方应按合同签认。本页保留签字栏供现场办理。"],
         ["核对项目","标准"], [["交付范围","设备序列号、端口和调试记录一一对应"],
         ["调试与告警","偏差、成功率、告警耗时及恢复符合约定"],
         ["运行与照片","连续 24 小时、完整率 ≥ 99%，复核现场照片"],
         ["遗留事项","无开放阻断项，一般项有负责人和期限"]]),
    ]

def east_asian_font(style, font):
    style.font.name = font
    fonts = style.element.get_or_add_rPr().rFonts
    for theme_attribute in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + theme_attribute), None)
    fonts.set(qn("w:eastAsia"), font)

def render_document(project, number, section, photos, photo_rows):
    document = Document()
    font = "Hiragino Sans GB"
    for name in ("Normal", "Title", "Heading 1", "Header", "Footer"):
        east_asian_font(document.styles[name], font)
    document.styles["Normal"].font.size = Pt(10)
    document.styles["Normal"].paragraph_format.space_after = Pt(6)
    title = document.styles["Title"]
    title.font.color.rgb = RGBColor.from_string("181922")
    title.font.size = Pt(25)
    border = title.element.get_or_add_pPr().find(qn("w:pBdr"))
    if border is not None:
        title.element.get_or_add_pPr().remove(border)
    document.styles["Heading 1"].font.color.rgb = RGBColor.from_string("262896")
    document.styles["Heading 1"].font.size = Pt(14)
    page = document.sections[0]
    page.page_width, page.page_height = Inches(8.27), Inches(11.69)
    page.top_margin = page.bottom_margin = Inches(.7)
    page.left_margin = page.right_margin = Inches(.72)
    header = page.header.paragraphs[0]
    header.add_run(project["交付方"] + "  /  " + project["项目编号"]).font.size = Pt(9)
    footer = page.footer.paragraphs[0]
    footer.add_run(f"文件 {number:02d}  ·  模板 {VERSION}  ·  {project['交付日期']}").font.size = Pt(9)
    properties = document.core_properties
    properties.title = DOCUMENTS[number-1]
    properties.subject = project["项目编号"]
    properties.author = project["交付方"]
    document.add_paragraph(DOCUMENTS[number-1], style="Title")
    document.add_paragraph(project["项目名称"] + "  /  " + project["客户"] + "\n" + project["现场"] + "  /  " + project["交付日期"])
    heading, paragraphs, columns, rows = section
    document.add_heading(heading, level=1)
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    table = document.add_table(rows=1, cols=len(columns))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    repeat = OxmlElement("w:tblHeader")
    table.rows[0]._tr.get_or_add_trPr().append(repeat)
    for cell, label in zip(table.rows[0].cells, columns):
        cell.text = label
        shade = OxmlElement("w:shd")
        shade.set(qn("w:fill"), "E8E9FF")
        cell._tc.get_or_add_tcPr().append(shade)
        cell.paragraphs[0].runs[0].bold = True
    for row_data in rows:
        cells = table.add_row().cells
        for cell, contents in zip(cells, row_data):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.text = str(contents)
            cell.paragraphs[0].paragraph_format.space_after = Pt(3)
            cell.paragraphs[0].paragraph_format.space_before = Pt(3)
    if number == 10:
        for i, row in enumerate(photo_rows):
            if i:
                document.add_page_break()
            document.add_paragraph(row["照片编号"] + "  " + row["关联范围"])
            document.add_picture(BytesIO(photos[row["文件名"]]), width=Inches(5.9))
    if number == 12:
        document.add_heading("签认", level=1)
        document.add_paragraph("客户代表 ____________________    日期 ____________________")
        document.add_paragraph("交付代表 ____________________    日期 ____________________")
        document.add_paragraph("附加意见 __________________________________________________")
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()

def build_package(raw, photos):
    project, sheets, findings = run_checks(raw, photos)
    report = {
        "project": project["项目编号"], "template_version": VERSION,
        "status": "ready_for_review" if all(v["status"] == "PASS" for v in findings.values()) else "blocked",
        "checks": findings,
    }
    if report["status"] == "blocked":
        return report, None
    files = {}
    for i, section in enumerate(sections(project, sheets), 1):
        name = f"{i:02d}-{DOCUMENTS[i-1]}.docx"
        files[name] = render_document(project, i, section, photos, sheets["照片"])
    files["验收检查.json"] = json_bytes(report)
    files["资料/现场资料.xlsx"] = raw
    files.update({f"资料/照片/{name}": data for name, data in photos.items()})
    manifest = dict(project=report["project"], template_version=VERSION, documents=len(DOCUMENTS),
                    sha256={name: sha256(data).hexdigest() for name, data in files.items()})
    files["交付清单.json"] = json_bytes(manifest)
    bag = BytesIO()
    with ZipFile(bag, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return report, bag.getvalue()

def verify_package(data):
    with ZipFile(BytesIO(data)) as archive:
        info = archive.infolist()
        require(len(info) <= 22 and sum(entry.file_size for entry in info) <= 10 * MIB, "交付包超过核验限制")
        entries = [entry.filename for entry in info]
        manifest = json.loads(archive.read("交付清单.json"))
        require(len(entries) == len(set(entries)) and set(entries) == set(manifest["sha256"]) | {"交付清单.json"}, "文件集合不匹配")
        for name, digest in manifest["sha256"].items():
            require(sha256(archive.read(name)).hexdigest() == digest, f"{name}摘要不一致")
        require(manifest["documents"] == len(DOCUMENTS) and
                all(f"{i:02d}-{title}.docx" in entries for i, title in enumerate(DOCUMENTS, 1)), "交付文档缺项")
        require(json.loads(archive.read("验收检查.json"))["status"] == "ready_for_review", "交付未通过自动检查")
    return manifest

def read_files(workbook, photo_dir):
    photo_paths = sorted(photo_dir.iterdir())
    require(1 <= len(photo_paths) <= 6 and all(p.is_file() and not p.is_symlink() and p.stat().st_size <= 200_000 for p in photo_paths),
            "照片目录只应包含 1–6 张小于等于 200 KB 的照片")
    require(workbook.stat().st_size <= MIB, "Excel 超过 1 MiB")
    return workbook.read_bytes(), {p.name: p.read_bytes() for p in photo_paths}

def tool_input(raw, photos):
    return {"workbook": b64encode(raw).decode(), "photos": {key:b64encode(data).decode() for key, data in photos.items()}}

def decode_tool_input(value):
    raw = b64decode(value["workbook"], validate=True)
    photos = value["photos"]
    require(len(photos) <= 6 and all(len(v) <= 266_668 for v in photos.values()), "照片超过限制")
    return raw, {key:b64decode(data, validate=True) for key, data in photos.items()}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("photos", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        require(not args.output.exists(), "输出已存在，请用新文件名")
        report, package = build_package(*read_files(args.workbook, args.photos))
        print(json_bytes(report).decode(), end="")
        if package is None:
            return 2
        verify_package(package)
        with args.output.open("xb") as stream:
            stream.write(package)
        return 0
    except (ValueError, OSError, KeyError, BadZipFile, InvalidFileException) as error:
        parser.exit(2, f"输入或输出错误：{error}\n")

if __name__ == "__main__":
    raise SystemExit(main())
