(function (global) {
  "use strict";

  const PY_KEYWORDS = new Set([
    "False", "None", "True", "and", "as", "assert", "async", "await", "break",
    "class", "continue", "def", "del", "elif", "else", "except", "finally",
    "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
    "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
    "match", "case"
  ]);

  const PY_BUILTINS = new Set([
    "abs", "all", "any", "bool", "bytes", "callable", "chr", "dict", "dir",
    "enumerate", "Exception", "float", "frozenset", "getattr", "hasattr",
    "hash", "int", "isinstance", "issubclass", "iter", "len", "list", "map",
    "max", "min", "next", "object", "open", "ord", "property", "range", "repr",
    "reversed", "round", "set", "setattr", "slice", "sorted", "staticmethod",
    "classmethod", "str", "sum", "super", "tuple", "type", "ValueError",
    "TypeError", "KeyError", "RuntimeError", "AttributeError", "IndexError",
    "AssertionError", "zip"
  ]);

  function esc(v) {
    if (v === null || v === undefined) return "";
    return String(v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /**
   * Single-pass, zero-dependency Python syntax highlighter.
   * Returns safe HTML with <span class="tok-*"> wrappers.
   */
  function highlightPythonLine(line, state) {
    const st = state || { triple: null };
    let out = "";
    let i = 0;
    const n = line.length;
    let expectDefName = false;

    while (i < n) {
      // Continuation of multi-line triple-quoted string
      if (st.triple) {
        const endIdx = line.indexOf(st.triple, i);
        if (endIdx === -1) {
          out += `<span class="tok-str">${esc(line.slice(i))}</span>`;
          return out;
        }
        out += `<span class="tok-str">${esc(line.slice(i, endIdx + 3))}</span>`;
        i = endIdx + 3;
        st.triple = null;
        continue;
      }

      const ch = line[i];

      // Comment
      if (ch === "#") {
        out += `<span class="tok-com">${esc(line.slice(i))}</span>`;
        break;
      }

      // Decorator at start of indentation
      if (ch === "@" && line.slice(0, i).trim() === "") {
        let j = i + 1;
        while (j < n && /[\w.]/.test(line[j])) j++;
        out += `<span class="tok-dec">${esc(line.slice(i, j))}</span>`;
        i = j;
        continue;
      }

      // String prefixes + quotes
      const strPrefixMatch = line.slice(i).match(/^([rRuUbBfF]{0,2})("""|'''|"|')/);
      if (strPrefixMatch) {
        const prefix = strPrefixMatch[1];
        const quote = strPrefixMatch[2];
        const start = i;
        i += prefix.length + quote.length;
        if (quote.length === 3) {
          const closeIdx = line.indexOf(quote, i);
          if (closeIdx === -1) {
            out += `<span class="tok-str">${esc(line.slice(start))}</span>`;
            st.triple = quote;
            return out;
          }
          i = closeIdx + 3;
          out += `<span class="tok-str">${esc(line.slice(start, i))}</span>`;
          continue;
        } else {
          let closed = false;
          while (i < n) {
            if (line[i] === "\\" && i + 1 < n) {
              i += 2;
              continue;
            }
            if (line[i] === quote) {
              i += 1;
              closed = true;
              break;
            }
            i += 1;
          }
          out += `<span class="tok-str">${esc(line.slice(start, i))}</span>`;
          if (!closed) break;
          continue;
        }
      }

      // Numbers
      if (/[0-9]/.test(ch) && (i === 0 || !/[A-Za-z0-9_]/.test(line[i - 1]))) {
        const numMatch = line.slice(i).match(/^(?:0[xXoObB][0-9a-fA-F_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?)/);
        if (numMatch) {
          out += `<span class="tok-num">${esc(numMatch[0])}</span>`;
          i += numMatch[0].length;
          continue;
        }
      }

      // Identifiers / keywords
      if (/[A-Za-z_]/.test(ch)) {
        let j = i + 1;
        while (j < n && /[A-Za-z0-9_]/.test(line[j])) j++;
        const word = line.slice(i, j);
        if (expectDefName) {
          out += `<span class="tok-fn">${esc(word)}</span>`;
          expectDefName = false;
        } else if (PY_KEYWORDS.has(word)) {
          out += `<span class="tok-kw">${esc(word)}</span>`;
          if (word === "def" || word === "class") expectDefName = true;
        } else if (word === "self" || word === "cls") {
          out += `<span class="tok-self">${esc(word)}</span>`;
        } else if (PY_BUILTINS.has(word)) {
          out += `<span class="tok-bi">${esc(word)}</span>`;
        } else if (j < n && line[j] === "(") {
          out += `<span class="tok-call">${esc(word)}</span>`;
        } else if (/^[A-Z][A-Za-z0-9_]*$/.test(word)) {
          out += `<span class="tok-type">${esc(word)}</span>`;
        } else {
          out += esc(word);
        }
        i = j;
        continue;
      }

      // Operators / punctuation
      if (/[=<>!+\-*/%&|^~:]/.test(ch)) {
        out += `<span class="tok-op">${esc(ch)}</span>`;
        i++;
        continue;
      }

      out += esc(ch);
      i++;
    }
    return out;
  }

  function highlightPythonBlock(code) {
    const state = { triple: null };
    return String(code)
      .replace(/\r\n/g, "\n")
      .split("\n")
      .map((line) => highlightPythonLine(line, state))
      .join("\n");
  }

  /**
   * Parse and render a unified diff with dual line numbers and Python syntax highlighting.
   */
  function renderDiffViewer(diffText, options) {
    const opts = options || {};
    const label = opts.label || "Reference Patch (Unified Diff)";
    const copyId = opts.copyId || "";
    if (!diffText || typeof diffText !== "string") {
      return `<p class="empty-note">Not provided (—).</p>`;
    }

    const lines = diffText.replace(/\r\n/g, "\n").split("\n");
    if (lines.length && lines[lines.length - 1] === "") lines.pop();

    let added = 0;
    let removed = 0;
    const files = [];
    let oldLine = 0;
    let newLine = 0;
    let isPython = true;

    const rows = lines.map((line) => {
      if (line.startsWith("diff --git ")) {
        const m = line.match(/b\/(.+)$/);
        if (m) {
          files.push(m[1]);
          isPython = /\.py$/i.test(m[1]);
        }
        return `<tr class="diff-file"><td class="ln ln-old"></td><td class="ln ln-new"></td><td class="diff-sig"></td><td class="code-cell">${esc(line)}</td></tr>`;
      }
      if (/^(?:index |--- |\+\+\+ |new file|deleted file|old mode|new mode)/.test(line)) {
        return `<tr class="diff-meta"><td class="ln ln-old"></td><td class="ln ln-new"></td><td class="diff-sig"></td><td class="code-cell">${esc(line)}</td></tr>`;
      }
      if (line.startsWith("@@")) {
        const hm = line.match(/^@@\s+-(\d+)(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@(.*)$/);
        if (hm) {
          oldLine = Number(hm[1]);
          newLine = Number(hm[2]);
        }
        const ctx = hm && hm[3] ? `<span class="diff-hunk-ctx">${esc(hm[3])}</span>` : "";
        const range = hm ? `@@ -${hm[1]} +${hm[2]} @@` : line;
        return `<tr class="diff-hunk"><td class="ln ln-old">···</td><td class="ln ln-new">···</td><td class="diff-sig"></td><td class="code-cell">${esc(range)}${ctx}</td></tr>`;
      }
      if (line.startsWith("+")) {
        added++;
        const code = line.slice(1);
        const hi = isPython ? highlightPythonLine(code, { triple: null }) : esc(code);
        const ln = newLine > 0 ? newLine++ : "";
        return `<tr class="diff-add"${ln ? ` data-diff-line="${ln}"` : ""}><td class="ln ln-old"></td><td class="ln ln-new">${ln}</td><td class="diff-sig">+</td><td class="code-cell">${hi}</td></tr>`;
      }
      if (line.startsWith("-")) {
        removed++;
        const code = line.slice(1);
        const hi = isPython ? highlightPythonLine(code, { triple: null }) : esc(code);
        const ln = oldLine > 0 ? oldLine++ : "";
        return `<tr class="diff-del"><td class="ln ln-old">${ln}</td><td class="ln ln-new"></td><td class="diff-sig">-</td><td class="code-cell">${hi}</td></tr>`;
      }
      if (line.startsWith("\\")) {
        return `<tr class="diff-meta"><td class="ln ln-old"></td><td class="ln ln-new"></td><td class="diff-sig"></td><td class="code-cell">${esc(line)}</td></tr>`;
      }
      const code = line.startsWith(" ") ? line.slice(1) : line;
      const hi = isPython ? highlightPythonLine(code, { triple: null }) : esc(code);
      const oln = oldLine > 0 ? oldLine++ : "";
      const nln = newLine > 0 ? newLine++ : "";
      return `<tr class="diff-ctx"${nln ? ` data-diff-line="${nln}"` : ""}><td class="ln ln-old">${oln}</td><td class="ln ln-new">${nln}</td><td class="diff-sig"> </td><td class="code-cell">${hi}</td></tr>`;
    }).join("");

    const fileChips = files.length
      ? files.map((f) => `<span class="code-file-chip">${esc(f)}</span>`).join("")
      : "";

    return `
      <div class="code-box">
        <div class="code-box-head">
          <div class="code-box-title">
            <span>${esc(label)}</span>
            ${fileChips}
          </div>
          <div class="code-box-actions">
            <span class="diff-stat-add">+${added}</span>
            <span class="diff-stat-del">-${removed}</span>
            <span class="code-meta-sep">·</span>
            <span>${lines.length} lines</span>
            ${copyId ? `<button type="button" class="btn-copy" data-copy-key="${esc(copyId)}">Copy</button>` : ""}
          </div>
        </div>
        <div class="code-scroll">
          <table class="code-lines diff-table"><tbody>${rows}</tbody></table>
        </div>
      </div>`;
  }

  /**
   * Render a Python source file with syntax highlighting, line numbers, and optional survivor line highlights.
   */
  function renderPythonViewer(sourceText, options) {
    const opts = options || {};
    const label = opts.label || "Hidden Tests (Python)";
    const copyId = opts.copyId || "";
    const highlightLines = new Set(opts.highlightLines || []);

    if (!sourceText || typeof sourceText !== "string") {
      return `<p class="empty-note">Not provided (—).</p>`;
    }

    const lines = sourceText.replace(/\r\n/g, "\n").split("\n");
    if (lines.length && lines[lines.length - 1] === "") lines.pop();

    const state = { triple: null };
    const testDefs = [];
    const rows = lines.map((line, idx) => {
      const ln = idx + 1;
      const defMatch = line.match(/^def\s+(test_\w+)\s*\(/);
      if (defMatch) testDefs.push({ name: defMatch[1], line: ln });
      const hi = highlightPythonLine(line, state);
      const cls = highlightLines.has(ln) ? "code-line-hi" : "";
      const rowId = defMatch ? ` id="test-line-${ln}"` : "";
      return `<tr class="${cls}"${rowId}><td class="ln">${ln}</td><td class="code-cell">${hi}</td></tr>`;
    }).join("");

    return `
      <div class="code-box">
        <div class="code-box-head">
          <div class="code-box-title">
            <span>${esc(label)}</span>
            ${testDefs.length ? `<span class="code-file-chip">${testDefs.length} test functions</span>` : ""}
          </div>
          <div class="code-box-actions">
            <span>${lines.length} lines</span>
            ${copyId ? `<button type="button" class="btn-copy" data-copy-key="${esc(copyId)}">Copy</button>` : ""}
          </div>
        </div>
        <div class="code-scroll">
          <table class="code-lines"><tbody>${rows}</tbody></table>
        </div>
      </div>`;
  }

  /**
   * Safe Markdown renderer with syntax-highlighted fenced code blocks and R1..Rn requirement badges.
   */
  function renderInlineMd(escaped) {
    const codes = [];
    let s = escaped.replace(/`([^`]+)`/g, (_, c) => {
      const idx = codes.push(`<code>${c}</code>`) - 1;
      return `\u0000C${idx}\u0000`;
    });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, "$1<em>$2</em>");
    // Highlight requirement tags like "R1." at start of sentence/item
    s = s.replace(/^(R\d+)\.\s+/, `<span class="md-req-badge">$1</span> `);
    return s.replace(/\u0000C(\d+)\u0000/g, (_, i) => codes[Number(i)]);
  }

  function renderMarkdown(raw) {
    if (!raw || typeof raw !== "string") return `<p class="empty-note">—</p>`;
    const out = [];
    let inCode = false;
    let codeLang = "";
    let codeBuf = [];
    let listType = null;
    let paraBuf = [];

    const flushPara = () => {
      if (paraBuf.length) {
        out.push(`<p>${renderInlineMd(esc(paraBuf.join(" ")))}</p>`);
        paraBuf = [];
      }
    };
    const flushList = () => {
      if (listType) {
        out.push(`</${listType}>`);
        listType = null;
      }
    };
    const emitCodeBlock = () => {
      const text = codeBuf.join("\n");
      const isPy = !codeLang || /^(py|python|python3)$/i.test(codeLang);
      const rendered = isPy ? highlightPythonBlock(text) : esc(text);
      const langBadge = codeLang ? `<div class="md-code-lang">${esc(codeLang)}</div>` : "";
      out.push(`<div class="md-code-wrap">${langBadge}<pre><code>${rendered}</code></pre></div>`);
      codeBuf = [];
      codeLang = "";
    };

    const lines = raw.replace(/\r\n/g, "\n").split("\n");
    for (let idx = 0; idx < lines.length; idx++) {
      const line = lines[idx];
      if (inCode) {
        if (/^```/.test(line.trim())) {
          emitCodeBlock();
          inCode = false;
        } else {
          codeBuf.push(line);
        }
        continue;
      }
      const trimmed = line.trim();
      const fence = trimmed.match(/^```([\w+-]*)/);
      if (fence) {
        flushPara();
        flushList();
        inCode = true;
        codeLang = fence[1] || "";
        codeBuf = [];
        continue;
      }
      if (!trimmed) {
        flushPara();
        flushList();
        continue;
      }
      const h = line.match(/^(#{1,4})\s+(.*)$/);
      if (h) {
        flushPara();
        flushList();
        out.push(`<h${h[1].length}>${renderInlineMd(esc(h[2]))}</h${h[1].length}>`);
        continue;
      }
      // Handle bare "R1. ..." requirement lines as crisp styled list items even when not prefixed with "- "
      const reqLine = line.match(/^(R\d+\.\s+.*)$/);
      if (reqLine && !paraBuf.length) {
        if (listType !== "ul") {
          flushList();
          listType = "ul";
          out.push(`<ul class="md-req-list">`);
        }
        out.push(`<li>${renderInlineMd(esc(reqLine[1]))}</li>`);
        continue;
      }
      const ul = line.match(/^(\s*)[-*]\s+(.*)$/);
      if (ul) {
        flushPara();
        const isNested = ul[1].length >= 2;
        const isReqItem = !isNested && /^(?:\*\*)?R\d+[.:]/.test(ul[2]);
        if (listType !== "ul") {
          flushList();
          listType = "ul";
          out.push(isReqItem ? `<ul class="md-req-list">` : "<ul>");
        }
        out.push(`<li${isNested ? ' class="md-li-nested"' : ""}>${renderInlineMd(esc(ul[2]))}</li>`);
        continue;
      }
      // Indented continuation line inside an open list item (e.g. R6 multi-line example)
      if (listType && /^\s{2,}\S/.test(line) && out.length && out[out.length - 1].endsWith("</li>")) {
        out[out.length - 1] = out[out.length - 1].slice(0, -5) + `<br>${renderInlineMd(esc(trimmed))}</li>`;
        continue;
      }
      const ol = line.match(/^\s*\d+\.\s+(.*)$/);
      if (ol) {
        flushPara();
        if (listType !== "ol") {
          flushList();
          listType = "ol";
          out.push("<ol>");
        }
        out.push(`<li>${renderInlineMd(esc(ol[1]))}</li>`);
        continue;
      }
      const bq = line.match(/^>\s?(.*)$/);
      if (bq) {
        flushPara();
        flushList();
        out.push(`<blockquote>${renderInlineMd(esc(bq[1]))}</blockquote>`);
        continue;
      }
      if (/^---+$/.test(trimmed)) {
        flushPara();
        flushList();
        out.push("<hr>");
        continue;
      }
      flushList();
      paraBuf.push(trimmed);
    }

    if (inCode) emitCodeBlock();
    flushPara();
    flushList();
    return out.join("\n");
  }

  global.TaskMintSyntax = {
    esc,
    highlightPythonLine,
    highlightPythonBlock,
    renderDiffViewer,
    renderPythonViewer,
    renderMarkdown,
  };
})(window);
