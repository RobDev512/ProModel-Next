"use strict";

/* ============================================================
   ProModel Next · Capturas de la app y demo de navegador
   La demo es una fila sencilla en JavaScript, no el motor de la app.
   ============================================================ */

(function () {
  const VIEWS = [
    ["lienzo", "Lienzo gráfico: locaciones, rutas, redes de caminos y 96 figuras propias."],
    ["animacion", "Animación: cada pieza y cada montacargas en su lugar real en cada momento."],
    ["transportadores", "Transportadores con largo, velocidad y acumulación."],
    ["resultados", "Resultados: salidas, tiempos, ocupación, costos y series."],
    ["escenarios", "Escenarios: compara alternativas con intervalos de confianza."],
  ];
  const TOTAL = 480;      // Minutos de la jornada.
  const DURATION = 24;    // Segundos que dura la animación.
  const MAX_WAITING = 26; // Clientes que se dibujan en la fila.
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function markup() {
    return `
      <div class="pmn-intro">
        <span class="section-kicker">Por dentro</span>
        <h2>Mira y prueba ProModel Next</h2>
        <p>Capturas reales de la versión 1.1.0 y una simulación pequeña que puedes mover aquí mismo, sin instalar nada.</p>
      </div>
      <div class="pmn-grid">
        <article class="pmn-card">
          <header><span class="section-kicker">Capturas</span><h3>La aplicación</h3></header>
          <div class="pmn-stage">
            ${VIEWS.map(([name, text], i) => `<a href="./img/${name}.webp" target="_blank" rel="noreferrer" class="${i ? "" : "is-active"}" data-view="${i}"><img src="./img/${name}.webp" alt="${text}" width="1200" height="800" loading="lazy" decoding="async"></a>`).join("")}
          </div>
          <p class="pmn-caption" aria-live="polite">${VIEWS[0][1]}</p>
          <div class="pmn-controls">
            <button type="button" class="pmn-arrow" data-move="-1" aria-label="Captura anterior">←</button>
            ${VIEWS.map((_, i) => `<button type="button" class="pmn-dot${i ? "" : " is-active"}" data-dot="${i}" aria-label="Ver captura ${i + 1}"></button>`).join("")}
            <button type="button" class="pmn-arrow" data-move="1" aria-label="Captura siguiente">→</button>
          </div>
        </article>
        <article class="pmn-card">
          <header><span class="section-kicker">Demo web</span><h3>Una cafetería durante 8 horas</h3>
          <p>Cambia cada cuánto llegan los clientes, cuánto tarda atenderlos y cuántas cajas hay. ¿Con cuántas cajas deja de crecer la fila?</p></header>
          <div class="pmn-demo">
            <div>
              <label class="pmn-field"><span>Llega un cliente cada <output id="pmnArriveOut"></output></span><input id="pmnArrive" type="range" min="1" max="10" step="0.5" value="3"></label>
              <label class="pmn-field"><span>Atenderlo toma <output id="pmnServeOut"></output></span><input id="pmnServe" type="range" min="1" max="15" step="0.5" value="5"></label>
              <label class="pmn-field"><span>Cajas abiertas <output id="pmnDesksOut"></output></span><input id="pmnDesks" type="range" min="1" max="4" step="1" value="2"></label>
              <div class="pmn-actions">
                <button type="button" class="pmn-primary" id="pmnRun">Simular</button>
                <button type="button" id="pmnPause">Pausa</button>
                <button type="button" id="pmnSkip">Ver el final</button>
              </div>
              <p class="pmn-status" id="pmnStatus" role="status"></p>
            </div>
            <div>
              <canvas class="pmn-canvas" id="pmnCanvas" role="img" aria-label="Animación de la fila y las cajas"></canvas>
              <dl class="pmn-stats">
                <div><dt>Atendidos</dt><dd id="pmnDone">0</dd></div>
                <div><dt>En la fila</dt><dd id="pmnQueue">0</dd></div>
                <div><dt>Tiempo medio</dt><dd id="pmnMean">0 min</dd></div>
                <div><dt>Uso de cajas</dt><dd id="pmnUse">0 %</dd></div>
              </dl>
            </div>
          </div>
          <p class="pmn-notice"><strong>Alcance:</strong> es una fila sencilla con tiempos exponenciales, hecha para esta página. La app usa su propio motor, con rutas, recursos, turnos, fallas, costos y mucho más. Nada de lo que hagas aquí sale de tu navegador.</p>
        </article>
      </div>`;
  }

  // Capturas ----------------------------------------------------
  function gallery(section) {
    const views = [...section.querySelectorAll("[data-view]")];
    const dots = [...section.querySelectorAll("[data-dot]")];
    const caption = section.querySelector(".pmn-caption");
    let current = 0;
    const show = (index) => {
      current = (index + views.length) % views.length;
      views.forEach((view, i) => view.classList.toggle("is-active", i === current));
      dots.forEach((dot, i) => {
        dot.classList.toggle("is-active", i === current);
        dot.setAttribute("aria-current", String(i === current));
      });
      caption.textContent = VIEWS[current][1];
    };
    dots.forEach((dot, i) => dot.addEventListener("click", () => show(i)));
    section.querySelectorAll("[data-move]").forEach((button) => button.addEventListener("click", () => show(current + Number(button.dataset.move))));
  }

  // Simulación --------------------------------------------------
  function random(seed) {
    return () => {
      seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function simulate(arrive, serve, desks, seed) {
    // Un flujo de azar para llegadas y otro para servicio: cambiar las cajas no cambia a los clientes.
    const a = random(seed);
    const s = random(seed + 7919);
    const free = Array(desks).fill(0);
    const people = [];
    for (let t = 0; t <= TOTAL;) {
      const desk = free.indexOf(Math.min(...free));
      const start = Math.max(t, free[desk]);
      const end = start - serve * Math.log(1 - s());
      free[desk] = end;
      people.push({ t, start, end, desk });
      t -= arrive * Math.log(1 - a());
    }
    return people;
  }

  function demo(section) {
    const get = (id) => section.querySelector("#" + id);
    const canvas = get("pmnCanvas");
    const context = canvas.getContext("2d");
    const inputs = ["pmnArrive", "pmnServe", "pmnDesks"].map(get);
    let people = [];
    let spots = new Map();
    let clock = 0;
    let running = false;
    let last = 0;
    let visible = false;
    let frame = 0;
    let seed = 42;
    let width = 0;
    let height = 0;

    const values = () => inputs.map((input) => Number(input.value));

    function labels() {
      const [arrive, serve, desks] = values();
      get("pmnArriveOut").textContent = `${arrive} min`;
      get("pmnServeOut").textContent = `${serve} min`;
      get("pmnDesksOut").textContent = String(desks);
    }

    function resize() {
      const ratio = Math.min(2, window.devicePixelRatio || 1);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
      spots.clear();
      draw(0);
    }

    function figures() {
      let done = 0;
      let waiting = 0;
      let spent = 0;
      let busy = 0;
      for (const p of people) {
        if (p.t > clock) break;
        if (p.end <= clock) { done += 1; spent += p.end - p.t; }
        else if (p.start > clock) waiting += 1;
        busy += Math.max(0, Math.min(p.end, clock) - p.start);
      }
      return { done, waiting, mean: done ? spent / done : 0, use: clock ? busy / clock / values()[2] : 0 };
    }

    function draw(dt) {
      const desks = values()[2];
      const deskX = width * .7;
      const gap = height / (desks + 1);
      const deskY = (i) => gap * (i + 1);
      const middle = height / 2;
      context.clearRect(0, 0, width, height);
      context.font = "600 12px system-ui, sans-serif";
      context.textAlign = "center";
      const queueX = deskX - 62;
      const rows = 2;
      const step = Math.min(24, (queueX - 26) / (MAX_WAITING / rows));
      context.strokeStyle = "rgba(129, 140, 248, .28)";
      context.setLineDash([4, 6]);
      context.beginPath();
      context.moveTo(8, middle);
      context.lineTo(queueX, middle);
      context.stroke();
      context.setLineDash([]);
      context.fillStyle = "#a9a4d6";
      context.fillText("Fila", queueX - step * 2, middle - 40);
      context.fillText("Salida", width - 28, middle - 22);

      const active = [];
      let place = 0;
      for (const p of people) {
        if (p.t > clock) break;
        if (p.end <= clock) {
          if (clock - p.end < 9) active.push([p, width + 14, middle, "#fb7185"]);
          continue;
        }
        if (p.start <= clock) active.push([p, deskX, deskY(p.desk), "#fb7185"]);
        else {
          if (place < MAX_WAITING) active.push([p, queueX - Math.floor(place / rows) * step, middle + (place % rows ? 11 : -11), "#fbbf24"]);
          place += 1;
        }
      }
      const serving = new Set(active.filter(([p]) => p.start <= clock && p.end > clock).map(([p]) => p.desk));
      for (let i = 0; i < desks; i += 1) {
        const on = serving.has(i);
        context.fillStyle = on ? "rgba(251, 113, 133, .16)" : "rgba(129, 140, 248, .1)";
        context.strokeStyle = on ? "#fb7185" : "#6366f1";
        context.lineWidth = 1.5;
        context.beginPath();
        context.roundRect(deskX - 34, deskY(i) - 22, 68, 44, 9);
        context.fill();
        context.stroke();
        context.fillStyle = "#c9c5ee";
        context.fillText(`Caja ${i + 1}`, deskX, deskY(i) - 28);
      }
      const next = new Map();
      const blend = dt ? 1 - Math.exp(-dt * 9) : 1;
      for (const [p, x, y, color] of active) {
        const spot = spots.get(p) || (dt ? [-12, middle] : [x, y]);
        const now = [spot[0] + (x - spot[0]) * blend, spot[1] + (y - spot[1]) * blend];
        next.set(p, now);
        context.fillStyle = color;
        context.beginPath();
        context.arc(now[0], now[1], 8, 0, Math.PI * 2);
        context.fill();
      }
      spots = next;
      if (place > MAX_WAITING) {
        context.fillStyle = "#fbbf24";
        context.textAlign = "left";
        context.fillText(`+${place - MAX_WAITING} esperando`, 10, middle + 44);
      }
      context.fillStyle = "#a9a4d6";
      context.textAlign = "left";
      const minutes = Math.floor(clock);
      context.fillText(`${String(8 + Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`, 12, 22);

      const f = figures();
      get("pmnDone").textContent = String(f.done);
      get("pmnQueue").textContent = String(f.waiting);
      get("pmnMean").textContent = `${f.mean.toFixed(1)} min`;
      get("pmnUse").textContent = `${Math.round(f.use * 100)} %`;
    }

    function verdict() {
      const [arrive, serve, desks] = values();
      const load = serve / arrive / desks;
      const text = load >= 1
        ? `Llegan más clientes de los que caben en ${desks === 1 ? "una caja" : `${desks} cajas`}: la fila crece todo el día.`
        : load > .7
          ? `Las cajas alcanzan en promedio, con cerca del ${Math.round(load * 100)} % de uso, pero la fila se alarga por ratos.`
          : `Las cajas alcanzan de sobra: con cerca del ${Math.round(load * 100)} % de uso, casi nadie espera.`;
      get("pmnStatus").textContent = text;
    }

    function loop(now) {
      frame = 0;
      if (!running || !visible || document.hidden) return;
      const dt = Math.min(.05, Math.max(0, (now - last) / 1000));
      last = now;
      clock = Math.min(TOTAL, clock + dt * TOTAL / DURATION);
      draw(dt);
      if (clock >= TOTAL) { running = false; button(); return; }
      frame = requestAnimationFrame(loop);
    }

    function resume() {
      if (running && visible && !document.hidden && !frame) {
        last = performance.now();
        frame = requestAnimationFrame(loop);
      }
    }

    function button() {
      get("pmnPause").textContent = running ? "Pausa" : "Continuar";
      get("pmnPause").disabled = !running && clock >= TOTAL;
    }

    function start(newDay) {
      if (newDay) seed += 1;
      const [arrive, serve, desks] = values();
      people = simulate(arrive, serve, desks, seed);
      spots.clear();
      clock = reduced ? TOTAL : 0;
      running = !reduced;
      labels();
      verdict();
      draw(0);
      button();
      resume();
    }

    inputs.forEach((input) => input.addEventListener("input", () => start(false)));
    get("pmnRun").addEventListener("click", () => start(true));
    get("pmnPause").addEventListener("click", () => { running = !running; button(); resume(); });
    get("pmnSkip").addEventListener("click", () => { clock = TOTAL; running = false; spots.clear(); draw(0); button(); });
    document.addEventListener("visibilitychange", resume);
    new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; resume(); }, { threshold: .15 }).observe(canvas);
    new ResizeObserver(resize).observe(canvas);
    start(false);
  }

  // Logo en 3D --------------------------------------------------
  function logo() {
    const image = document.querySelector(".hero-logo-wrap img");
    // El archivo pesa 1.6 MB: solo se baja si la persona no pidió ahorrar datos ni reducir el movimiento.
    if (!image || reduced || navigator.connection?.saveData) return;
    const turning = new Image();
    turning.addEventListener("load", () => {
      image.src = turning.src;
      image.classList.add("pmn-logo-3d");
    });
    const load = () => { turning.src = "./img/logo-3d.webp"; };
    if (document.readyState === "complete") load();
    else window.addEventListener("load", load, { once: true });
  }

  function install() {
    if (document.querySelector("#promodel-next-showcase")) return true;
    const strip = document.querySelector("main > .feature-strip") || document.querySelector("main > .hero");
    if (!strip) return false;
    const section = document.createElement("section");
    section.id = "promodel-next-showcase";
    section.className = "pmn-showcase";
    section.innerHTML = markup();
    strip.insertAdjacentElement("afterend", section);
    const nav = document.querySelector(".site-nav");
    if (nav) {
      const anchor = document.createElement("a");
      anchor.href = "#promodel-next-showcase";
      anchor.textContent = "Demo";
      nav.prepend(anchor);
    }
    gallery(section);
    demo(section);
    logo();
    return true;
  }

  function boot() {
    if (install()) return;
    const root = document.querySelector("#projectPageRoot");
    if (!root) return;
    const observer = new MutationObserver(() => { if (install()) observer.disconnect(); });
    observer.observe(root, { childList: true, subtree: true });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
})();
