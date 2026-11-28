import React from "react";
import { ArrowDownToLine, Check, GitBranch } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui";
import example from "../../src/assets/release-review.json";

function CanarySummary({ sample }) {
  return (
    <>
      {sample.p95_ms} ms · {sample.error_rate_pct}%
    </>
  );
}

const states = {
  input: { label: "并行取证", tone: "info" },
  blocked: { label: "欧洲延迟超标", tone: "warning" },
  repair: { label: "复测通过，待验收", tone: "warning" },
  accepted: { label: "交付已验收", tone: "accepted" },
};

function ReviewGraph({ phase }) {
  const { release, evidence, policy } = example;
  const collecting = phase === "input";
  const blocked = phase === "blocked";
  const accepted = phase === "accepted";
  const europe =
    phase === "repair" || accepted
      ? evidence.europe.retest
      : evidence.europe.initial;
  const { label, tone } = states[phase];
  const branches = [
    {
      id: "api",
      title: "接口回归",
      detail: collecting
        ? "接口契约与旧客户端"
        : evidence.api.cases_passed +
          "/" +
          evidence.api.cases_total +
          " 条通过",
    },
    {
      id: "db",
      title: "数据库兼容",
      detail: collecting ? "新旧版本兼容与回滚" : "兼容 · 回滚已演练",
    },
    {
      id: "apac",
      title: "亚太灰度",
      detail: collecting ? (
        "采集延迟与错误率"
      ) : (
        <CanarySummary sample={evidence.apac} />
      ),
    },
    {
      id: "eu",
      title: "欧洲灰度",
      detail: collecting ? (
        "采集延迟与错误率"
      ) : (
        <CanarySummary sample={europe} />
      ),
    },
  ];

  return (
    <div className="manifest">
      <div className="manifest-top">
        <span>
          {release.service} · v{release.version}
        </span>
        <span>
          {release.canary_traffic_pct}% 流量 · {release.observation_minutes}{" "}
          分钟
        </span>
      </div>
      <div className="review-flow">
        <ul className="review-branches" aria-label="并行取证环节">
          {branches.map(({ id, title, detail }) => (
            <li
              key={id}
              data-tone={id === "eu" && blocked ? "warning" : undefined}
            >
              <strong>{title}</strong>
              <span>{detail}</span>
            </li>
          ))}
        </ul>
        <div className="review-join" aria-hidden="true">
          <span />
        </div>
        <div className="review-gate">
          <small>发布门禁</small>
          <strong>P95 ≤ {policy.p95_limit_ms} ms</strong>
          <span>错误率 ≤ {policy.error_rate_limit_pct}%</span>
        </div>
      </div>
      <div className="manifest-base">
        <span className={"outcome outcome-" + tone}>
          {accepted ? (
            <Check size={14} aria-hidden="true" />
          ) : (
            <GitBranch size={14} aria-hidden="true" />
          )}
          {label}
        </span>
        {accepted && (
          <a href="/assets/release-review.json" download="release-review.json">
            <ArrowDownToLine size={15} aria-hidden="true" /> 下载发布评审记录
          </a>
        )}
      </div>
    </div>
  );
}

export function ReleaseReplay({ steps }) {
  return (
    <Tabs className="replay-tabs" defaultValue="input">
      <TabsList aria-label="选择发布评审阶段">
        {steps.map(({ id, title }) => (
          <TabsTrigger key={id} value={id}>
            {title}
          </TabsTrigger>
        ))}
      </TabsList>
      {steps.map(({ id, body }) => (
        <TabsContent key={id} value={id}>
          <ReviewGraph phase={id} />
          <p className="replay-body">{body}</p>
        </TabsContent>
      ))}
    </Tabs>
  );
}
