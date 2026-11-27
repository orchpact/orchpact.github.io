(function (root) {
  "use strict";
  const configuration = {
    startOnLoad: false,
    securityLevel: "strict",
    suppressErrorRendering: true,
    theme: "base",
    maxTextSize: 50000,
    maxEdges: 1000,
    htmlLabels: false,
    fontFamily:
      "Inter, -apple-system, PingFang SC, Microsoft YaHei, sans-serif",
    flowchart: { htmlLabels: false, curve: "basis", useMaxWidth: false },
  };
  function readTheme(surface) {
    const styles = root.getComputedStyle(surface),
      token = (name) => styles.getPropertyValue("--op-" + name).trim();
    return {
      background: token("surface"),
      primaryColor: token("surface"),
      primaryTextColor: token("text"),
      primaryBorderColor: token("control"),
      lineColor: token("edge"),
      secondaryColor: token("selected-bg"),
      tertiaryColor: token("page"),
      edgeLabelBackground: token("surface"),
      fontSize: "15px",
    };
  }
  function diagramBlock(pre, index) {
    const doc = pre.ownerDocument,
      block = pre.closest(".doc-code") || pre;
    const figure = doc.createElement("figure"),
      caption = doc.createElement("figcaption"),
      viewport = doc.createElement("div");
    const source = doc.createElement("details"),
      summary = doc.createElement("summary"),
      notice = doc.createElement("p");
    figure.className = "doc-diagram";
    caption.id = `diagram-caption-${index}`;
    caption.textContent = `流程图 ${index} · 窄屏可横向滚动`;
    viewport.className = "diagram-scroll";
    viewport.tabIndex = 0;
    viewport.setAttribute("role", "region");
    viewport.setAttribute("aria-labelledby", caption.id);
    source.className = "diagram-source";
    summary.textContent = "查看 Mermaid 源码";
    notice.className = "diagram-fallback";
    notice.hidden = true;
    notice.setAttribute("role", "status");
    notice.textContent =
      "图表暂时无法显示，下方保留可阅读和复制的 Mermaid 源码。";
    block.replaceWith(figure);
    source.append(summary, block);
    figure.append(caption, viewport, notice, source);
    return { pre, figure, viewport, source, notice, index, caption };
  }
  function watchDiagrams(doc, renderer) {
    const blocks = Array.from(
      doc.querySelectorAll(".prose pre code.language-mermaid"),
      (code, i) => diagramBlock(code.parentElement, i + 1),
    );
    if (!blocks.length) return;
    let version = 0,
      rendering = false;
    async function refresh() {
      version++;
      if (rendering) return;
      rendering = true;
      try {
        let current;
        do {
          current = version;
          for (const block of blocks) {
            if (current !== version) break;
            const { pre, viewport, source, notice, index, caption } = block;
            try {
              const themeVariables = readTheme(viewport);
              renderer.initialize({ ...configuration, themeVariables });
              const { svg } = await renderer.render(
                `orchpact-diagram-${index}-${current}`,
                pre.querySelector("code").textContent,
              );
              if (current !== version) break;
              // Mermaid's local strict-mode renderer sanitizes this SVG before returning it.
              const template = doc.createElement("template");
              template.innerHTML = svg;
              const drawing = template.content.querySelector("svg");
              if (!drawing) throw Error("No SVG returned");
              drawing.setAttribute("role", "img");
              drawing.setAttribute("aria-labelledby", caption.id);
              const width = Number(
                drawing.getAttribute("viewBox")?.trim().split(/[ ,]+/)[2],
              );
              if (Number.isFinite(width) && width > 0)
                drawing.style.minWidth = Math.ceil(width) + "px";
              viewport.replaceChildren(drawing);
              viewport.hidden = false;
              notice.hidden = true;
              pre.dataset.mermaidState = "rendered";
            } catch {
              if (current !== version) break;
              viewport.replaceChildren();
              viewport.hidden = true;
              notice.hidden = false;
              source.open = true;
              pre.dataset.mermaidState = "failed";
            }
          }
        } while (current !== version);
      } finally {
        rendering = false;
      }
    }
    new MutationObserver(refresh).observe(doc.documentElement, {
      attributes: true,
      attributeFilter: ["data-op-theme"],
    });
    root
      .matchMedia("(prefers-color-scheme: dark)")
      .addEventListener("change", refresh);
    refresh();
  }
  if (typeof module === "object" && module.exports)
    module.exports = { configuration, readTheme, watchDiagrams };
  else watchDiagrams(root.document, root.mermaid);
})(globalThis);
