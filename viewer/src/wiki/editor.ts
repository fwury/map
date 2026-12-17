// The article editor: Markdown with a toolbar and shortcuts, a live preview, [[links]]
// to other articles (type "[[" for suggestions), and the front-matter fields.
// The site can't write to the repository, so work is kept in this browser and
// "Publish" copies the finished file and opens it on GitHub, where only people with
// access to the repository can commit it.
import { SECTIONS, frontMatter, type Article, type Wiki } from "./data";
import { TEMPLATE } from "./templates";

// front-matter keys the editor keeps as they are, without showing them
const HIDDEN = new Set(["id", "feature", "template", "lat", "lon", "path", "stops"]);
const OWN = new Set(["title", "type", "section", "image", "aliases"]);

const TOOLS: [string, string, string][] = [
  // [action, label (html), title]
  ["h2", "H2", "Heading (section)"],
  ["h3", "H3", "Subheading"],
  ["|", "", ""],
  ["b", "<b>B</b>", "Bold (Ctrl/⌘ B)"],
  ["i", "<i>I</i>", "Italic (Ctrl/⌘ I)"],
  ["s", "<s>S</s>", "Strikethrough"],
  ["|", "", ""],
  ["wiki", "[[ ]]", "Link to an article (Ctrl/⌘ K, or type [[)"],
  ["url", "Link", "Link to a web page"],
  ["img", "Image", "Image (files go in encyclopedia/images/)"],
  ["|", "", ""],
  ["ul", "• List", "Bulleted list"],
  ["ol", "1. List", "Numbered list"],
  ["quote", "❝", "Quote"],
  ["code", "&lt;/&gt;", "Code"],
  ["table", "Table", "Table"],
  ["hr", "—", "Divider"],
];

export class Editor {
  private el: HTMLElement;
  private ta!: HTMLTextAreaElement;
  private prev!: HTMLElement;
  private fields!: HTMLElement;
  private pop!: HTMLElement;
  private status!: HTMLElement;
  private sheet!: HTMLElement;
  private a: Article | null = null;
  private fm: Record<string, string> = {};
  private inputs = new Map<string, HTMLInputElement | HTMLSelectElement>();
  private timer = 0;
  private hits: Article[] = [];
  private hit = 0;
  onClose: () => void = () => {};

  constructor(private wiki: Wiki) {
    this.el = document.createElement("div");
    this.el.id = "editor";
    this.el.hidden = true;
    this.el.innerHTML = `
      <div class="ed-win">
        <header class="ed-head">
          <div class="ed-title"><small>Editing</small><b></b></div>
          <div class="seg ed-mode" role="group">
            <button data-m="write">Write</button><button data-m="split" class="active">Split</button><button data-m="preview">Preview</button>
          </div>
          <span class="ed-status muted"></span>
          <button class="ed-discard" title="Throw away this browser's changes">Discard changes</button>
          <button class="ed-close">Close</button>
          <button class="primary ed-publish">Publish…</button>
        </header>
        <div class="ed-fields"></div>
        <div class="ed-tools"></div>
        <div class="ed-main split">
          <div class="ed-src"><textarea spellcheck="true" placeholder="Write in Markdown…  ## for a section, **bold**, *italic*, [[ to link an article"></textarea></div>
          <div class="ed-prev article"><div class="md"></div></div>
        </div>
        <footer class="ed-foot muted"><span class="ed-path"></span><span class="ed-count"></span></footer>
        <div class="ed-pop" hidden></div>
        <div class="ed-sheet" hidden></div>
      </div>`;
    document.body.appendChild(this.el);
    const q = <T extends HTMLElement>(s: string) => this.el.querySelector<T>(s)!;
    this.ta = q("textarea");
    this.prev = q(".ed-prev .md");
    this.fields = q(".ed-fields");
    this.pop = q(".ed-pop");
    this.status = q(".ed-status");
    this.sheet = q(".ed-sheet");
    const tools = q(".ed-tools");
    for (const [act, label, title] of TOOLS) {
      if (act === "|") { tools.insertAdjacentHTML("beforeend", `<i class="sep"></i>`); continue; }
      const b = document.createElement("button");
      b.type = "button"; b.innerHTML = label; b.title = title; b.dataset.act = act;
      b.addEventListener("mousedown", (e) => e.preventDefault());       // keep the selection
      b.addEventListener("click", () => this.tool(act));
      tools.appendChild(b);
    }
    q(".ed-mode").addEventListener("click", (e) => {
      const b = (e.target as HTMLElement).closest<HTMLButtonElement>("button");
      if (!b) return;
      this.el.querySelectorAll(".ed-mode button").forEach((x) => x.classList.toggle("active", x === b));
      q(".ed-main").className = `ed-main ${b.dataset.m}`;
      if (b.dataset.m !== "write") this.render();
    });
    q(".ed-close").addEventListener("click", () => this.close());
    q(".ed-discard").addEventListener("click", () => {
      if (!this.a || !confirm("Throw away the changes made in this browser and go back to the published version?")) return;
      this.wiki.dropEdit(this.a.id);
      this.load(this.a);
    });
    q(".ed-publish").addEventListener("click", () => this.publish());
    this.ta.addEventListener("input", () => { this.changed(); this.suggest(); });
    this.ta.addEventListener("keydown", (e) => this.keys(e));
    this.ta.addEventListener("click", () => this.suggest());
    this.ta.addEventListener("blur", () => setTimeout(() => (this.pop.hidden = true), 150));
    // keep the preview roughly in step with the text
    this.ta.addEventListener("scroll", () => {
      const r = this.ta.scrollTop / Math.max(1, this.ta.scrollHeight - this.ta.clientHeight);
      const p = this.prev.parentElement!;
      p.scrollTop = r * (p.scrollHeight - p.clientHeight);
    });
    window.addEventListener("keydown", (e) => {
      if (this.el.hidden) return;
      if (e.key === "Escape") {
        if (!this.pop.hidden) this.pop.hidden = true;
        else if (!this.sheet.hidden) this.sheet.hidden = true;
        else this.close();
        e.preventDefault();
        e.stopPropagation();
      }
    }, true);
  }

