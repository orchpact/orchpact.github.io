import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Check,
  Clipboard,
  CornerDownLeft,
  Laptop,
  Moon,
  Search,
  Sun,
} from "lucide-react";
import {
  Button,
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
  Input,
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
}
if (document.readyState === "loading")
  document.addEventListener("DOMContentLoaded", mount, { once: true });
else mount();
