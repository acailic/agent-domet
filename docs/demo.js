/* AIvidi demo page: session replay, channel browser, copy — plus the paper
   theme's intro curtain, custom cursor, iris canvas and magnetic pills. */
(() => {
  "use strict";

  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)").matches;
  const pointer = { x: innerWidth / 2, y: innerHeight / 2 };
  addEventListener("mousemove", (e) => { pointer.x = e.clientX; pointer.y = e.clientY; }, { passive: true });
  const cursor = { on: false, dot: null, ring: null, rx: pointer.x, ry: pointer.y };
  const iris = { cv: null, ctx: null, W: 0, H: 0, dpr: 1, visible: false, px: 0, py: 0, blinkAt: 3000 };
  const data = window.DEMO_DATA || { demos: {} };
  const channelData = window.CHANNEL_DATA || { channels: {} };
  const startHash = location.hash; // the replay rewrites the hash as soon as it starts
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const escapeHtml = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

  // What the user types and what the agent answers. The command output comes from demo-data.js.
  const SCENES = [
    {
      id: "install", tab: "Instalacija",
      q: "Instaliraj AIvidi: https://raw.githubusercontent.com/acailic/aividi/main/docs/install.md",
      a: "AIvidi je instaliran i spreman.\n\n"
        + "Uživo provereno i radi: **news**, **joberty**, **kurs**, **vreme**, **praznici** i **sport**.\n\n"
        + "Probajte da me pitate: „Koje su danas glavne vesti?“ ili „Koliki je danas kurs evra?“",
    },
    {
      id: "vesti", tab: "Glavne vesti",
      q: "Koje su glavne vesti danas?",
      a: "Po jedan naslov iz svake od sedam redakcija: **N1** — ime mandatara uskoro, ali do nove vlade "
        + "još nekoliko koraka; **RTS** — uhapšen Aleksandar Šapić, zadržavanje do 48 sati; **Danas** — "
        + "Istinomer dodelio „Laž godine 2026“ Aleksandru Vučiću; **Nova** — uživo Dnevnik; **Vreme** — prvi "
        + "korak ka obnovi Zaječarskog pozorišta; **RSE** — EU upozorava Kosovo zbog izmena zakona o "
        + "Specijalnom sudu; **BIRN** — Rama optužio Faragea za „blaćenje“ Albanije. Naslovi i linkovi su u izlazu iznad.",
    },
    {
      id: "krikbirn", tab: "KRIK i BIRN",
      q: "Šta piše KRIK i BIRN?",
      a: "**KRIK:** uhapšen Šapić zbog sumnje da nije prijavio svu imovinu — vilu u Italiji prijavio kao "
        + "stan, a na računu nula dinara; nastavljeno prikazivanje „skaj“ poruka na suđenju za ubistva vođa "
        + "škaljarskog klana u Grčkoj; suđenje za Generalštab odloženo zbog hapšenja Miloša Vučevića.\n\n"
        + "**BIRN** (na engleskom): albanski premijer Rama sukobio se s Farageom oko „crvene liste“ viza; "
        + "Rumunija — političke krize i mere štednje; Plenković obezbedio novu većinu, 77 od 151 poslanika.",
    },
    {
      id: "senior", tab: "Senior poslovi",
      q: "Nađi poslove za softverske inženjere u Beogradu ili remote — više senior role.",
      a: "U **Beogradu** četiri senior oglasa na Joberty-ju: **Senior AQA Engineer** (Logifuture), "
        + "**Senior Full Stack Engineer** (Sokin), **Full Stack Mobile Developer, Java & React Native** "
        + "(Proximus) i **Salesforce Developer** (SMG). Za **remote** dva: **Cloud Native Java Architect** "
        + "(Wiser Technology) i **Senior Data Engineer** (Firuven). Hoćeš da uporedim plate sa HelloWorld-a?",
    },
    {
      id: "podbara", tab: "Cene stanova",
      q: "Interesuju me cene nekretnina na Podbari u Novom Sadu.",
      a: "Četiri oglasa na Podbari (21.12.), dva pročitana do detalja: **dvosoban 50 m² — 154.000 €** "
        + "(~3.080 €/m², 2. sprat, gas, uknjižen) i **jednoiposoban 34 m² — 144.200 €** (~4.241 €/m², "
        + "4. sprat, lift, terasa, centralno). Među oglasima ima i izdavanja — `watch` sledeći put javlja samo nove.",
    },
    {
      id: "joberty", tab: "Poslovi",
      q: "Nađi mi Python poslove u Beogradu.",
      a: "Pet oglasa na Joberty-ju: **Solutions Architect** (Logifuture, Beograd/Kragujevac), "
        + "**Staff Engineer** i **Senior Full Stack Engineer** (Sokin), **Senior Data Engineer** "
        + "(SMG Swiss Marketplace) i WordPress support (GoDaddy). Uz svaki oglas: senioritet i oblast. "
        + "Hoćeš da uporedim plate sa HelloWorld-a?",
    },
    {
      id: "wage", tab: "Plate",
      q: "Kolika je plata senior backend developera u Srbiji?",
      a: "Prema HelloWorld.rs, medijana za **senior backend developera** je **2 233 €** mesečno, "
        + "raspon 768–4 257 € (srednja vrednost 2 322 €, uzorak od 36 plata).",
    },
    {
      id: "struja", tab: "Struja",
      q: "Da li sutra nestaje struje u Gružanskoj ulici?",
      a: "Da — u **Gružanskoj ulici** (Vračar) sutra, 23. decembra, planirano je isključenje "
        + "**08:30–14:00** (EPS Distribucija, planirani radovi). U istom zahvatu su i susedne ulice "
        + "Todora od Stalaća i Žička.",
    },
    {
      id: "praznici", tab: "Praznici",
      q: "Koji su sledeći neradni dani u Srbiji? Treba mi za planiranje.",
      a: "Sledeći neradni dani su **1. i 2. januar 2027.** (Nova godina, državni praznik) i "
        + "**7. januar 2027.** (Božić, verski praznik). Ako hoćeš, mogu da proverim kako se spajaju sa vikendom "
        + "(`praznici bridges`).",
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
    {
      id: "news", tab: "BIRN vesti",
      q: "Daj mi pet najnovijih vesti sa BIRN-a.",
      a: "Pet najnovijih BIRN vesti od 22.12.2026.: sukob Albanije i Britanije oko Farageove „crvene liste“ viza, "
        + "kriza i mere štednje u Rumuniji, nova većina u Hrvatskoj, oslobađajuća presuda na Kosovu i hapšenje "
        + "gradonačelnika Beograda zbog neprijavljene imovine. Naslovi i linkovi su u izlazu iznad.",
    },
    {
      id: "factcheck", tab: "Provera činjenica",
      q: "Šta su Raskrikavanje i Istinomer proverili ove nedelje?",
      a: "Tri najnovije provere: **Saičić nije „uzeo“ pola miliona evra** niti je stručnjak za eksplozive "
        + "(demanti Informera), nagrada Mašini za ljudska prava uz ročište zbog pisanja o štrajku, i portal "
        + "„za istraživačko novinarstvo“ koji je pokrenuo Aleksandar Papić, optužen za pranje novca.",
    },
    {
      id: "infostud", tab: "Infostud",
      q: "Nađi poslove za medicinsku sestru u Beogradu.",
      a: "Četiri oglasa na Infostudu, svi u Beogradu: **MediGroup**, Specijalna bolnica **Sveti Vid**, "
        + "**Sante Biohemija** (dva radna mesta) i Poliklinika **dr Stojićević** — poslednji objavljen danas. "
        + "Uslovi: srednja/viša medicinska škola i stručni ispit, odnosno licenca Komore.",
    },
    {
      id: "startit", tab: "Startit",
      q: "Koji su senior IT poslovi trenutno na Startitu?",
      a: "Četiri senior oglasa; među njima **Senior Product Manager, Infotainment Software** i **Senior DevOps "
        + "Engineer** u Rivian VW Group Technologies (Beograd), plus Cloud Security (DevSecOps) i Linux Embedded. "
        + "Prva dva imaju rokove do 20/01 i 21/01.",
    },
    {
      id: "poslodavac", tab: "Utisci",
      q: "Kakvi su utisci o Endavi kao poslodavcu?",
      a: "Četiri utiska sa HelloWorld-a i Joberty-ja, od **2/5 do 5/5**. Pohvale: kolege, benefiti, "
        + "privatno zdravstveno i mirno okruženje. Zamerke: spore povišice, forsiranje dolaska u kancelariju "
        + "i nestali benefiti u krizi — jedan trenutni DevOps inženjer daje **2/5** i ne preporučuje firmu.",
    },
    {
      id: "startupfunds", tab: "Fondovi",
      q: "Koje fondove i bespovratna sredstva mogu da dobijem za startap?",
      a: "Fond za inovacionu delatnost trenutno vodi **14 programa**: AI vaučeri, Inovaciona akademija, "
        + "Mini Grants, Matching Grants… Svaki link vodi na stranicu programa sa uslovima i rokovima.",
    },
    {
      id: "nekretnine", tab: "Nekretnine",
      q: "Javi mi nove oglase za izdavanje stanova u Beogradu.",
      a: "Tri nova oglasa (21.12.2026.): **trosoban u Bloku 3** (Novi Beograd), **četvorosoban na Malom Mokrom "
        + "Lugu** (Zvezdara) i **sedmosoban u centru** (Stari grad). `watch` pamti viđene oglase — sledeći "
        + "prolaz javlja samo nove.",
    },
    {
      id: "polovniautomobili", tab: "Polovni automobili",
      q: "Pročitaj mi ovaj oglas sa Polovnih automobila: https://www.polovniautomobili.com/auto-oglasi/30608133/kia-sportage-17-crdi-rata-200e",
      a: "**Kia Sportage 1.7 CRDI Limited Eco** (116 KS): bez oštećenja, mehanički besprekoran, AMSS sertifikat "
        + "o ispravnosti i poreklu; cena **13.399 €**, uz kredit preko Halk banke (~200 € na 71 mesec). Prevoz do "
        + "kupca po dogovoru. Sajt štiti Cloudflare, pa oglas čitam kroz Jina Reader.",
    },
    {
      id: "kupujemprodajem", tab: "KupujemProdajem",
      q: "Nađi skutere na KupujemProdajem.",
      a: "Tri oglasa za „skuter“: **kombi prevoz motora i skutera** po Beogradu (2.000 RSD), **cerada za "
        + "motor/skuter** (379 RSD, Čukarica) i **Akrapovic auspuh** za skuter/kvad (59 €, Kragujevac). Kanal je "
        + "eksperimentalan jer sajt ograničava automatizovan pristup.",
    },
    {
      id: "kurs", tab: "Kurs",
      q: "Koliko je 500 evra u dinarima po srednjem kursu NBS?",
      a: "**500 EUR = 58.895,60 RSD** po srednjem kursu NBS za 22.12.2026. (1 EUR = 117,7912 RSD).",
    },
    {
      id: "vreme", tab: "Vazduh",
      q: "Kakav je vazduh u Beogradu trenutno?",
      a: "**Loš** — EAQI 67, PM2.5 **63,1 µg/m³**, PM10 66,7 µg/m³ (22.12.2026. u 18:00). Osetljive grupe treba "
        + "da izbegavaju duži boravak napolju.",
    },
    {
      id: "opendata", tab: "Otvoreni podaci",
      q: "Nađi otvorene podatke o budžetu na data.gov.rs.",
      a: "Pet skupova podataka: budžeti **Pirota (2026)**, Kruševca (2021), Kikinde (2020), Despotovca (2025) "
        + "i Medveđe (2023) — xlsx sa rashodima po razdelima, programima i ekonomskoj klasifikaciji.",
    },
  ];
  // Tab order follows the story: install, the day's news and investigations, senior jobs and money,
  // then housing, cars, everyday life, and the raw JSON contract last.
  const TAB_ORDER = ["install", "vesti", "krikbirn", "factcheck", "news", "senior", "wage", "joberty",
    "infostud", "startit", "poslodavac", "startupfunds", "podbara", "nekretnine", "polovniautomobili",
    "kupujemprodajem", "kurs", "struja", "vreme", "praznici", "sport", "opendata", "json"];
  SCENES.sort((a, b) => TAB_ORDER.indexOf(a.id) - TAB_ORDER.indexOf(b.id));
  // Auto-play: reading time after an answer, and scenes it leaves to the reader.
  const AUTO_SECONDS = 20;
  const AUTO_PACE = 2; // how much slower it types while nobody has clicked
  const AUTO_SKIP = ["install", "json"];

  const term = document.getElementById("demo");
  const terminalApi = term ? runTerminal(term) : null;
  initChannels();
  initGet();
  initReveal();
  document.querySelectorAll("[data-copy]").forEach((btn) => btn.addEventListener("click", () => copy(btn)));
  initIntro();
  initNav();
  initHeadings();
  initIris();
  if (finePointer && !reduce) {
    initCursor();
    initMagnetic();
  }
  const playHash = (hash) => {
    const m = hash.match(/^#demo=([\w-]+)$/);
    if (m && m[1] !== "install" && terminalApi) terminalApi.play(m[1]);
  };
  playHash(startHash);
  addEventListener("hashchange", () => playHash(location.hash));
  requestAnimationFrame(tick);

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
    const autoBtn = document.getElementById("term-auto");
    let auto = !reduce;
    let idle = 0; // seconds since the last answer finished
    const pause = (ms) => sleep(auto ? ms * AUTO_PACE : ms);
    let onScreen = false;

    const buttons = SCENES.map((scene, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.role = "tab";
      b.setAttribute("aria-selected", "false");
      b.innerHTML = `<span class="idx">${String(i + 1).padStart(2, "0")}</span><span class="label">${escapeHtml(scene.tab)}</span>`;
      b.addEventListener("click", () => choose(i));
      tabs.append(b);
      return b;
    });
    term.querySelector(".term-replay").addEventListener("click", restart);

    // Edge fades tell the reader the question strip scrolls; the active tab stays in view.
    const fade = () => {
      const wrap = tabs.parentElement;
      wrap.classList.toggle("at-start", tabs.scrollLeft < 8);
      wrap.classList.toggle("at-end", tabs.scrollLeft + tabs.clientWidth > tabs.scrollWidth - 8);
    };
    tabs.addEventListener("scroll", fade, { passive: true });
    addEventListener("resize", fade);
    fade();

    tabs.addEventListener("keydown", (e) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(e.key)) return;
      const i = buttons.indexOf(document.activeElement);
      if (i < 0) return;
      e.preventDefault();
      const n = e.key === "Home" ? 0 : e.key === "End" ? buttons.length - 1
        : (i + (e.key === "ArrowRight" ? 1 : -1) + buttons.length) % buttons.length;
      buttons[n].focus();
      choose(n);
    });

    body.addEventListener("click", (e) => {
      const tool = e.target.closest(".cc-tool");
      if (!tool || !navigator.clipboard) return;
      const cmd = tool.textContent.replace(/^⏺Bash\(/, "").replace(/\)$/, "");
      navigator.clipboard.writeText(cmd).then(() => {
        tool.classList.add("is-copied");
        setTimeout(() => tool.classList.remove("is-copied"), 1200);
      }).catch(() => {});
    });

    // Follow the stream only while the reader is at the bottom; scrolling up pauses it.
    let follow = true;
    body.addEventListener("scroll", () => {
      follow = body.scrollHeight - body.scrollTop - body.clientHeight < 90;
    }, { passive: true });
    const scroll = () => { if (follow) body.scrollTop = body.scrollHeight; };

    // A reader's own pick: link to it, and stop moving on so they can read the answer.
    function choose(i) {
      setAuto(false);
      history.replaceState(null, "", `#demo=${SCENES[i].id}`);
      request(i);
    }

    function setAuto(on) {
      auto = on;
      idle = 0;
      autoBtn.classList.toggle("is-paused", !on);
      autoBtn.lastElementChild.textContent = on ? "Pauziraj" : "Pusti nasumično";
    }

    // The next question is a random one not asked yet; after the last one the session starts over.
    function playRandom() {
      let left = SCENES.map((_, i) => i).filter((i) => !asked.has(i) && AUTO_SKIP.indexOf(SCENES[i].id) < 0);
      if (!left.length) {
        const last = current;
        reset();
        left = SCENES.map((_, i) => i).filter((i) => i !== last && AUTO_SKIP.indexOf(SCENES[i].id) < 0);
      }
      ask(left[Math.floor(Math.random() * left.length)], session);
    }

    function select(i) {
      buttons.forEach((b, k) => b.setAttribute("aria-selected", String(k === i)));
    }

    function request(i) {
      if (asked.has(i)) {
        select(i);
        const msg = asked.get(i);
        msg.classList.remove("is-flash");
        void msg.offsetWidth;
        msg.classList.add("is-flash");
        // Jump at once while an answer streams: a smooth scroll starts near the bottom, where follow resumes.
        follow = false;
        body.scrollTo({ top: msg.offsetTop - 70, behavior: reduce || busy ? "auto" : "smooth" });
        return;
      }
      follow = true;
      if (busy) queued = i;
      else ask(i, session);
    }

    function restart() {
      reset();
      ask(0, session);
    }

    function reset() {
      session += 1;
      asked.clear();
      busy = false;
      queued = null;
      current = -1;
      buttons.forEach((b) => b.classList.remove("is-asked"));
      body.replaceChildren(welcome());
      follow = true;
    }

    async function ask(i, token) {
      const scene = SCENES[i];
      const demo = data.demos[scene.id];
      if (!demo) return;
      busy = true;
      idle = 0;
      current = i;
      select(i);
      tabs.scrollTo({ left: Math.max(0, buttons[i].offsetLeft - 24), behavior: reduce ? "auto" : "smooth" });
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
          await pause(10 + Math.random() * 22);
        }
        await pause(380);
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
      await pause(reduce ? 0 : 900);
      clearInterval(spin);
      if (token !== session) return;
      think.remove();

      for (const step of demo.steps || [demo]) {
        body.append(el(`<div class="cc-tool"><span class="cc-dot">⏺</span><b>Bash</b>(${escapeHtml(step.cmd)})</div>`));
        scroll();
        const running = el('<div class="cc-out"><span class="hook">⎿</span>Running…</div>');
        body.append(running);
        scroll();
        await pause(reduce ? 0 : 650);
        if (token !== session) return;
        running.remove();
        body.append(output(step));
        scroll();
        await pause(reduce ? 0 : 450);
        if (token !== session) return;
      }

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
          if (word.trim()) await pause(28);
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

    // Move on by itself while nobody touches the terminal; any click in it stops that for good.
    term.addEventListener("click", (e) => { if (!autoBtn.contains(e.target)) setAuto(false); });
    autoBtn.addEventListener("click", () => {
      setAuto(!auto);
      if (auto && !busy) playRandom();
    });
    setAuto(auto);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((es) => { onScreen = es[es.length - 1].isIntersecting; }, { threshold: 0.25 }).observe(term);
    }
    setInterval(() => {
      if (!auto || busy || current < 0 || !onScreen || document.hidden) return;
      if (!follow || document.activeElement === body || body.contains(getSelection()?.focusNode) && !getSelection().isCollapsed) return;
      idle += 1;
      if (idle >= AUTO_SECONDS) playRandom();
    }, 1000);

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

    return {
      play(id) {
        const i = SCENES.findIndex((s) => s.id === id);
        if (i < 0) return;
        term.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
        request(i);
      },
    };
  }

  function welcome() {
    return el(
      '<div><div class="cc-welcome"><span class="cc-g">✻</span>Welcome to Claude Code</div>'
      + '<div class="cc-tip">/help for help, /status for your current setup</div>'
      + '<div class="cc-tip">cwd: ~/aividi</div></div>');
  }

  // Tool output as Claude Code prints it: a hook on the first line, the rest indented.
  function output(demo) {
    const wrap = document.createDocumentFragment();
    demo.lines.forEach((line, k) => {
      const html = demo.lang === "json" ? highlightJson(line) : line;
      const hook = k ? "" : '<span class="hook">⎿</span>';
      wrap.append(el(`<div class="cc-out${k ? " ind" : ""}">${hook}${html || " "}</div>`));
    });
    return wrap;
  }

  // ---------- channel browser: pick a channel, see its recorded output as text or JSON ----------

  function initChannels() {
    const rows = [...document.querySelectorAll("#channels .ch")];
    const filters = [...document.querySelectorAll("#filters button")];
    const views = [...document.querySelectorAll("#out [data-view]")];
    const $ = (id) => document.getElementById(id);
    if (!rows.length || !$("out")) return;
    let current = rows[0];
    let view = "text";

    const show = () => {
      const name = current.dataset.ch;
      const rec = channelData.channels[name];
      const old = data.demos[name]; // text-only recording, for a source that was down
      const json = rec?.json;
      const shown = json ? view : "text";
      const cmd = rec ? rec.cmd : (old?.cmd || "").replace(/ --text$/, "");
      rows.forEach((row) => row.setAttribute("aria-current", String(row === current)));
      views.forEach((b) => {
        b.setAttribute("aria-pressed", String(b.dataset.view === shown));
        b.disabled = b.dataset.view === "json" && !json;
        b.title = b.disabled ? "JSON ovog kanala još nije snimljen" : "";
      });
      $("out-name").textContent = name;
      $("out-desc").innerHTML = current.querySelector(".ch-desc").innerHTML;
      $("out-cmd").textContent = shown === "text" ? `${cmd} --text` : cmd;
      $("out-body").innerHTML = shown === "json" ? jsonHtml(json) : (rec?.text || old?.lines || []).join("\n");
      $("out-body").scrollTop = 0;
      $("out-actions").innerHTML = (current.dataset.actions?.split(" ") || rec?.actions || [])
        .map((a) => `<code>${escapeHtml(a)}</code>`).join("");
      $("out-src").textContent = current.dataset.src;
    };
    const pick = (row) => {
      current = row;
      show();
      history.replaceState(null, "", `#kanal=${row.dataset.ch}`);
    };

    rows.forEach((row) => row.addEventListener("click", () => pick(row)));
    $("channels").addEventListener("keydown", (e) => {
      if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
      const open = rows.filter((row) => !row.parentElement.hidden);
      const next = open[open.indexOf(document.activeElement) + (e.key === "ArrowDown" ? 1 : -1)];
      e.preventDefault();
      if (next) { next.focus(); pick(next); }
    });
    views.forEach((b) => b.addEventListener("click", () => { view = b.dataset.view; show(); }));
    filters.forEach((b) => b.addEventListener("click", () => {
      filters.forEach((f) => f.setAttribute("aria-pressed", String(f === b)));
      rows.forEach((row) => {
        const li = row.parentElement;
        li.hidden = b.dataset.filter !== "sve" && li.dataset.group !== b.dataset.filter;
      });
      if (current.parentElement.hidden) pick(rows.find((row) => !row.parentElement.hidden));
    }));

    const openHash = (hash) => {
      const linked = hash.match(/^#kanal=([\w-]+)$/);
      const target = linked && rows.find((row) => row.dataset.ch === linked[1]);
      if (!target) return;
      current = target;
      if (target.parentElement.hidden) filters.find((b) => b.dataset.filter === "sve")?.click();
      show();
      requestAnimationFrame(() => $("kanali").scrollIntoView({ behavior: "auto" }));
    };
    show();
    openHash(startHash);
    addEventListener("hashchange", () => openHash(location.hash));
  }

  function jsonHtml(text) {
    return text.split("\n").map((line) => highlightJson(escapeHtml(line))).join("\n");
  }

  // ---------- hero install box: shell commands or the message for an agent ----------

  function initGet() {
    const tabs = [...document.querySelectorAll("#get [data-get]")];
    tabs.forEach((tab) => tab.addEventListener("click", () => {
      tabs.forEach((t) => {
        t.setAttribute("aria-pressed", String(t === tab));
        document.getElementById(t.dataset.get).hidden = t !== tab;
      });
      document.getElementById("get-copy").dataset.copy = tab.dataset.get;
    }));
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
          : `<span class="j-s${m[1].startsWith('"http') ? " j-url" : ""}">${escapeHtml(m[1])}</span>`;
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

  const copyTimers = new WeakMap();

  async function copy(btn) {
    let ok = true;
    const text = document.getElementById(btn.dataset.copy).textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.cssText = "position:fixed;opacity:0";
      document.body.append(ta);
      ta.select();
      ok = document.execCommand("copy");
      ta.remove();
    }
    btn.dataset.label ??= btn.textContent;
    btn.textContent = ok ? "Kopirano ✓" : "Nije kopirano";
    clearTimeout(copyTimers.get(btn));
    copyTimers.set(btn, setTimeout(() => { btn.textContent = btn.dataset.label; }, 1600));
  }

  // ---------- intro curtain: the eye opens, then the paper lifts ----------

  function initIntro() {
    const intro = document.getElementById("intro");
    const root = document.documentElement;
    let seen = false;
    try { seen = !!sessionStorage.getItem("aividi-intro"); } catch { /* private mode */ }
    if (!intro || reduce || seen) {
      intro?.remove();
      root.classList.add("is-loaded");
      return;
    }
    try { sessionStorage.setItem("aividi-intro", "1"); } catch { /* private mode */ }
    setTimeout(() => {
      intro.classList.add("is-done");
      root.classList.add("is-loaded");
      setTimeout(() => intro.remove(), 900);
    }, 1000);
  }

  // ---------- nav hides on the way down, returns on the way up ----------

  function initNav() {
    const nav = document.querySelector(".nav");
    let lastY = scrollY;
    addEventListener("scroll", () => {
      const y = scrollY;
      // Keep lastY until the threshold is crossed, so slow scrolling adds up.
      if (y > 320 && Math.abs(y - lastY) <= 6) return;
      nav?.classList.toggle("nav-hidden", y > 320 && y > lastY);
      lastY = y;
    }, { passive: true });
  }

  // ---------- headings reveal line by line ----------

  function initHeadings() {
    if (reduce || !("IntersectionObserver" in window)) return;
    const hs = [...document.querySelectorAll("h2")];
    hs.forEach((h) => { h.dataset.orig = h.innerHTML; });
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        e.target.classList.add("is-in");
        io.unobserve(e.target);
      });
    }, { threshold: 0.2 });
    const run = () => {
      hs.forEach(splitHeading);
      hs.forEach((h) => io.observe(h));
    };
    if (document.fonts?.ready) document.fonts.ready.then(run);
    else run();
    let w = innerWidth;
    let t;
    addEventListener("resize", () => {
      clearTimeout(t);
      t = setTimeout(() => {
        if (Math.abs(innerWidth - w) < 24) return;
        w = innerWidth;
        hs.forEach((h) => {
          const wasIn = h.classList.contains("is-in");
          h.innerHTML = h.dataset.orig;
          h.classList.remove("is-split");
          splitHeading(h);
          if (wasIn) h.classList.add("is-in");
        });
      }, 200);
    });
  }

  function splitHeading(h) {
    const units = [];
    const walk = (node, em) => {
      for (const n of node.childNodes) {
        if (n.nodeType === 3) {
          for (const part of n.textContent.split(/(\s+)/)) {
            if (!part) continue;
            if (/^\s+$/.test(part)) units.push(null);
            else if (/^[.,;:!?…]+$/.test(part) && units.length && units[units.length - 1]) units[units.length - 1].t += part;
            else units.push({ t: part, em });
          }
        } else if (n.nodeType === 1) walk(n, em || n.tagName === "EM");
      }
    };
    walk(h, false);
    h.textContent = "";
    const spans = [];
    units.forEach((u) => {
      if (!u) { h.append(document.createTextNode(" ")); return; }
      const s = document.createElement("span");
      s.className = u.em ? "w w-em" : "w";
      s.textContent = u.t;
      h.append(s);
      spans.push(s);
    });
    const lines = [];
    let top = null;
    spans.forEach((s) => {
      const t = s.offsetTop;
      // serif em words sit a few px off the sans baseline; same line must stay one group
      if (top === null || Math.abs(t - top) > 10) { lines.push([]); top = t; }
      lines[lines.length - 1].push(s);
    });
    h.textContent = "";
    lines.forEach((ws, i) => {
      const line = document.createElement("span");
      line.className = "line";
      const inner = document.createElement("span");
      inner.className = "line-in";
      inner.style.setProperty("--i", i);
      ws.forEach((s, k) => {
        inner.append(s);
        if (k < ws.length - 1) inner.append(document.createTextNode(" "));
      });
      // keep a space at each line break so copied/read text stays whole
      inner.append(document.createTextNode(" "));
      line.append(inner);
      h.append(line);
    });
    h.classList.add("is-split");
  }

  // ---------- custom cursor: a dot and a trailing ring ----------

  function initCursor() {
    const dot = document.createElement("div");
    dot.className = "cursor-dot";
    const ring = document.createElement("div");
    ring.className = "cursor-ring";
    document.body.append(dot, ring);
    document.documentElement.classList.add("has-cursor");
    cursor.dot = dot;
    cursor.ring = ring;
    cursor.on = true;
    document.addEventListener("mouseover", (e) => {
      ring.classList.toggle("is-hover", !!e.target.closest("a, button"));
    });
    document.addEventListener("mouseleave", () => {
      dot.classList.add("is-hidden");
      ring.classList.add("is-hidden");
    });
    document.addEventListener("mouseenter", () => {
      dot.classList.remove("is-hidden");
      ring.classList.remove("is-hidden");
    });
  }

  function initMagnetic() {
    document.querySelectorAll(".pill, .copy").forEach((el) => {
      el.style.transition = getComputedStyle(el).transition + ", transform 0.25s cubic-bezier(0.2, 0.7, 0.2, 1)";
      el.addEventListener("mousemove", (e) => {
        const r = el.getBoundingClientRect();
        const dx = (e.clientX - r.left - r.width / 2) / r.width;
        const dy = (e.clientY - r.top - r.height / 2) / r.height;
        el.style.transform = `translate(${(dx * 10).toFixed(1)}px, ${(dy * 8).toFixed(1)}px)`;
      });
      el.addEventListener("mouseleave", () => { el.style.transform = ""; });
    });
  }

  // ---------- the iris: a generative eye that watches the cursor and blinks ----------

  function initIris() {
    const cv = document.getElementById("iris");
    if (!cv) return;
    iris.cv = cv;
    iris.ctx = cv.getContext("2d");
    const size = () => {
      const r = cv.getBoundingClientRect();
      iris.dpr = Math.min(devicePixelRatio || 1, 2);
      iris.W = r.width;
      iris.H = r.height;
      cv.width = Math.max(1, Math.round(r.width * iris.dpr));
      cv.height = Math.max(1, Math.round(r.height * iris.dpr));
      if (reduce) drawIris(true);
    };
    size();
    addEventListener("resize", size);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((es) => { iris.visible = es[0].isIntersecting; }).observe(cv);
    } else iris.visible = true;
    if (reduce) iris.visible = true;
  }

  function drawIris(staticFrame) {
    const { ctx, cv, W, H, dpr } = iris;
    if (!ctx || !W || (!iris.visible && !staticFrame)) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const cx = W / 2;
    const cy = H / 2;
    const R = Math.min(W, H) / 2 - 8;
    const t = performance.now();
    let open = 1;
    if (!staticFrame) {
      const bt = (t - iris.blinkAt) / 320;
      if (bt >= 0 && bt <= 1) open = Math.abs(Math.cos(bt * Math.PI));
      else if (bt > 1) iris.blinkAt = t + 4200 + Math.random() * 3600;
      const r = cv.getBoundingClientRect();
      const dx = pointer.x - (r.left + cx);
      const dy = pointer.y - (r.top + cy);
      const d = Math.hypot(dx, dy) || 1;
      const m = Math.min(d / 600, 1) * R * 0.1;
      iris.px += ((dx / d) * m - iris.px) * 0.08;
      iris.py += ((dy / d) * m - iris.py) * 0.08;
    }
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1, Math.max(open, 0.04));
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(22, 19, 14, 0.07)";
    const rot = staticFrame ? 0 : t * 0.00003;
    ctx.beginPath();
    for (let i = 0; i < 140; i++) {
      const a = (i / 140) * Math.PI * 2 + rot;
      const r0 = R * 0.3;
      const r1 = R * (0.86 + 0.1 * Math.sin(i * 7.3));
      ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
      ctx.lineTo(Math.cos(a) * r1, Math.sin(a) * r1);
    }
    ctx.stroke();
    ctx.strokeStyle = "rgba(22, 19, 14, 0.12)";
    [0.62, 0.78, 0.96].forEach((k) => { ctx.beginPath(); ctx.arc(0, 0, R * k, 0, 7); ctx.stroke(); });
    ctx.strokeStyle = "rgba(22, 19, 14, 0.28)";
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.arc(0, 0, R, 0, 7); ctx.stroke();
    ctx.strokeStyle = "rgba(211, 61, 14, 0.65)";
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(iris.px, iris.py, R * 0.3, 0, 7); ctx.stroke();
    ctx.fillStyle = "#16130e";
    ctx.beginPath(); ctx.arc(iris.px, iris.py, R * 0.16, 0, 7); ctx.fill();
    ctx.fillStyle = "#ff4d1f";
    ctx.beginPath(); ctx.arc(iris.px, iris.py, R * 0.055, 0, 7); ctx.fill();
    ctx.fillStyle = "rgba(244, 241, 233, 0.9)";
    ctx.beginPath(); ctx.arc(iris.px - R * 0.05, iris.py - R * 0.06, R * 0.022, 0, 7); ctx.fill();
    ctx.restore();
  }

  // ---------- one render loop for cursor, brand eye and iris ----------

  const brandIris = document.querySelector(".mark .iris");
  function tick() {
    if (cursor.on) {
      cursor.rx += (pointer.x - cursor.rx) * 0.18;
      cursor.ry += (pointer.y - cursor.ry) * 0.18;
      cursor.dot.style.transform = `translate3d(${pointer.x}px, ${pointer.y}px, 0)`;
      cursor.ring.style.transform = `translate3d(${cursor.rx.toFixed(1)}px, ${cursor.ry.toFixed(1)}px, 0)`;
    }
    if (brandIris && finePointer && !reduce) {
      const r = brandIris.getBoundingClientRect();
      const dx = pointer.x - (r.left + r.width / 2);
      const dy = pointer.y - (r.top + r.height / 2);
      const d = Math.hypot(dx, dy) || 1;
      const m = Math.min(d / 400, 1) * 3.5;
      brandIris.style.transform = `translate(${((dx / d) * m).toFixed(1)}px, ${((dy / d) * m).toFixed(1)}px)`;
    }
    if (!reduce) drawIris(false);
    requestAnimationFrame(tick);
  }
})();