  get isOpen() { return !this.el.hidden; }

  open(a: Article) {
    this.el.hidden = false;
    document.body.classList.add("editing-article");
    this.load(a);
    this.ta.focus();
  }

  close() {
    this.flush();
    this.el.hidden = true;
    this.sheet.hidden = true;
    this.pop.hidden = true;
    document.body.classList.remove("editing-article");
    this.onClose();
  }

  // ---- the file ----------------------------------------------------------
  private load(a: Article) {
    this.a = a;
    const text = this.wiki.localEdit(a.id)?.text ?? this.wiki.sourceOf(a);
    const [fm, body] = frontMatter(text);
    this.fm = fm;
    this.ta.value = body.replace(/^\n+/, "");
    this.el.querySelector(".ed-path")!.textContent = this.wiki.target(a).path + (this.wiki.target(a).isNew ? " (new file)" : "");
    this.buildFields(a);
    this.render();
    this.setStatus();
  }

  private buildFields(a: Article) {
    this.inputs.clear();
    this.fields.innerHTML = "";
    const t = TEMPLATE.get(this.fm.template || a.template || "");
    const add = (key: string, label: string, el: HTMLInputElement | HTMLSelectElement, wide = false) => {
      const w = document.createElement("label");
      w.className = wide ? "wide" : "";
      w.innerHTML = `<span>${label}</span>`;
      w.appendChild(el);
      el.addEventListener("input", () => this.changed());
      this.inputs.set(key, el);
      this.fields.appendChild(w);
    };
    const text = (key: string, ph = "") => {
      const i = document.createElement("input");
      i.type = "text"; i.value = this.fm[key] ?? ""; i.placeholder = ph; i.spellcheck = false;
      return i;
    };
    add("title", "Title", text("title", a.title), true);
    add("type", "Type", text("type", "e.g. City, Realm, Power"));
    if (!a.feature) {
      const s = document.createElement("select");
      const cur = this.fm.section || t?.section || a.section;
      for (const [k, name] of SECTIONS) {
        if (k === "world" || k === "poi") continue;
        s.add(new Option(name, k, false, k === cur));
      }
      add("section", "Section", s);
    }
    for (const [k, label] of t?.fields ?? []) add(k, label, text(k));
    for (const k of Object.keys(this.fm))
      if (!HIDDEN.has(k) && !OWN.has(k) && !this.inputs.has(k)) add(k, k.replace(/-/g, " "), text(k));
    add("image", "Image", text("image", "images/… or a link"));
    add("aliases", "Also called", text("aliases", "other names, comma-separated"));
  }

