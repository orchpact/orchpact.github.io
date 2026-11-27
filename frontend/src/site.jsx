import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowDownToLine,
  Check,
  Clipboard,
  CornerDownLeft,
  GitBranch,
  Laptop,
  Moon,
  Search,
  Sun,
} from "lucide-react";
import {
  Badge,
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
  Input,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "./components/ui";

const icons = { system: Laptop, light: Sun, dark: Moon };
const themeNames = { system: "跟随系统", light: "浅色", dark: "深色" };

function ThemeControl() {
  const [theme, setTheme] = useState(
    document.documentElement.dataset.opTheme || "system",
  );
  const Icon = icons[theme];
  function change(event) {
    const value = event.target.value;
    if (value === "system") delete document.documentElement.dataset.opTheme;
    else document.documentElement.dataset.opTheme = value;
    try {
      if (value === "system") localStorage.removeItem("orchpact-public-theme");
      else localStorage.setItem("orchpact-public-theme", value);
    } catch {
      /* The in-page selection remains effective. */
    }
    setTheme(value);
  }
  return (
    <label className="theme-control" title={`外观 · ${themeNames[theme]}`}>
      <Icon size={18} aria-hidden="true" />
      <select aria-label="外观主题" value={theme} onChange={change}>
        {Object.entries(themeNames).map(([key, label]) => (
          <option value={key} key={key}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}

function CopyCode({ read }) {
  const [label, setLabel] = useState("复制");
  useEffect(() => {
    if (label === "复制") return;
    const timer = setTimeout(() => setLabel("复制"), 2200);
    return () => clearTimeout(timer);
  }, [label]);
  async function copy() {
    const code = read();
    try {
      await navigator.clipboard.writeText(code.textContent);
      setLabel("已复制");
    } catch {
      const selection = window.getSelection(),
        range = document.createRange();
      range.selectNodeContents(code);
      selection.removeAllRanges();
      selection.addRange(range);
      setLabel("已选中，请手动复制");
    }
  }
  return (
    <Button variant="ghost" size="sm" className="copy-button" onClick={copy}>
      <Clipboard size={15} aria-hidden="true" />
      <span aria-live="polite">{label}</span>
    </Button>
  );
}

const phaseFacts = {
  input: {
    status: "已接收订单",
    stat: "8",
    unit: "笔订单",
    step: "输入汇总",
    tone: "info",
  },
  repair: {
    status: "库存校验退回",
    stat: "O4",
    unit: "待调整订单",
    step: "校验反馈",
    tone: "warning",
  },
  accepted: {
    status: "交付已验收",
    stat: "17",
    unit: "批发货",
    step: "发运计划",
    tone: "accepted",
  },
};
function Manifest({ phase }) {
  const { stat, unit, status, step, tone } = phaseFacts[phase];
  return (
    <div className="manifest">
      <div className="manifest-top">
        <span>订单路由</span>
        <span>3 仓 / 8 单</span>
      </div>
      <div className="manifest-chart">
        <div className="warehouse-stack" aria-label="输入仓库">
          <span>
            <i>E</i>东仓
          </span>
          <span>
            <i>N</i>北仓
          </span>
          <span>
            <i>S</i>南仓
          </span>
        </div>
        <svg
          className="route-lines"
          viewBox="0 0 110 110"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <path d="M0 12H30Q40 12 47 23L58 44Q64 55 76 55H110M0 55H110M0 98H30Q40 98 47 87L58 66Q64 55 76 55" />
          <circle cx="77" cy="55" r="3.5" />
        </svg>
        <div className="manifest-result">
          <small>{step}</small>
          <strong>{stat}</strong>
          <span>{unit}</span>
        </div>
      </div>
      <div className="manifest-base">
        <span className={`outcome outcome-${tone}`}>
          {phase === "accepted" ? (
            <Check size={14} aria-hidden="true" />
          ) : (
            <GitBranch size={14} aria-hidden="true" />
          )}
          {status}
        </span>
        {phase === "accepted" && (
          <a href="/assets/fulfillment-release.json" download="release.json">
            <ArrowDownToLine size={15} aria-hidden="true" /> release.json
          </a>
        )}
      </div>
    </div>
  );
}
function Replay({ steps }) {
  return (
    <Tabs className="replay-tabs" defaultValue="accepted">
      <TabsList aria-label="选择订单回放阶段">
        {steps.map(({ id, title }) => (
          <TabsTrigger key={id} value={id}>
            {title}
          </TabsTrigger>
        ))}
      </TabsList>
      {steps.map(({ id, body }) => (
        <TabsContent key={id} value={id}>
          <Manifest phase={id} />
          <p className="replay-body">{body}</p>
        </TabsContent>
      ))}
    </Tabs>
  );
}
function ContractExplorer({ contracts }) {
  const keys = {
    definition: "团队声明",
    binding: "资源安装",
    invocation: "直接运行",
    snapshot: "运行记录",
  };
  const code = useRef(null);
  const [key, setKey] = useState("definition");
  return (
    <Tabs value={key} onValueChange={setKey} className="explorer">
      <TabsList aria-label="声明或调用片段">
        {Object.entries(keys).map(([id, label]) => (
          <TabsTrigger key={id} value={id}>
            {label}
          </TabsTrigger>
        ))}
      </TabsList>
      {Object.keys(keys).map((id) => (
        <TabsContent key={id} value={id}>
          <div className="code-window">
            <header>
              <span>{contracts[id].file}</span>
              <CopyCode read={() => code.current} />
            </header>
            <pre tabIndex="0">
              <code ref={id === key ? code : null}>
                {JSON.stringify(contracts[id].value, null, 2)}
              </code>
            </pre>
          </div>
          <p>{contracts[id].caption}</p>
        </TabsContent>
      ))}
    </Tabs>
  );
}
function RuntimeExplorer({ examples }) {
  const [state, setState] = useState(examples.initialState);
  const dispatch = (action) =>
    setState((old) => examples.transition(old, action));
  const frames = examples.scenarios[state.scenario],
    frame = frames[state.index];
  const accepted =
    frame.record.review?.passed &&
    frame.record.review.reviewed_artifact_ids?.includes(frame.record.artifact);
  const tone = accepted ? "accepted" : frame.tone || "info";
  const labels = {
    normal: "正常交付",
    repair: "审校返工",
    unknown: "结果未知",
  };
  return (
    <Tabs
      className="explorer"
      value={state.scenario}
      onValueChange={(value) => dispatch({ type: "scenario", value })}
    >
      <TabsList aria-label="执行场景">
        {Object.entries(labels).map(([key, label]) => (
          <TabsTrigger key={key} value={key}>
            {label}
          </TabsTrigger>
        ))}
      </TabsList>
      <TabsContent value={state.scenario}>
        <div className="runtime-grid">
          <ol className="event-rail">
            {frames.map(({ label }, index) => (
              <li key={label}>
                <Button
                  variant="ghost"
                  aria-current={index === state.index ? "step" : undefined}
                  onClick={() => dispatch({ type: "select", index })}
                >
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  {label}
                </Button>
              </li>
            ))}
          </ol>
          <div className="event-body">
            <Badge className={`outcome outcome-${tone}`}>
              {accepted && <Check size={14} aria-hidden="true" />}
              {frame.badge}
            </Badge>
            <h3>{frame.title}</h3>
            <p>{frame.description}</p>
            <div className="code-window">
              <header>{frame.recordLabel}</header>
              <pre tabIndex="0">
                <code>{JSON.stringify(frame.record, null, 2)}</code>
              </pre>
            </div>
            <p>{frame.note}</p>
            <div className="event-actions">
              <Button
                variant="outline"
                disabled={!state.index}
                onClick={() => dispatch({ type: "previous" })}
              >
                上一步
              </Button>
              <Button
                variant="outline"
                disabled={state.index === frames.length - 1}
                onClick={() => dispatch({ type: "next" })}
              >
                下一步
              </Button>
            </div>
          </div>
        </div>
      </TabsContent>
    </Tabs>
  );
}

let documentIndex;
function loadIndex() {
  documentIndex ??= fetch("/search-index.json", { credentials: "omit" })
    .then((response) => {
      if (!response.ok) throw Error("Search index unavailable");
      return response.json();
    })
    .catch((error) => {
      documentIndex = undefined;
      throw error;
    });
  return documentIndex;
}
function excerpt(text, query) {
  const first = query.split(/\s+/)[0].toLocaleLowerCase();
  const start = Math.max(0, text.toLocaleLowerCase().indexOf(first) - 20);
  return (
    (start ? "…" : "") +
    text.slice(start, start + 108) +
    (start + 108 < text.length ? "…" : "")
  );
}
function DocSearch() {
  const [open, setOpen] = useState(false),
    [query, setQuery] = useState(""),
    [rows, setRows] = useState([]);
  const [status, setStatus] = useState(""),
    [active, setActive] = useState(0);
  const input = useRef(null),
    list = useRef(null);
  const term = query.trim();
  useEffect(() => {
    function keydown(event) {
      if (
        event.isComposing ||
        event.target?.closest?.(
          'input, select, textarea, [contenteditable="true"]',
        )
      )
        return;
      if (
        event.key === "/" ||
        ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k")
      ) {
        event.preventDefault();
        setOpen(true);
      }
    }
    document.addEventListener("keydown", keydown);
    return () => document.removeEventListener("keydown", keydown);
  }, []);
  useEffect(() => {
    let current = true;
    setRows([]);
    setActive(0);
    if (!open || !term) {
      setStatus("输入关键词，在本站文档中查找。");
      return;
    }
    setStatus("正在读取文档索引…");
    loadIndex()
      .then((index) => {
        if (!current) return;
        const matches = window.OrchpactDocs.rankDocuments(index, term);
        setRows(matches);
        setStatus(
          matches.length
            ? `找到 ${matches.length} 篇相关文档。`
            : "没有匹配项，可以试试“工作流”或“备份”。",
        );
      })
      .catch(() => {
        if (current) setStatus("索引暂不可用，请使用文档目录浏览。");
      });
    return () => {
      current = false;
    };
  }, [term, open]);
  function keydown(event) {
    if (event.nativeEvent.isComposing || !rows.length) return;
    const index =
      event.key === "ArrowDown"
        ? Math.min(active + 1, rows.length - 1)
        : event.key === "ArrowUp"
          ? Math.max(active - 1, 0)
          : null;
    if (index !== null) {
      event.preventDefault();
      setActive(index);
      list.current.children[index]?.scrollIntoView({ block: "nearest" });
    } else if (event.key === "Enter") {
      event.preventDefault();
      location.assign(rows[active].url);
    }
  }
  return (
    <Dialog
      open={open}
      onOpenChange={(value) => {
        setOpen(value);
        if (!value) setQuery("");
      }}
    >
      <DialogTrigger asChild>
        <Button
          variant="outline"
          className="search-toggle"
          aria-label="搜索文档"
        >
          <Search size={16} aria-hidden="true" />
          <span>搜索文档</span>
          <kbd>/</kbd>
        </Button>
      </DialogTrigger>
      <DialogContent
        className="doc-search-dialog"
        onOpenAutoFocus={(event) => {
          event.preventDefault();
          input.current?.focus();
        }}
      >
        <DialogTitle>搜索文档</DialogTitle>
        <DialogDescription className="accessible-only">
          输入关键词，按上下方向键选择结果，按回车打开。
        </DialogDescription>
        <div className="search-field">
          <Search size={18} aria-hidden="true" />
          <Input
            ref={input}
            aria-label="搜索关键词"
            role="combobox"
            aria-expanded={Boolean(rows.length)}
            aria-controls="search-results"
            aria-autocomplete="list"
            aria-activedescendant={
              rows.length ? `search-result-${active}` : undefined
            }
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={keydown}
            placeholder="工作流、模型、备份…"
            type="search"
            autoComplete="off"
          />
        </div>
        <p className="search-status" role="status">
          {status}
        </p>
        <ul ref={list} id="search-results" role="listbox" aria-label="相关文档">
          {rows.map((row, index) => (
            <li
              key={row.url}
              id={`search-result-${index}`}
              role="option"
              aria-selected={index === active}
            >
              <a
                href={row.url}
                onFocus={() => setActive(index)}
                onMouseEnter={() => setActive(index)}
              >
                <div>
                  <small>{row.section}</small>
                  <strong>{row.title}</strong>
                  <p>{excerpt(row.text, term)}</p>
                </div>
                <CornerDownLeft size={14} aria-hidden="true" />
              </a>
            </li>
          ))}
        </ul>
      </DialogContent>
    </Dialog>
  );
}
function mount() {
  const render = (element, component) => {
    if (element) createRoot(element).render(component);
  };
  document
    .querySelectorAll("[data-theme-control]")
    .forEach((node) => render(node, <ThemeControl />));
  document
    .querySelectorAll("[data-search-control]")
    .forEach((node) => render(node, <DocSearch />));
  document
    .querySelectorAll("[data-copy-code]")
    .forEach((node) =>
      render(
        node,
        <CopyCode
          read={() => document.getElementById(node.dataset.copyCode)}
        />,
      ),
    );
  const replay = document.getElementById("fulfillment-replay");
  if (replay) {
    const steps = Array.from(replay.querySelectorAll("details"), (node) => ({
      id: node.dataset.phase,
      title: node.querySelector("summary").textContent,
      body: node.querySelector("p").textContent,
    }));
    render(replay, <Replay steps={steps} />);
    const examples = window.OrchpactExamples;
    render(
      document.getElementById("contract-explorer"),
      <ContractExplorer contracts={examples.contracts} />,
    );
    render(
      document.getElementById("runtime-explorer"),
      <RuntimeExplorer examples={examples} />,
    );
    function revealSection() {
      const target = document.getElementById(location.hash.slice(1));
      if (target?.matches("details")) target.open = true;
    }
    window.addEventListener("hashchange", revealSection);
    revealSection();
  }
}
if (document.readyState === "loading")
  document.addEventListener("DOMContentLoaded", mount, { once: true });
else mount();
