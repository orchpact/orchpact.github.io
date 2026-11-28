import React from "react";
import { ArrowDownToLine, Check, CircleAlert } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui";

const ASSETS = "/assets/equipment-handover/";
const outputs = ["设备资产台账", "点位调试记录", "现场照片记录", "客户验收单"];

function HandoverPanel({ phase, description }) {
  if (phase === "accepted") {
    return (
      <>
        <div className="manifest">
          <div className="manifest-top">
            <span>WH-2026-041</span>
            <span>模板 1.0.0</span>
          </div>
          <div className="handover-delivery">
            <img src={ASSETS + "inspection-preview.webp"} alt="点位调试记录 Word 文档预览" width="380" height="340" />
            <div>
              <strong className="handover-total">12 份 Word</strong>
              <ul>{outputs.map(title => <li key={title}>{title}</li>)}</ul>
            </div>
          </div>
          <div className="manifest-base">
            <span className="outcome outcome-accepted"><Check size={14} aria-hidden="true" />示例验收通过</span>
            <a href={ASSETS + "delivery.zip"} download><ArrowDownToLine size={15} aria-hidden="true" />下载交付包 ZIP</a>
          </div>
        </div>
        <p className="replay-body">{description}</p>
      </>
    );
  }
  const blocked = phase === "blocked";
  return (
    <>
      <div className="manifest">
        <div className="manifest-top"><span>现场资料</span><span>模板 1.0.0</span></div>
        <div className="review-flow">
          <ul className="review-branches" aria-label="资料核验环节">
            <li><strong>设备台账</strong><span>3 个区域 · 9 台设备</span></li>
            <li data-tone={blocked ? "warning" : undefined}>
              <strong>调试、告警与运行</strong>
              <span>{blocked ? "T-04 偏差 0.80 °C" : "9 条实测 · 24 小时观测"}</span>
            </li>
            <li><strong>现场照片</strong><span>文件与拍摄记录关联</span></li>
          </ul>
          <div className="review-join" aria-hidden="true"><span /></div>
          <div className="review-gate">
            <small>{blocked ? "探头容差" : "交付模板"}</small>
            <strong>{blocked ? "≤ 0.50 °C" : "12 份文档"}</strong>
            <span>{blocked ? "复测后再提交" : "自动核验后送审"}</span>
          </div>
        </div>
        <div className="manifest-base">
          <span className={"outcome outcome-" + (blocked ? "warning" : "info")}>
            {blocked && <CircleAlert size={14} aria-hidden="true" />}
            {blocked ? "阻断出包" : "待核验资料"}
          </span>
          {blocked ? <a href={ASSETS + "blocked-checks.json"} download>下载退回报告</a>
            : <a href={ASSETS + "example.zip"} download>下载样例与工具</a>}
        </div>
      </div>
      <p className="replay-body">{description}</p>
    </>
  );
}

export function HandoverReplay({ steps }) {
  return (
    <Tabs className="replay-tabs" defaultValue="accepted">
      <TabsList aria-label="选择设备交付阶段">
        {steps.map(({ id, title }) => <TabsTrigger key={id} value={id}>{title}</TabsTrigger>)}
      </TabsList>
      {steps.map(({ id, body }) => (
        <TabsContent key={id} value={id}><HandoverPanel phase={id} description={body} /></TabsContent>
      ))}
    </Tabs>
  );
}