  /** The whole file: the front matter in its original order, then the text. */
  private file(): string {
    const fm = { ...this.fm };
    for (const [k, el] of this.inputs) {
      const v = el.value.trim();
      if (v || k in this.fm || (this.a?.template && TEMPLATE.get(this.a.template)?.fields.some(([f]) => f === k))) fm[k] = v;
    }
    if (!fm.id && this.a) fm.id = this.a.id;
    if (fm.section && this.a && !this.a.feature && fm.section === TEMPLATE.get(fm.template || "")?.section) delete fm.section;
    for (const k of ["image", "aliases", "section"]) if (!fm[k]) delete fm[k];
    const order = ["id", "title", "type", ...Object.keys(this.fm), ...Object.keys(fm)];
    const seen = new Set<string>();
    const lines = ["---"];
    for (const k of order) {
      if (seen.has(k) || !(k in fm)) continue;
      seen.add(k);
      lines.push(fm[k] ? `${k}: ${fm[k]}` : `${k}:`);
    }
    lines.push("---", "");
    return lines.join("\n") + this.ta.value.replace(/\s+$/, "") + "\n";
  }

  private changed() {
    clearTimeout(this.timer);
    this.status.textContent = "Editing…";
    this.timer = window.setTimeout(() => { this.flush(); this.render(); }, 350);
  }

  private flush() {
    clearTimeout(this.timer);
    if (!this.a) return;
    this.wiki.saveEdit(this.a.id, this.file());
    this.setStatus();
  }

  private setStatus() {
    if (!this.a) return;
    const e = this.wiki.localEdit(this.a.id);
    this.status.textContent = e ? `Saved in this browser · not published` : "No changes";
    this.el.querySelector<HTMLButtonElement>(".ed-discard")!.disabled = !e;
    const title = (this.inputs.get("title")?.value || this.a.title).trim();
    this.el.querySelector(".ed-title b")!.textContent = title;
    const words = this.ta.value.trim().split(/\s+/).filter(Boolean).length;
    this.el.querySelector(".ed-count")!.textContent = `${words.toLocaleString()} words`;
  }

  private render() {
    const title = this.inputs.get("title")?.value || this.a?.title || "";
    const type = this.inputs.get("type")?.value || "";
    this.prev.innerHTML = `<div class="kicker"></div><h1></h1>` + this.wiki.htmlOf(this.ta.value);
    this.prev.querySelector(".kicker")!.textContent = type;
    this.prev.querySelector("h1")!.textContent = title;
  }

  // ---- toolbar and shortcuts ---------------------------------------------
  private wrap(before: string, after = before, ph = "text") {
    const { selectionStart: s, selectionEnd: e, value: v } = this.ta;
    const sel = v.slice(s, e) || ph;
    this.replace(s, e, before + sel + after, s + before.length, s + before.length + sel.length);
  }

