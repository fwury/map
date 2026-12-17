// The encyclopedia sidebar: a floating panel on the right with a searchable list
// of articles and an article view, a back stack, a fullscreen reading mode over
// the darkened map, and a collapsed state that leaves a small tab on the edge.
import { SECTIONS, fmtLL, type Article, type Wiki } from "./data";
import { POI, drawGlyph } from "./labels";
import { TEMPLATE } from "./templates";

type View = { kind: "home" } | { kind: "article"; id: string };

const ICON = {
  back: `<svg viewBox="0 0 20 20"><path d="M12.5 4 6.5 10l6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  expand: `<svg viewBox="0 0 20 20"><path d="M11.5 3.5h5v5M8.5 16.5h-5v-5M16.5 3.5l-5.5 5.5M3.5 16.5 9 11" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  shrink: `<svg viewBox="0 0 20 20"><path d="M16 9h-5V4M4 11h5v5M11 9l5.5-5.5M9 11l-5.5 5.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  hide: `<svg viewBox="0 0 20 20"><path d="M7.5 4l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  show: `<svg viewBox="0 0 20 20"><path d="M12.5 4 6.5 10l6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  search: `<svg viewBox="0 0 20 20"><circle cx="8.5" cy="8.5" r="5.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m13 13 4 4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  book: `<svg viewBox="0 0 20 20"><path d="M3 4.5c2.5-1 5-1 7 .5v11c-2-1.5-4.5-1.5-7-.5zM17 4.5c-2.5-1-5-1-7 .5v11c2-1.5 4.5-1.5 7-.5z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
  pin: `<svg viewBox="0 0 20 20"><path d="M10 18s5.5-5.2 5.5-9.5a5.5 5.5 0 0 0-11 0C4.5 12.8 10 18 10 18z" fill="none" stroke="currentColor" stroke-width="1.7"/><circle cx="10" cy="8.5" r="2" fill="currentColor"/></svg>`,
  edit: `<svg viewBox="0 0 20 20"><path d="M4 16l.8-3.6L13 4.2a1.6 1.6 0 0 1 2.3 0l.5.5a1.6 1.6 0 0 1 0 2.3L7.6 15.2zM11.8 5.4l2.8 2.8" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`,
  plus: `<svg viewBox="0 0 20 20"><path d="M10 4v12M4 10h12" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>`,
  x: `<svg viewBox="0 0 20 20"><path d="m5 5 10 10M15 5 5 15" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
};

const SEC_ICON: Record<string, [string, string]> = {
  world: ["#5e7cf0", "star"], continents: ["#8a7d6a", "dot"], oceans: ["#2f6fd6", "rapids"], lakes: ["#3a8fe0", "drop"],
  rivers: ["#2f86e8", "fork"], mountains: ["#9a7b55", "peak"], volcanoes: ["#d9532b", "volcano"], wonders: ["#c9a23f", "star"], magical: ["#a061e8", "star"], shaped: ["#6aa84f", "fork"], highlands: ["#a68a5f", "peak"], regions: ["#5f9e4a", "palm"],
  ice: ["#7fb3d6", "dot"], islands: ["#3aa59b", "dot"], poi: ["#e0703a", "star"], other: ["#888", "dot"],
  settlements: ["#56606e", "city"], sites: ["#b0862e", "temple"], routes: ["#e2bf85", "dot"], people: ["#5e7cf0", "dot"],
  lore: ["#c08a5a", "dot"],
};

export interface SidebarHooks {
  flyTo(a: Article): void;
  select(id: string | null): void;
  edit(a: Article): void;
  newArticle(): void;
}

export class Sidebar {
  el: HTMLElement;
  private body: HTMLElement;
  private headTitle: HTMLElement;
  private backBtn: HTMLButtonElement;
  private fullBtn: HTMLButtonElement;
  private tab: HTMLButtonElement;
  private scrim: HTMLElement;
  private stack: View[] = [{ kind: "home" }];
  private query = "";
  private openSections = new Set<string>();
  state: "open" | "collapsed" | "full" = "open";

  constructor(private wiki: Wiki, private hooks: SidebarHooks) {
    this.scrim = document.createElement("div");
    this.scrim.id = "wiki-scrim";
    this.scrim.addEventListener("click", () => this.setFull(false));
    document.body.appendChild(this.scrim);

    this.el = document.createElement("aside");
    this.el.id = "wiki";
    this.el.className = "panel";
    this.el.innerHTML = `
      <header class="wiki-head">
        <button class="icon back" title="Back" hidden>${ICON.back}</button>
        <div class="crumb"></div>
        <button class="icon full" title="Open full page">${ICON.expand}</button>
        <button class="icon hide" title="Hide the encyclopedia">${ICON.hide}</button>
      </header>
      <div class="wiki-body"></div>`;
    document.body.appendChild(this.el);
    this.body = this.el.querySelector(".wiki-body")!;
    this.headTitle = this.el.querySelector(".crumb")!;
    this.backBtn = this.el.querySelector(".back")!;
    this.fullBtn = this.el.querySelector(".full")!;
    this.backBtn.addEventListener("click", () => this.back());
    this.fullBtn.addEventListener("click", () => this.setFull(this.state !== "full"));
    this.el.querySelector(".hide")!.addEventListener("click", () => this.collapse(true));

    this.tab = document.createElement("button");
    this.tab.id = "wiki-tab";
    this.tab.title = "Show the encyclopedia";
    this.tab.innerHTML = `${ICON.show}<span>${ICON.book}</span>`;
    this.tab.addEventListener("click", () => this.collapse(false));
    document.body.appendChild(this.tab);

    this.body.addEventListener("click", (e) => {
      const a = (e.target as HTMLElement).closest<HTMLElement>("[data-wiki]");
      if (a) { e.preventDefault(); this.open(a.dataset.wiki!); }
    });
    window.addEventListener("keydown", (e) => {
      const typing = (e.target as HTMLElement)?.matches?.("input, textarea");
      if (e.key === "Escape") {
        if (this.state === "full") this.setFull(false);
        else if (typing) (e.target as HTMLElement).blur();
      } else if (e.key === "/" && !typing) {
        e.preventDefault();
        this.home();
        this.collapse(false);
        this.body.querySelector<HTMLInputElement>("input.search")?.focus();
      }
    });
    window.addEventListener("popstate", () => this.fromHash());
    const prev = wiki.onChange;
    wiki.onChange = () => { prev(); this.render(0); };
    document.documentElement.style.setProperty("--wiki-w", "380px");
    this.render(0);
    this.fromHash();
  }

  private fromHash() {
    const m = /^#\/a\/(.+)$/.exec(location.hash);
    if (m) {
      const id = decodeURIComponent(m[1]);
      if (this.current().kind !== "article" || (this.current() as any).id !== id) this.open(id, { fromHash: true });
    } else if (this.current().kind !== "home") {
      this.stack = [{ kind: "home" }];
      this.render(-1);
      this.hooks.select(null);
    }
  }

  current() { return this.stack[this.stack.length - 1]; }

  /** Open an article (by article or feature id). */
  open(id: string, o: { fly?: boolean; fromHash?: boolean } = {}) {
    const a = this.wiki.get(id) ?? this.wiki.forFeature(id);
    if (!a) return;
    const cur = this.current();
    if (cur.kind === "article" && cur.id === a.id) return;
    this.stack.push({ kind: "article", id: a.id });
    if (!o.fromHash) history.pushState(null, "", `#/a/${encodeURIComponent(a.id)}`);
    if (this.state === "collapsed") this.collapse(false);
    this.render(1);
    this.hooks.select(a.feature?.id ?? null);
    if (o.fly && a.feature) this.hooks.flyTo(a);
  }

  home() {
    if (this.current().kind === "home") return;
    this.stack.push({ kind: "home" });
    history.pushState(null, "", location.pathname + location.search);
    this.render(-1);
    this.hooks.select(null);
  }

  back() {
    if (this.stack.length <= 1) return;
    this.stack.pop();
    const cur = this.current();
    history.replaceState(null, "", cur.kind === "article" ? `#/a/${encodeURIComponent(cur.id)}` : location.pathname + location.search);
    this.render(-1);
    this.hooks.select(cur.kind === "article" ? (this.wiki.get(cur.id)?.feature?.id ?? null) : null);
  }

  collapse(on: boolean) {
    if (on && this.state === "full") this.setFull(false);
    this.state = on ? "collapsed" : "open";
    this.el.classList.toggle("collapsed", on);
    this.tab.classList.toggle("shown", on);
    document.documentElement.style.setProperty("--wiki-w", on ? "0px" : "380px");
  }

  setFull(on: boolean) {
    if (on === (this.state === "full")) return;
    // FLIP: animate from the panel's current box to the new one
    const before = this.el.getBoundingClientRect();
    this.state = on ? "full" : "open";
    this.el.classList.toggle("full", on);
    this.scrim.classList.toggle("shown", on);
    this.fullBtn.innerHTML = on ? ICON.shrink : ICON.expand;
    this.fullBtn.title = on ? "Back to the sidebar" : "Open full page";
    const after = this.el.getBoundingClientRect();
    const dx = before.left - after.left, dy = before.top - after.top;
    const sx = before.width / after.width, sy = before.height / after.height;
    this.el.animate([
      { transformOrigin: "top left", transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})` },
      { transformOrigin: "top left", transform: "none" },
    ], { duration: 320, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
  }

  /** dir: 1 forward (slide in from the right), -1 back, 0 none */
  private render(dir: number) {
    const v = this.current();
    this.backBtn.hidden = this.stack.length <= 1 && v.kind === "home";
    const page = document.createElement("div");
    page.className = "page";
    if (v.kind === "home") {
      this.headTitle.innerHTML = `<span class="brand">${ICON.book} Encyclopedia</span>`;
      this.renderHome(page);
    } else {
      const a = this.wiki.get(v.id)!;
      this.headTitle.textContent = this.wiki.view(a).title;
      this.renderArticle(page, a);
    }
    const old = this.body.firstElementChild as HTMLElement | null;
    this.body.appendChild(page);
    if (old) {
      if (dir === 0) old.remove();
      else {
        old.classList.add("leaving");
        old.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: `translateX(${-dir * 24}px)` }],
          { duration: 180, easing: "ease-in" }).onfinish = () => old.remove();
        page.animate([{ opacity: 0, transform: `translateX(${dir * 28}px)` }, { opacity: 1, transform: "none" }],
          { duration: 260, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
      }
    }
    this.body.scrollTop = 0;
  }

  private renderHome(page: HTMLElement) {
    page.innerHTML = `
      <div class="home-top"><button class="new-article" title="Start an article about anything: a people, a realm, a power, a story…">${ICON.plus}<span>New article</span></button></div>
      <label class="searchbox">${ICON.search}<input class="search" type="search" placeholder="Search the world" value="${esc(this.query)}" spellcheck="false"/>
        <kbd>/</kbd></label>
      <div class="results"></div>`;
    const input = page.querySelector<HTMLInputElement>("input")!;
    page.querySelector(".new-article")!.addEventListener("click", () => this.hooks.newArticle());
    const results = page.querySelector<HTMLElement>(".results")!;
    const fill = () => {
      this.query = input.value;
      results.innerHTML = "";
      if (this.query.trim()) {
        const hits = this.wiki.search(this.query);
        results.innerHTML = hits.length ? `<div class="count">${hits.length === 80 ? "80+" : hits.length} results</div>` : `<div class="empty">Nothing found for “${esc(this.query)}”.</div>`;
        const ul = document.createElement("ul");
        ul.className = "list";
        for (const a of hits) ul.appendChild(this.row(a));
        results.appendChild(ul);
        return;
      }
      const bySec = this.wiki.bySection();
      for (const [key, title] of SECTIONS) {
        const list = bySec.get(key);
        if (!list?.length) continue;
        const sec = document.createElement("section");
        sec.className = "sec";
        const open = this.openSections.has(key);
        const n = key === "world" ? list.length : open ? list.length : Math.min(list.length, 5);
        sec.innerHTML = `<h3><span class="sec-ico"></span>${title}<span class="n">${list.length}</span></h3>`;
        sec.querySelector(".sec-ico")!.appendChild(iconCanvas(...(SEC_ICON[key] ?? SEC_ICON.other), 9));
        const ul = document.createElement("ul");
        ul.className = "list";
        for (const a of list.slice(0, n)) ul.appendChild(this.row(a));
        sec.appendChild(ul);
        if (list.length > 5 && key !== "world") {
          const more = document.createElement("button");
          more.className = "more";
          more.textContent = open ? "Show fewer" : `Show all ${list.length}`;
          more.addEventListener("click", () => {
            if (open) this.openSections.delete(key); else this.openSections.add(key);
            fill();
          });
          sec.appendChild(more);
        }
        results.appendChild(sec);
      }
    };
    input.addEventListener("input", fill);
    fill();
  }

  private row(a: Article): HTMLLIElement {
    const li = document.createElement("li");
    li.innerHTML = `<span class="ico"></span><span class="t"><b></b><small></small></span>`;
    const tpl = a.template ? TEMPLATE.get(a.template) : undefined;
    const [col, g] = a.feature ? (POI[a.feature.kind] ?? SEC_ICON[a.section] ?? SEC_ICON.other)
      : tpl ? tpl.icon : (SEC_ICON[a.section] ?? SEC_ICON.world);
    li.querySelector(".ico")!.appendChild(iconCanvas(col, g, 11));
    li.querySelector("b")!.textContent = this.wiki.view(a).title;
    if (this.wiki.localEdit(a.id)) li.insertAdjacentHTML("beforeend", `<span class="tag edited">edited</span>`);
    li.querySelector("small")!.textContent = this.wiki.where(a);
    if (this.wiki.editing && a.feature && !a.named) li.insertAdjacentHTML("beforeend", `<span class="tag">unnamed</span>`);
    li.addEventListener("click", () => this.open(a.id, { fly: true }));
    li.addEventListener("mouseenter", () => a.feature && this.hooks.select(a.feature.id));
    li.addEventListener("mouseleave", () => {
      const cur = this.current();
      this.hooks.select(cur.kind === "article" ? (this.wiki.get(cur.id)?.feature?.id ?? null) : null);
    });
    return li;
  }

  private renderArticle(page: HTMLElement, a: Article) {
    const f = a.feature;
    const v = this.wiki.view(a);
    const facts = f ? Object.entries(f.facts).filter(([k]) => k !== "Location") : [];
    page.innerHTML = `
      <article class="article">
        ${v.image ? `<figure class="hero"><img src="${v.image}" alt="" loading="lazy"/></figure>` : ""}
        <div class="kicker"></div>
        <h1></h1>
        <div class="sub"></div>
        <div class="actions">
          ${f ? `<button class="act show">${ICON.pin}<span>Show on map</span></button>` : ""}
          <button class="act edit${a.draft ? " draft" : ""}">${ICON.edit}<span>${a.draft ? "Write & publish" : a.auto ? "Write article" : a.feature && !a.named ? "Name & edit" : "Edit"}</span></button>
          ${this.wiki.editing && a.file && a.feature ? `<button class="act trash">${ICON.x}<span>Trash</span></button>` : ""}
          ${a.draft ? `<button class="act trash discard">${ICON.x}<span>Discard</span></button>` : ""}
        </div>
        ${a.draft ? `<div class="draft-help"><b>Draft.</b> This entry is only in this browser so far. <b>Write &amp; publish</b> opens it
          in the editor; when it's ready, <b>Publish</b> hands the file to GitHub to commit.
          It appears for everyone after the site rebuilds, and the draft here then goes away by itself.</div>` : ""}
        ${v.edited ? `<div class="draft-help edited-help"><b>Edited in this browser.</b> You're seeing your unpublished version.
          <a href="#" class="go-edit">Continue editing</a> and use <b>Publish</b> to put it in the encyclopedia.</div>` : ""}
        <div class="trash-help" hidden>
          To hide this place, move its file into <b>encyclopedia/trash/</b> (it can be moved back any time).
          Run this in <b>pipeline/</b>, or ask Claude:<br/>
          <code>python -m worldgen.encyclopedia trash ${a.id}</code><br/>
          On GitHub: <b>Edit</b>, then in the file name box put <b>trash/</b> right after <b>encyclopedia/</b>.
        </div>
        ${facts.length ? `<dl class="facts"></dl>` : ""}
        <div class="md"></div>
        <div class="related"></div>
        <footer class="src"></footer>
      </article>`;
    page.querySelector(".kicker")!.textContent = v.type;
    page.querySelector("h1")!.textContent = v.title;
    page.querySelector(".sub")!.textContent = f ? fmtLL(f.anchor[1], f.anchor[0]) : "";
    const img = page.querySelector<HTMLImageElement>(".hero img");
    img?.addEventListener("error", () => img.closest("figure")?.remove());
    const edit = page.querySelector<HTMLButtonElement>(".edit")!;
    edit.title = "Open the editor";
    edit.addEventListener("click", () => this.hooks.edit(a));
    page.querySelector(".go-edit")?.addEventListener("click", (e) => { e.preventDefault(); this.hooks.edit(a); });
    page.querySelector(".show")?.addEventListener("click", () => this.hooks.flyTo(a));
    page.querySelector(".discard")?.addEventListener("click", () => {
      if (!confirm(`Discard the draft “${a.title}”?`)) return;
      this.home();
      this.wiki.discardDraft(a.id);
    });
    page.querySelector(".trash:not(.discard)")?.addEventListener("click", () => {
      const h = page.querySelector<HTMLElement>(".trash-help")!;
      h.hidden = !h.hidden;
    });
    const dl = page.querySelector(".facts");
    if (dl) {
      for (const [k, v] of facts) {
        const dt = document.createElement("dt"); dt.textContent = k;
        const dd = document.createElement("dd");
        const t = this.wiki.get(v) ?? this.wiki.forFeature(v);
        if (t) dd.innerHTML = `<a href="#/a/${encodeURIComponent(t.id)}" data-wiki="${t.id}">${esc(this.wiki.view(t).title)}</a>`;
        else dd.textContent = v;
        dl.append(dt, dd);
      }
    }
    page.querySelector(".md")!.innerHTML = this.wiki.html(a);
    if (a.auto) page.querySelector(".md")!.insertAdjacentHTML("beforeend",
      `<p class="note">This entry is written from the map data. Use <b>Write article</b> to start a page for it in the encyclopedia.</p>`);
    const rel = page.querySelector<HTMLElement>(".related")!;
    const groups: [string, Article[]][] = [];
    if (f) {
      const kids = (this.wiki.children.get(f.id) ?? []).map((g) => this.wiki.forFeature(g.id)).filter(Boolean) as Article[];
      if (kids.length) groups.push([f.kind === "mountains" ? "Summits" : "Parts", kids]);
      const near = this.wiki.nearby(a);
      if (near.length) groups.push(["Nearby", near]);
    }
    for (const [title, list] of groups) {
      const h = document.createElement("h3"); h.textContent = title;
      const ul = document.createElement("ul"); ul.className = "list compact";
      for (const b of list) ul.appendChild(this.row(b));
      rel.append(h, ul);
    }
    page.querySelector(".src")!.textContent = a.file ? a.file : a.draft ? "Draft in this browser" : "Not yet in the encyclopedia folder";
    if (a.file) page.querySelector(".src")!.insertAdjacentHTML("beforeend",
      ` · <a href="${this.wiki.githubUrl(a).url}" target="_blank" rel="noopener">on GitHub</a>`);
  }
}

function esc(s: string) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]!));
}

export function iconCanvas(col: string, glyph: string, r: number): HTMLCanvasElement {
  const dpr = window.devicePixelRatio || 1;
  const c = document.createElement("canvas");
  const s = r * 2 + 2;
  c.width = s * dpr; c.height = s * dpr;
  c.style.width = s + "px"; c.style.height = s + "px";
  const ctx = c.getContext("2d")!;
  ctx.scale(dpr, dpr);
  ctx.beginPath();
  ctx.arc(s / 2, s / 2, r, 0, Math.PI * 2);
  ctx.fillStyle = col;
  ctx.fill();
  drawGlyph(ctx, glyph, s / 2, s / 2, r * 0.6);
  return c;
}
