/* AIvidi demo page: a Claude Code session replay, the demo gallery, the step counter and the copy button. */
(() => {
  "use strict";

  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const data = window.DEMO_DATA || { demos: {} };
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const escapeHtml = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

  // What the user types and what the agent answers. The command output comes from demo-data.js.
  const SCENES = [
    {
      id: "briefing", tab: "Dnevni pregled",
      q: "Daj mi pregled dana za Beograd i ulicu Nemanjinu: vesti, kurs, vreme i da li sutra ima struje.",
      a: "Evo pregleda za Beograd i Nemanjinu:\n\n"
        + "- **Vreme:** sada oko 12 °C, delimično oblačno; vazduh umeren (EAQI 41).\n"
        + "- **Kurs NBS:** 1 EUR = 117,79 RSD, 1 USD = 110,22 RSD, 1 CHF = 127,25 RSD.\n"
        + "- **Struja:** u Nemanjinoj nema planiranih isključenja, danas do +3 dana.\n"
        + "- **Vesti:** tri najnovije vesti; naslovi i linkovi su u izlazu iznad.\n\n"
        + "Linkovi su u izlazu iznad.",
    },
    {
      id: "kurs", tab: "Kurs NBS",
      q: "Koliko je 500 evra u dinarima po srednjem kursu NBS?",
      a: "500 evra je **58 895,60 dinara** po srednjem kursu Narodne banke Srbije za danas "
        + "(1 EUR = 117,7912 RSD). To je referentni kurs; menjačnice primenjuju svoje kupovne i prodajne kurseve.",
    },
    {
      id: "praznici", tab: "Praznici",
      q: "Koji su sledeći neradni dani u Srbiji? Treba mi za planiranje.",
      a: "Sledeći neradni dani su **1. i 2. januar 2027.** (Nova godina, državni praznik) i "
        + "**7. januar 2027.** (Božić, verski praznik). Ako hoćeš, mogu da proverim kako se spajaju sa vikendom "
        + "(`praznici bridges`).",
    },
    {
      id: "wage", tab: "Plate",
      q: "Kolika je plata senior backend developera u Srbiji?",
      a: "Prema HelloWorld.rs, medijana za **senior backend developera** je **2 233 €** mesečno, "
        + "raspon 768–4 257 € (srednja vrednost 2 322 €, uzorak od 36 plata).",
    },
    {
      id: "joberty", tab: "Poslovi",
      q: "Nađi mi remote Python poslove u Srbiji.",
      a: "Na Joberty-ju trenutno ima **jedan** takav oglas: **Senior Data Engineer** u firmi Firuven, "
        + "remote za Srbiju. Hoćeš da proverim i Infostud i Startit, i da uporedim plate sa HelloWorld-a?",
    },
    {
      id: "sport", tab: "Sport",
      q: "Kako je igrala Zvezda i kad je sledeća utakmica?",
      a: "Crvena Zvezda je pobedila **Trabzonspor 2:1** u četvrtak, 17. decembra (Conference League, 6. kolo, "
        + "stadion Rajko Mitić). Sledeća utakmica: **Čukarički – Crvena Zvezda**, subota 6. februara 2027. u 18:00, "
        + "19. kolo Superlige.",
    },
    {
      id: "json", tab: "JSON za agenta",
      q: "Koliki je zvanični srednji kurs evra danas? Treba mi tačan broj iz NBS liste.",
      a: "Zvanični srednji kurs NBS za danas: **1 EUR = 117,7912 RSD**. "
        + "Bez `--text` dobijam sirov JSON — uvek jedan objekat sa `ok`, `items` i `error` — pa po njemu granam "
        + "i odgovaram ti.",
    },
  ];
  // Static transcripts under the hero, in this order.
  const GALLERY = ["kurs", "wage", "praznici"];

  const term = document.getElementById("demo");
  if (term) runTerminal(term);
  renderGallery();
  initSteps();
  initReveal();
  document.querySelectorAll("[data-copy]").forEach((btn) => btn.addEventListener("click", () => copy(btn)));

  // ---------- Claude Code session replay ----------

  function runTerminal(term) {
    const body = document.getElementById("cc-body");
    const tabs = document.getElementById("term-tabs");
    const captured = document.getElementById("captured");
    if (captured && data.captured) {
      const [y, m, d] = data.captured.split("-");
      captured.textContent = `${d}.${m}.${y}.`;
    }

    let session = 0;
    let current = -1;
    let busy = false;
    let queued = null;
    const asked = new Map();

    const buttons = SCENES.map((scene, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.role = "tab";
      b.setAttribute("aria-selected", "false");
      b.innerHTML = `<span class="idx">${String(i + 1).padStart(2, "0")}</span><span class="label">${escapeHtml(scene.tab)}</span>`;
      b.addEventListener("click", () => request(i));
      tabs.append(b);
      return b;
    });
    term.querySelector(".term-replay").addEventListener("click", restart);

    const scroll = () => { body.scrollTop = body.scrollHeight; };

    function request(i) {
      if (asked.has(i)) {
        const msg = asked.get(i);
        msg.classList.remove("is-flash");
        void msg.offsetWidth;
        msg.classList.add("is-flash");
        body.scrollTo({ top: msg.offsetTop - 70, behavior: reduce ? "auto" : "smooth" });
        return;
      }
      if (busy) queued = i;
      else ask(i, session);
    }

    function restart() {
      session += 1;
      asked.clear();
      busy = false;
      queued = null;
      current = -1;
      buttons.forEach((b) => b.classList.remove("is-asked"));
      body.replaceChildren(welcome());
      ask(0, session);
    }

    async function ask(i, token) {
      const scene = SCENES[i];
      const demo = data.demos[scene.id];
      if (!demo) return;
      busy = true;
      current = i;
      buttons.forEach((b, k) => b.setAttribute("aria-selected", String(k === i)));
      body.querySelectorAll(".cc-input").forEach((idle) => idle.remove());

      const box = el('<div class="cc-input"><span class="gt">&gt;</span><span class="txt"></span><span class="cc-cursor"></span></div>');
      body.append(box);
      scroll();
      const typed = box.querySelector(".txt");
      if (reduce) typed.textContent = scene.q;
      else {
        for (const ch of scene.q) {
          if (token !== session) return;
          typed.textContent += ch;
          await sleep(10 + Math.random() * 22);
        }
        await sleep(380);
      }
      if (token !== session) return;

      const msg = el(`<div class="cc-msg"><span class="gt">&gt;</span>${escapeHtml(scene.q)}</div>`);
      box.replaceWith(msg);
      asked.set(i, msg);
      buttons[i].classList.add("is-asked");
      scroll();

      const think = el('<div class="cc-think"><span class="cc-g">✻</span>Thinking…</div>');
      body.append(think);
      scroll();
      const frames = "✢✳✶✻✽";
      let f = 0;
      const spin = setInterval(() => { think.firstChild.textContent = frames[f = (f + 1) % frames.length]; }, 110);
      await sleep(reduce ? 0 : 900);
      clearInterval(spin);
      if (token !== session) return;
      think.remove();

      body.append(el(`<div class="cc-tool"><span class="cc-dot">⏺</span><b>Bash</b>(${escapeHtml(demo.cmd)})</div>`));
      scroll();
      const running = el('<div class="cc-out"><span class="hook">⎿</span>Running…</div>');
      body.append(running);
      scroll();
      await sleep(reduce ? 0 : 650);
      if (token !== session) return;
      running.remove();

      body.append(output(demo, 8, true));
      scroll();
      await sleep(reduce ? 0 : 450);
      if (token !== session) return;

      const answer = el('<div class="cc-answer"><span class="cc-dot">⏺</span><span class="txt"></span></div>');
      body.append(answer);
      const text = answer.querySelector(".txt");
      if (reduce) text.innerHTML = markdown(scene.a);
      else {
        let acc = "";
        for (const word of scene.a.split(/(\s+)/)) {
          if (token !== session) return;
          acc += word;
          text.innerHTML = markdown(acc);
          scroll();
          if (word.trim()) await sleep(28);
        }
      }
      body.append(el('<div class="cc-input"><span class="gt">&gt;</span><span class="txt"></span><span class="cc-cursor"></span></div>'));
      scroll();
      busy = false;
      if (queued !== null) {
        const next = queued;
        queued = null;
        ask(next, token);
      }
    }

    // First question once the terminal is on screen.
    body.append(welcome());
    if (reduce || !("IntersectionObserver" in window)) {
      ask(0, session);
    } else {
      const io = new IntersectionObserver((entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          io.disconnect();
          if (current === -1) ask(0, session);
        }
      }, { threshold: 0.25 });
      io.observe(term);
    }
  }

  function welcome() {
    return el(
      '<div><div class="cc-welcome"><span class="cc-g">✻</span>Welcome to Claude Code</div>'
      + '<div class="cc-tip">/help for help, /status for your current setup</div>'
      + '<div class="cc-tip">cwd: ~/aividi</div></div>');
  }

  // Tool output as Claude Code prints it: a hook, `limit` lines, then "… +N lines".
  function output(demo, limit, expandable) {
    const lines = demo.lines.map((line) => (demo.lang === "json" ? highlightJson(line) : line));
    const wrap = document.createDocumentFragment();
    lines.slice(0, limit).forEach((line, k) => {
      const hook = k ? "" : '<span class="hook">⎿</span>';
      wrap.append(el(`<div class="cc-out${k ? " ind" : ""}">${hook}${line || " "}</div>`));
    });
    if (lines.length > limit) {
      const rest = document.createElement("div");
      rest.hidden = true;
      lines.slice(limit).forEach((line) => rest.append(el(`<div class="cc-out ind">${line || " "}</div>`)));
      const label = expandable ? '(<button type="button" class="cc-expand">ctrl+r to expand</button>)' : "";
      const more = el(`<div class="cc-more">… +${lines.length - limit} lines ${label}</div>`);
      if (expandable) {
        more.querySelector("button").addEventListener("click", (e) => {
          rest.hidden = !rest.hidden;
          e.currentTarget.textContent = rest.hidden ? "ctrl+r to expand" : "ctrl+r to collapse";
          e.currentTarget.closest(".cc-body")?.scrollTo({ top: 1e6 });
        });
      }
      wrap.append(more, rest);
    }
    return wrap;
  }

  function renderGallery() {
    const gallery = document.getElementById("gallery");
    if (!gallery) return;
    GALLERY.forEach((id) => {
      const scene = SCENES.find((s) => s.id === id);
      const demo = data.demos[id];
      if (!scene || !demo) return;
      const card = document.createElement("article");
      card.className = "card";
      card.innerHTML = `<span class="card-tag">${escapeHtml(scene.tab)}</span>`
        + `<div class="cc-msg"><span class="gt">&gt;</span>${escapeHtml(scene.q)}</div>`
        + `<div class="cc-tool"><span class="cc-dot">⏺</span><b>Bash</b>(${escapeHtml(demo.cmd)})</div>`;
      card.append(output(demo, 6, false));
      card.append(el(`<div class="cc-answer"><span class="cc-dot">⏺</span><span class="txt">${markdown(scene.a)}</span></div>`));
      gallery.append(card);
    });
  }

  function highlightJson(line) {
    const raw = line.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">").replace(/&amp;/g, "&");
    const re = /("(?:[^"\\]|\\.)*")(\s*:)?|\b(true|false|null)\b|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/g;
    let out = "";
    let last = 0;
    let m;
    while ((m = re.exec(raw))) {
      out += escapeHtml(raw.slice(last, m.index));
      if (m[1]) {
        out += m[2]
          ? `<span class="j-k">${escapeHtml(m[1])}</span>${m[2]}`
          : `<span class="j-s">${escapeHtml(m[1])}</span>`;
      } else if (m[3]) out += `<span class="j-b">${m[3]}</span>`;
      else out += `<span class="j-n">${escapeHtml(m[4])}</span>`;
      last = m.index + m[0].length;
    }
    return out + escapeHtml(raw.slice(last));
  }

  // `**bold**`, `` `code` `` and "- " lists; paragraphs split by blank lines.
  function markdown(src) {
    return src.split("\n\n").map((block) => {
      const lines = block.split("\n");
      if (lines.every((l) => l.startsWith("- "))) {
        return `<ul>${lines.map((l) => `<li>${inline(l.slice(2))}</li>`).join("")}</ul>`;
      }
      return `<p>${lines.map(inline).join("<br>")}</p>`;
    }).join("");
  }

  function inline(s) {
    return escapeHtml(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  function el(html) {
    const t = document.createElement("template");
    t.innerHTML = html.trim();
    [...t.content.childNodes].forEach((n) => { if (n.nodeType === 3 && !n.textContent.trim()) n.remove(); });
    return t.content.firstElementChild;
  }

  // ---------- how it works: the big counter follows the step in view ----------

  function initSteps() {
    const steps = [...document.querySelectorAll(".how-step")];
    const counter = document.getElementById("how-current");
    if (!steps.length || !counter || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        const i = steps.indexOf(e.target);
        steps.forEach((s, k) => s.classList.toggle("is-active", k === i));
        counter.textContent = String(i + 1).padStart(2, "0");
      });
    }, { rootMargin: "-42% 0px -42% 0px" });
    steps.forEach((s) => io.observe(s));
  }

  // ---------- reveal on scroll ----------

  function initReveal() {
    const items = [...document.querySelectorAll("[data-reveal]")];
    if (reduce || !("IntersectionObserver" in window)) {
      items.forEach((item) => item.classList.add("is-in"));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      let k = 0;
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        e.target.style.transitionDelay = `${k++ * 60}ms`;
        e.target.classList.add("is-in");
        io.unobserve(e.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    items.forEach((item) => io.observe(item));
  }

  async function copy(btn) {
    const text = document.getElementById(btn.dataset.copy).textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.cssText = "position:fixed;opacity:0";
      document.body.append(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    const old = btn.textContent;
    btn.textContent = "Kopirano ✓";
    setTimeout(() => { btn.textContent = old; }, 1600);
  }
})();