  /** Prefix every line of the selection (lists, quotes, headings). */
  private lines(prefix: (i: number) => string, strip = /^(#{1,6} |> |[-*+] |\d+\. )/) {
    const { selectionStart: s, selectionEnd: e, value: v } = this.ta;
    const a = v.lastIndexOf("\n", s - 1) + 1;
    let b = v.indexOf("\n", e);
    if (b < 0) b = v.length;
    const out = v.slice(a, b).split("\n").map((l, i) => prefix(i) + l.replace(strip, "")).join("\n");
    this.replace(a, b, out, a + out.length, a + out.length);
  }

  private block(text: string) {
    const { selectionStart: s, selectionEnd: e, value: v } = this.ta;
    const pre = s > 0 && v[s - 1] !== "\n" ? "\n\n" : s > 1 && v[s - 2] !== "\n" ? "\n" : "";
    this.replace(s, e, pre + text + "\n", s + pre.length + text.length + 1, s + pre.length + text.length + 1);
  }

  private replace(a: number, b: number, text: string, c0: number, c1: number) {
    this.ta.focus();
    this.ta.setSelectionRange(a, b);
    // execCommand keeps the browser's undo history; fall back to setRangeText
    if (!document.execCommand("insertText", false, text)) this.ta.setRangeText(text, a, b, "end");
    this.ta.setSelectionRange(c0, c1);
    this.changed();
  }

  private tool(act: string) {
    switch (act) {
      case "h2": return this.lines(() => "## ");
      case "h3": return this.lines(() => "### ");
      case "b": return this.wrap("**");
      case "i": return this.wrap("*");
      case "s": return this.wrap("~~");
      case "url": return this.wrap("[", "](https://)", "link text");
      case "img": return this.block("![caption](images/picture.jpg)");
      case "ul": return this.lines(() => "- ");
      case "ol": return this.lines((i) => `${i + 1}. `);
      case "quote": return this.lines(() => "> ");
      case "code": {
        const v = this.ta.value.slice(this.ta.selectionStart, this.ta.selectionEnd);
        return v.includes("\n") ? this.wrap("```\n", "\n```", "code") : this.wrap("`", "`", "code");
      }
      case "table": return this.block("| Column | Column |\n| --- | --- |\n| … | … |");
      case "hr": return this.block("---");
      case "wiki": {
        const { selectionStart: s, selectionEnd: e, value: v } = this.ta;
        this.replace(s, e, "[[" + v.slice(s, e), s + 2 + (e - s), s + 2 + (e - s));
        this.suggest(true);
      }
    }
  }

  private keys(e: KeyboardEvent) {
    if (!this.pop.hidden) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        this.hit = (this.hit + (e.key === "ArrowDown" ? 1 : this.hits.length - 1)) % this.hits.length;
        this.drawPop();
        e.preventDefault();
        return;
      }
      if ((e.key === "Enter" || e.key === "Tab") && this.hits.length) {
        this.pick(this.hits[this.hit]);
        e.preventDefault();
        return;
      }
    }
    const mod = e.metaKey || e.ctrlKey;
    if (mod && !e.shiftKey && !e.altKey) {
      const k = e.key.toLowerCase();
      if (k === "b" || k === "i" || k === "k") { e.preventDefault(); this.tool(k === "k" ? "wiki" : k); return; }
      if (k === "s") { e.preventDefault(); this.flush(); return; }
    }
    // continue lists on Enter
    if (e.key === "Enter" && !e.shiftKey && !mod) {
      const { selectionStart: s, value: v } = this.ta;
      const ls = v.lastIndexOf("\n", s - 1) + 1;
      const line = v.slice(ls, s);
      const m = /^(\s*)([-*+] |(\d+)\. |> )/.exec(line);
      if (m) {
        e.preventDefault();
        if (line.trim() === m[2].trim()) { this.replace(ls, s, "", ls, ls); return; }   // empty item ends the list
        const next = m[3] ? `${+m[3] + 1}. ` : m[2];
        this.replace(s, s, "\n" + m[1] + next, s + 1 + m[1].length + next.length, s + 1 + m[1].length + next.length);
      }
    }
  }

  // ---- [[ suggestions ----------------------------------------------------
  /** The "[[query" being typed before the caret, if any. */
  private linkQuery(): { start: number; q: string } | null {
    const s = this.ta.selectionStart;
    if (s !== this.ta.selectionEnd) return null;
    const before = this.ta.value.slice(Math.max(0, s - 80), s);
    const m = /\[\[([^\[\]\n|]*)$/.exec(before);
    return m ? { start: s - m[1].length, q: m[1] } : null;
  }

  private suggest(force = false) {
    const lq = this.linkQuery();
    if (!lq) { this.pop.hidden = true; return; }
    const q = lq.q.trim();
    this.hits = q ? this.wiki.search(q, 8) : this.recent();
    if (!this.hits.length && !force && !q) { this.pop.hidden = true; return; }
    this.hit = 0;
    this.drawPop();
    const c = caretXY(this.ta, lq.start);
    const box = this.ta.getBoundingClientRect(), win = this.el.querySelector(".ed-win")!.getBoundingClientRect();
    this.pop.style.left = `${Math.min(box.left - win.left + c.x, win.width - 300)}px`;
    this.pop.style.top = `${box.top - win.top + c.y + 22}px`;
    this.pop.hidden = false;
  }

  private recent(): Article[] {
    const out: Article[] = [];
    for (const list of this.wiki.bySection().values()) out.push(...list.slice(0, 2));
    return out.slice(0, 8);
  }

  private drawPop() {
    this.pop.innerHTML = this.hits.length ? "" : `<div class="none">No article by that name yet. Close with ]] to link it anyway.</div>`;
    this.hits.forEach((a, i) => {
      const r = document.createElement("div");
      r.className = "hit" + (i === this.hit ? " on" : "");
      r.innerHTML = `<b></b><small></small>`;
      r.querySelector("b")!.textContent = this.wiki.view(a).title;
      r.querySelector("small")!.textContent = this.wiki.where(a);
      r.addEventListener("mousedown", (e) => { e.preventDefault(); this.pick(a); });
      this.pop.appendChild(r);
    });
  }

  private pick(a: Article) {
    const lq = this.linkQuery();
    if (!lq) return;
    const s = this.ta.selectionStart;
    const closed = this.ta.value.slice(s, s + 2) === "]]";
    const ins = a.id + (closed ? "" : "]]");
    this.replace(lq.start, s, ins, lq.start + ins.length + (closed ? 2 : 0), lq.start + ins.length + (closed ? 2 : 0));
    this.pop.hidden = true;
  }

  // ---- publishing ----------------------------------------------------------
  private async publish() {
    if (!this.a) return;
    this.flush();
    const a = this.a;
    // links by name become links by id, so they survive a later rename
    const text = this.file().replace(/^(---\n[\s\S]*?\n---\n)?([\s\S]*)$/, (_m, fm = "", body: string) => fm + this.wiki.canonicalLinks(body));
    const { path, isNew } = this.wiki.target(a);
    const gh = this.wiki.githubUrl(a, text);
    let copied = false;
    try { await navigator.clipboard.writeText(text); copied = true; } catch { /* shown below */ }
    const blob = URL.createObjectURL(new Blob([text], { type: "text/markdown" }));
    this.sheet.innerHTML = `
      <h3>Publish to the encyclopedia</h3>
      <p class="muted">The site can't change the repository by itself: changes go in through GitHub, where only people
        with access to the repository can commit them. Your text stays saved in this browser in the meantime.</p>
      <ol>
        <li><b>Copy the article.</b> <button class="copy">${copied ? "Copied ✓" : "Copy Markdown"}</button></li>
        <li><b>Open it on GitHub.</b> <a class="primary btn" href="${gh.url}" target="_blank" rel="noopener">Open ${isNew ? "new file" : "file"} on GitHub ↗</a><br/>
          <span class="muted">${isNew
            ? gh.prefilled ? `GitHub opens <code>${path}</code> already filled in.` : `GitHub opens a new file at <code>${path}</code>: paste the article into it (Ctrl/⌘ V).`
            : `GitHub opens <code>${path}</code>: select everything in its editor (Ctrl/⌘ A) and paste (Ctrl/⌘ V).`}</span></li>
        <li><b>Commit changes</b> on GitHub. The site shows the new version after its next rebuild (about an hour);
          then the copy in this browser goes away by itself.</li>
      </ol>
      <details><summary>Show the Markdown</summary><textarea readonly></textarea></details>
      <menu><a class="btn" download="${path.split("/").pop()}" href="${blob}">Download .md</a><button class="done">Done</button></menu>`;
    this.sheet.querySelector("textarea")!.value = text;
    this.sheet.querySelector(".copy")!.addEventListener("click", async (e) => {
      const b = e.currentTarget as HTMLButtonElement;
      try { await navigator.clipboard.writeText(text); b.textContent = "Copied ✓"; }
      catch { b.textContent = "Copy failed: use Show the Markdown"; }
    });
    this.sheet.querySelector(".done")!.addEventListener("click", () => (this.sheet.hidden = true));
    this.sheet.hidden = false;
  }
}

/** Window-relative caret position inside a textarea (mirror-div method). */
function caretXY(ta: HTMLTextAreaElement, pos: number): { x: number; y: number } {
  const d = document.createElement("div");
  const cs = getComputedStyle(ta);
  for (const p of ["boxSizing", "width", "fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing",
    "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "borderTopWidth", "borderLeftWidth", "tabSize"] as const)
    (d.style as any)[p] = cs[p];
  d.style.position = "absolute"; d.style.visibility = "hidden"; d.style.whiteSpace = "pre-wrap"; d.style.overflowWrap = "break-word";
  d.textContent = ta.value.slice(0, pos);
  const m = document.createElement("span");
  m.textContent = "\u200b";
  d.appendChild(m);
  document.body.appendChild(d);
  const r = { x: m.offsetLeft, y: m.offsetTop - ta.scrollTop };
  d.remove();
  return r;
}
