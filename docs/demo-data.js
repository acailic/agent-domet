// Recorded by scripts/capture-demo.py; do not edit by hand.
window.DEMO_DATA = {
 "captured": "2026-12-22",
 "columns": 88,
 "demos": {
  "install": {
   "steps": [
    {
     "cmd": "uv tool install https://github.com/acailic/aividi/archive/refs/heads/main.zip",
     "lang": "text",
     "lines": [
      "<span class=\"c-m\">Resolved <span class=\"c-t\">14 packages</span></span> <span class=\"c-m\">in 18ms</span>",
      "<span class=\"c-m\">Installed <span class=\"c-t\">14 packages</span></span> <span class=\"c-m\">in 79ms</span>",
      " + <span class=\"c-t\">agent-reach</span><span class=\"c-m\">==1.6.2 (from https://github.com/acailic/aividi/archive/refs/heads/main.zip)</span>",
      "Installed 2 executables: <span class=\"c-t\">agent-reach</span>, <span class=\"c-t\">aividi</span>"
     ],
     "seconds": 0.8
    },
    {
     "cmd": "aividi setup --text",
     "lang": "text",
     "lines": [
      "AIvidi 1.6.2 — instalirani podrazumevani kanali: 21.",
      "",
      "Probajte da kažete agentu:",
      "- „Koje su danas glavne vesti?“",
      "- „Nađi remote Python poslove u Srbiji.“",
      "- „Koliki je danas kurs evra?“"
     ],
     "seconds": 0.4
    },
    {
     "cmd": "aividi doctor --text",
     "lang": "text",
     "lines": [
      "AIvidi 1.6.2",
      "",
      "radi         news              podrazumevani",
      "radi         joberty           podrazumevani",
      "radi         kurs              podrazumevani",
      "radi         vreme             podrazumevani",
      "radi         praznici          podrazumevani"
     ],
     "seconds": 0.3
    }
   ]
  },
  "briefing": {
   "cmd": "aividi briefing --city Beograd --street Nemanjina --area beograd --news 3 --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">Dnevni pregled · rezultati: 9 · 2.0 s</span>",
    "<span class=\"c-m\">─────────────────────────────────────</span>",
    "",
    "<span class=\"c-t\">Vesti</span>",
    "<span class=\"c-m\">─────</span>",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Crna čokolada i zdravlje: Da li više kakaa zaista znači i više koristi?</span>",
    "   <span class=\"c-u\">https://n1info.rs/magazin/zdravlje/crna-cokolada-i-zdravlje-da-li-vise-kakaa-zaista-znaci-i-vise-koristi/</span>",
    "   <span class=\"c-m\">22.12.2026. 15:39</span>",
    "",
    "   Crnoj čokoladi godinama se pripisuju brojne zdravstvene blagodeti – od snižavanja",
    "   krvnog pritiska do poboljšanja kognitivnih sposobnosti.",
    "",
    "<span class=\"c-n\">2. </span><span class=\"c-t\">Ухапшен Александар Шапић, одређено му задржавање до 48 сати</span>",
    "   <span class=\"c-u\">https://www.rts.rs/vesti/hronika/6112034/aleksandar-sapic.html</span>",
    "",
    "<span class=\"c-n\">3. </span><span class=\"c-t\">Nacionalni savet za bezbednost Nemačke se neće baviti eksplozijom u Bariču</span>",
    "   <span class=\"c-u\">https://www.danas.rs/svet/nacionalni-savet-za-bezbednost-nemacke-se-nece-baviti-eksplozijom-u-baricu/</span>",
    "   <span class=\"c-m\">22.12.2026. 15:38</span>",
    "",
    "   Posle eksplozije u srpskoj fabrici municije Prva iskra, predsednik tela za nadzor",
    "   obaveštajnih službi Mark Henrihman (Marc Henrichmann) kaže da još nema potrebe da se",
    "   tim slučajem bavi nemački Nacionalni savet za bezbednost.",
    "",
    "<span class=\"c-t\">Kursna lista NBS</span>",
    "<span class=\"c-m\">────────────────</span>",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">1 EUR = 117.7912 RSD (srednji kurs, 2026-12-22)</span>",
    "",
    "<span class=\"c-n\">2. </span><span class=\"c-t\">1 USD = 110.2191 RSD (srednji kurs, 2026-12-22)</span>",
    "",
    "<span class=\"c-n\">3. </span><span class=\"c-t\">1 CHF = 127.2455 RSD (srednji kurs, 2026-12-22)</span>",
    "",
    "<span class=\"c-t\">Prognoza</span>",
    "<span class=\"c-m\">────────</span>",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Beograd, sada: 12.5 °C (oseća se kao 11.3 °C), delimično oblačno, vetar 4 km/h</span>",
    "   <span class=\"c-m\">22.12.2026. 15:30</span>",
    "",
    "<span class=\"c-n\">2. </span><span class=\"c-t\">Beograd, 2026-12-22: oblačno, 9.0 do 12.7 °C, padavine 0.0 mm (79%)</span>",
    "   <span class=\"c-m\">22.12.2026.</span>",
    "",
    "<span class=\"c-t\">Kvalitet vazduha</span>",
    "<span class=\"c-m\">────────────────</span>",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Beograd, kvalitet vazduha: umeren (EAQI 41), PM2.5 16.9 µg/m³, PM10 19.5 µg/m³</span>",
    "   <span class=\"c-m\">22.12.2026. 15:00</span>",
    "",
    "<span class=\"c-t\">Planirana isključenja struje</span>",
    "<span class=\"c-m\">────────────────────────────</span>",
    "Nema planiranih isključenja za tu ulicu, danas do +3 dana."
   ],
   "seconds": 2.4
  },
  "praznici": {
   "cmd": "aividi praznici next --limit 3 --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">Praznici i neradni dani · next · rezultati: 3 · 0.1 s</span>",
    "<span class=\"c-m\">─────────────────────────────────────────────────────</span>",
    "",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">petak, 1. januar 2027. — Nova godina</span>",
    "   <span class=\"c-m\">01.01.2027.</span>",
    "",
    "   neradni dan (državni praznik)",
    "",
    "<span class=\"c-n\">2. </span><span class=\"c-t\">subota, 2. januar 2027. — Nova godina, drugi dan</span>",
    "   <span class=\"c-m\">02.01.2027.</span>",
    "",
    "   neradni dan (državni praznik)",
    "",
    "<span class=\"c-n\">3. </span><span class=\"c-t\">četvrtak, 7. januar 2027. — Božić (pravoslavni)</span>",
    "   <span class=\"c-m\">07.01.2027.</span>",
    "",
    "   neradni dan (verski praznik)"
   ],
   "seconds": 0.5
  },
  "wage": {
   "cmd": "aividi helloworld wage \"senior backend developer\" --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">HelloWorld.rs · wage · rezultati: 1 · 4.0 s</span>",
    "<span class=\"c-m\">───────────────────────────────────────────</span>",
    "",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Wages: Senior Backend developer</span>",
    "   <span class=\"c-u\">https://www.helloworld.rs/plate/senior-backend-developer</span>",
    "",
    "   Median 2233 € · min 768 € · max 4257 € · mean 2322.32 € (sample 36, 95% CI",
    "   2039.39–2605.25 €)"
   ],
   "seconds": 4.2
  },
  "joberty": {
   "cmd": "aividi joberty search python --location \"Remote (Serbia)\" --limit 3 --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">Joberty · search · rezultati: 1 · 0.1 s</span>",
    "<span class=\"c-m\">───────────────────────────────────────</span>",
    "",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Senior Data Engineer</span>",
    "   <span class=\"c-u\">https://www.joberty.com/sr/job/firuven/senior-data-engineer/83923</span>",
    "",
    "   Firuven | Remote (Serbia)"
   ],
   "seconds": 0.3
  },
  "struja": {
   "cmd": "aividi struja search Gružanska --day sutra --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">Isključenja struje (EPS) · search · rezultati: 1 · 0.3 s</span>",
    "<span class=\"c-m\">────────────────────────────────────────────────────────</span>",
    "",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Врачар — 2026-12-23 08:30–14:00</span>",
    "   <span class=\"c-u\">https://elektrodistribucija.rs/planirana-iskljucenja-beograd/Dan_1_Iskljucenja.htm</span>",
    "",
    "   ГРУЖАНСКА: 16-18,8-10,12,20,24-36,11-27, ТОДОРА ОД СТАЛАЋА: 6-8,14-16, ЖИЧКА: 18-34,"
   ],
   "seconds": 0.6
  },
  "sport": {
   "cmd": "aividi sport team zvezda --sport fudbal --text",
   "lang": "text",
   "lines": [
    "<span class=\"c-m\">Sportski rezultati i tabele · team · rezultati: 2 · 0.3 s</span>",
    "<span class=\"c-m\">─────────────────────────────────────────────────────────</span>",
    "",
    "<span class=\"c-n\">1. </span><span class=\"c-t\">Crvena Zvezda 2:1 Trabzonspor</span>",
    "   <span class=\"c-u\">https://www.thesportsdb.com/event/2594747</span>",
    "   <span class=\"c-m\">17.12.2026. 21:00</span>",
    "",
    "   Poslednja utakmica, UEFA Conference League, 6. kolo, četvrtak, 17. decembar 2026. u",
    "   21:00, Stadion Rajko Mitić",
    "",
    "<span class=\"c-n\">2. </span><span class=\"c-t\">Čukarički – Crvena Zvezda</span>",
    "   <span class=\"c-u\">https://www.thesportsdb.com/event/2491323</span>",
    "   <span class=\"c-m\">06.02.2027. 18:00</span>",
    "",
    "   Sledeća utakmica, Serbian Super Liga, 19. kolo, subota, 6. februar 2027. u 18:00,",
    "   Stadion FK Čukarički"
   ],
   "seconds": 0.5
  },
  "json": {
   "cmd": "aividi kurs rates --currency eur",
   "lang": "json",
   "lines": [
    "{",
    "  &quot;schema_version&quot;: 1,",
    "  &quot;ok&quot;: true,",
    "  &quot;channel&quot;: &quot;kurs&quot;,",
    "  &quot;action&quot;: &quot;rates&quot;,",
    "  &quot;backend&quot;: &quot;nbs&quot;,",
    "  &quot;items&quot;: [",
    "    {",
    "      &quot;title&quot;: &quot;1 EUR = 117.7912 RSD (srednji kurs, 2026-12-22)&quot;,",
    "      &quot;url&quot;: &quot;https://webappcenter.nbs.rs/ExchangeRateWebApp/ExchangeRate/IndexByDate?isSearchExecuted=true&amp;Date=22.12.2026&amp;ExchangeRateListTypeID=3&quot;,",
    "      &quot;author&quot;: null,",
    "      &quot;published_at&quot;: null,",
    "      &quot;text&quot;: null,",
    "      &quot;raw&quot;: {",
    "        &quot;source&quot;: &quot;nbs&quot;,",
    "        &quot;kind&quot;: &quot;srednji&quot;,",
    "        &quot;requested_date&quot;: &quot;2026-12-22&quot;,",
    "        &quot;list_number&quot;: 244,",
    "        &quot;date&quot;: &quot;2026-12-22&quot;,",
    "        &quot;numeric&quot;: &quot;978&quot;,",
    "        &quot;country&quot;: &quot;EMU&quot;,",
    "        &quot;code&quot;: &quot;EUR&quot;,",
    "        &quot;unit&quot;: 1,",
    "        &quot;middle&quot;: 117.7912,",
    "        &quot;buy&quot;: null,",
    "        &quot;sell&quot;: null",
    "      }",
    "    }",
    "  ],",
    "  &quot;meta&quot;: {",
    "    &quot;elapsed_ms&quot;: 169,",
    "    &quot;attempts&quot;: [",
    "      {",
    "        &quot;backend&quot;: &quot;nbs&quot;,",
    "        &quot;result&quot;: &quot;ok&quot;",
    "      }",
    "    ]",
    "  },",
    "  &quot;error&quot;: null",
    "}"
   ],
   "seconds": 0.3
  }
 }
};
