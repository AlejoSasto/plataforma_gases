/* Corte 3D de la mina (Plan 27.5). Módulo ES.
   Three.js se importa solo si hay pantalla de tableta o mayor, WebGL y movimiento
   permitido; si no, queda la lista de zonas que ya trae el HTML. */

const THREE_URL = "/static/vendor/three/0.187.0/three.module.min.js";
const POLL_MS = 30000;
const SWAY = (20 * Math.PI) / 180;
const SWAY_PERIOD = 90;
const ELEVATION = (32 * Math.PI) / 180;
const W = 12;
const D = 3;
const H = 1.4;
const ALERT_KEYS = new Set(["actuar", "evacuar"]);
const STATUS_VARS = {
  normal: "--st-normal",
  vigilar: "--st-vigilar",
  actuar: "--st-actuar",
  evacuar: "--st-evacuar",
  sin_datos: "--st-sindatos",
};

let threePromise = null;

function reducedMotion() {
  return (
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    document.documentElement.getAttribute("data-motion") === "reduce"
  );
}

function hasWebGL() {
  try {
    const probe = document.createElement("canvas");
    return !!(probe.getContext("webgl2") || probe.getContext("webgl"));
  } catch (e) {
    return false;
  }
}

function canRun() {
  return window.matchMedia("(min-width: 640px)").matches && !reducedMotion() && hasWebGL();
}

function loadThree() {
  if (!threePromise) threePromise = import(THREE_URL);
  return threePromise;
}

/* Lee un token de color y lo resuelve a RGB con un elemento de prueba. */
function makeColorReader(THREE, host) {
  const probe = document.createElement("span");
  probe.hidden = true;
  host.appendChild(probe);
  const rootStyle = getComputedStyle(document.documentElement);
  function parse(raw) {
    let m = raw.match(/rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/);
    if (m) return [m[1] / 255, m[2] / 255, m[3] / 255];
    m = raw.match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/);
    if (m) return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3])];
    return null;
  }
  return function read(names) {
    for (const name of names) {
      if (!rootStyle.getPropertyValue(name).trim()) continue;
      probe.style.color = "";
      probe.style.color = `var(${name})`;
      const rgb = parse(getComputedStyle(probe).color);
      if (rgb) return new THREE.Color().setRGB(rgb[0], rgb[1], rgb[2], THREE.SRGBColorSpace);
    }
    return new THREE.Color().setRGB(0.5, 0.5, 0.5, THREE.SRGBColorSpace);
  };
}

function decoData() {
  return {
    levels: [
      { key: "superficie", depth: 0 },
      { key: "manto1", depth: 1 },
      { key: "manto2", depth: 2 },
    ],
    zones: [],
    galleries: [],
    worst: "normal",
  };
}

class MineScene {
  constructor(container, THREE) {
    this.el = container;
    this.THREE = THREE;
    this.mode = container.getAttribute("data-mine3d") || "live";
    this.url = container.getAttribute("data-url") || "";
    this.openLabel = container.getAttribute("data-open-label") || "{zona}";
    this.stage = container.querySelector(".mine3d__stage");
    this.labelLayer = container.querySelector(".mine3d__labels");
    this.pins = new Map();
    this.arrows = [];
    this.focus = null;
    this.autoAz = 0;
    this.manualAz = 0;
    this.phase = 0;
    this.zoom = 1;
    this.userZoom = 1;
    this.spin = false;
    this.target = new THREE.Vector3();
    this.baseTarget = new THREE.Vector3();
    this.running = false;
    this.visible = true;
    this.raf = 0;
    this.last = 0;
    this.dragging = null;
    this.zoneIds = "";
    this.readColor = makeColorReader(THREE, container);
  }

  start(data) {
    const THREE = this.THREE;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x000000, 0);
    const canvas = this.renderer.domElement;
    canvas.setAttribute("aria-hidden", "true");
    canvas.setAttribute("role", "presentation");
    this.stage.appendChild(canvas);
    canvas.addEventListener("webglcontextlost", (event) => {
      event.preventDefault();
      this.destroy();
    });

    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100);
    this.scene.add(new THREE.AmbientLight(0xffffff, 1.1));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(-6, 10, 8);
    this.scene.add(sun);
    this.world = new THREE.Group();
    this.scene.add(this.world);

    this.el.classList.add("is-live");
    this.build(data);
    this.resize();
    this.bindEvents();
    this.running = true;
    this.loop(performance.now());
    if (this.mode !== "deco" && this.url) this.poll = window.setInterval(() => this.refresh(), POLL_MS);
  }

  /* ---------- Construcción ---------- */
  build(data) {
    const THREE = this.THREE;
    const color = this.readColor;
    this.clearWorld();
    const levels = (data.levels || []).slice().sort((a, b) => a.depth - b.depth);
    this.levelIndex = new Map(levels.map((lv, i) => [lv.key, i]));
    const n = Math.max(levels.length, 1);
    const surfaceTone = color(["--mine-surface", "--chart-neutral-4", "--border-strong"]);
    const rockTop = color(["--mine-rock-1", "--c-liquen", "--text-2"]);
    const rockDeep = color(["--mine-rock-2", "--c-roca", "--text"]);
    const vegetation = color(["--mine-vegetation", "--chart-neutral-4", "--border-strong"]);
    const galleryTone = color(["--c-musgo", "--accent", "--chart-neutral-4"]);
    this.accent = color(["--accent"]);

    levels.forEach((lv, i) => {
      const t = n > 1 ? (i === 0 ? 0 : (i - 1) / Math.max(n - 2, 1)) : 0;
      const tone = i === 0 ? surfaceTone : rockTop.clone().lerp(rockDeep, t);
      const side = new THREE.MeshStandardMaterial({ color: tone, roughness: 0.9, metalness: 0 });
      const cut = new THREE.MeshStandardMaterial({ color: tone.clone().multiplyScalar(0.82), roughness: 0.95, metalness: 0 });
      const box = new THREE.Mesh(new THREE.BoxGeometry(W, H - 0.06, D), [side, side, side, side, cut, side]);
      box.position.set(0, -i * H, 0);
      this.world.add(box);
    });
    const grass = new THREE.Mesh(
      new THREE.BoxGeometry(W, 0.14, D),
      new THREE.MeshStandardMaterial({ color: vegetation, roughness: 0.85 })
    );
    grass.position.set(0, H / 2 + 0.04, 0);
    this.world.add(grass);
    this.addContourLines(color(["--c-bosque", "--accent"]));

    (data.zones || []).forEach((zone) => {
      const pos = this.zonePosition(zone);
      const key = STATUS_VARS[zone.status] ? zone.status : "sin_datos";
      const pin = this.makePinMesh(key);
      pin.position.copy(pos);
      const haloMat = new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false });
      const halo = new THREE.Mesh(new THREE.RingGeometry(0.28, 0.4, 40), haloMat);
      halo.position.copy(pos).add(new THREE.Vector3(0, 0, 0.07));
      this.world.add(pin, halo);
      const label = this.mode === "deco" ? null : this.makeLabel(zone);
      this.pins.set(String(zone.id), { zone, pin, halo, label, pos, shape: key });
    });

    const tubeMat = new THREE.MeshStandardMaterial({
      color: galleryTone,
      roughness: 0.55,
      metalness: 0.05,
      transparent: true,
      opacity: 0.92,
    });
    const arrowGeo = new THREE.ConeGeometry(0.09, 0.24, 12);
    const arrowMat = new THREE.MeshBasicMaterial({ color: this.accent });
    const galleries = data.galleries && data.galleries.length ? data.galleries : this.decoGalleries(levels);
    galleries.forEach((g, i) => {
      const a = g.fromPos || (this.pins.get(String(g.from)) || {}).pos;
      const b = g.toPos || (this.pins.get(String(g.to)) || {}).pos;
      if (!a || !b) return;
      const mid = a.clone().lerp(b, 0.5);
      mid.y += Math.abs(a.y - b.y) < 0.01 ? 0.28 : 0;
      mid.z += 0.04;
      const curve = new THREE.CatmullRomCurve3([a.clone(), mid, b.clone()]);
      this.world.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 32, 0.07, 8, false), tubeMat));
      const arrow = new THREE.Mesh(arrowGeo, arrowMat);
      this.world.add(arrow);
      this.arrows.push({ arrow, curve, t: (i * 0.37) % 1 });
    });

    const centerY = (-(n - 1) * H) / 2;
    this.baseTarget.set(0, centerY, 0);
    this.target.copy(this.baseTarget);
    this.viewH = n * H + D * Math.sin(ELEVATION) + 1.4;
    this.viewW = W + 1.6;
    this.zoneIds = Array.from(this.pins.keys()).sort().join(",");
    this.applyStatus(data);
  }

  zonePosition(zone) {
    const i = this.levelIndex.has(zone.level) ? this.levelIndex.get(zone.level) : 1;
    const x = -W / 2 + 0.9 + Math.min(Math.max(Number(zone.x) || 0.5, 0), 1) * (W - 1.8);
    return new this.THREE.Vector3(x, -i * H, D / 2 + 0.06);
  }

  addContourLines(lineColor) {
    const THREE = this.THREE;
    const mat = new THREE.LineBasicMaterial({
      color: lineColor,
      transparent: true,
      opacity: 0.35,
    });
    for (let i = 1; i <= 4; i += 1) {
      const rx = 1.2 + i * 1.35;
      const rz = 0.45 + i * 0.28;
      const pts = [];
      for (let a = 0; a <= 64; a += 1) {
        const t = (a / 64) * Math.PI * 2;
        pts.push(new THREE.Vector3(Math.cos(t) * rx, H / 2 + 0.12, Math.sin(t) * rz));
      }
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      this.world.add(new THREE.Line(geo, mat));
    }
  }

  makePinMesh(status) {
    const THREE = this.THREE;
    const mat = new THREE.MeshStandardMaterial({ roughness: 0.45, metalness: 0.08 });
    let geo;
    if (status === "evacuar") {
      geo = new THREE.OctahedronGeometry(0.28, 0);
    } else if (status === "vigilar" || status === "actuar") {
      geo = new THREE.ConeGeometry(0.26, 0.42, 3);
    } else if (status === "sin_datos") {
      geo = new THREE.TorusGeometry(0.2, 0.05, 8, 24);
    } else {
      geo = new THREE.SphereGeometry(0.22, 20, 16);
    }
    const mesh = new THREE.Mesh(geo, mat);
    if (status === "vigilar" || status === "actuar") mesh.rotation.x = Math.PI;
    if (status === "sin_datos") mesh.rotation.x = Math.PI / 2;
    return mesh;
  }

  decoGalleries(levels) {
    const V = this.THREE.Vector3;
    const out = [];
    levels.forEach((lv, i) => {
      if (i === 0) return;
      const y = -i * H;
      out.push({ fromPos: new V(-W / 2 + 1, y, D / 2 + 0.06), toPos: new V(W / 2 - 1, y, D / 2 + 0.06) });
      out.push({ fromPos: new V(-W / 2 + 1.6 + i, y + H, D / 2 + 0.06), toPos: new V(-W / 2 + 1.6 + i, y, D / 2 + 0.06) });
    });
    return out;
  }

  makeLabel(zone) {
    const tag = this.mode === "sala" ? "span" : "a";
    const label = document.createElement(tag);
    label.className = "mine3d__label";
    const cleanName = (zone.name || "").trim() && (zone.name || "").toLowerCase() !== "nan"
      ? zone.name
      : "—";
    if (tag === "a") {
      label.href = zone.href || "#";
      label.setAttribute("aria-label", this.openLabel.replace("{zona}", cleanName));
    }
    const icon = document.createElement("span");
    icon.className = "mine3d__icon";
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = cleanName;
    const reading = document.createElement("span");
    reading.className = "reading";
    reading.textContent = zone.reading || "";
    label.append(icon, name, reading);
    this.labelLayer.appendChild(label);
    return label;
  }

  /* ---------- Estado (solo colores y textos; no reconstruye) ---------- */
  applyStatus(data) {
    let focus = null;
    for (const entry of this.pins.values()) {
      const zone = (data.zones || []).find((z) => String(z.id) === String(entry.zone.id)) || entry.zone;
      entry.zone = zone;
      const key = STATUS_VARS[zone.status] ? zone.status : "sin_datos";
      const tone = this.readColor([STATUS_VARS[key]]);
      entry.pin.material.color.copy(tone);
      entry.pin.material.emissive.copy(tone).multiplyScalar(0.25);
      entry.halo.material.color.copy(tone);
      entry.alert = ALERT_KEYS.has(key);
      if (entry.alert && (!focus || key === "evacuar")) focus = entry;
      if (entry.label) {
        const cleanName = (zone.name || "").trim() && (zone.name || "").toLowerCase() !== "nan"
          ? zone.name
          : "—";
        entry.label.className = `mine3d__label st-${key}`;
        entry.label.querySelector(".name").textContent = cleanName;
        entry.label.querySelector(".reading").textContent = zone.reading || "";
        const tpl = this.el.querySelector(`template[data-icon="${key}"]`);
        const slot = entry.label.querySelector(".mine3d__icon");
        slot.replaceChildren(tpl ? tpl.content.cloneNode(true) : document.createTextNode(""));
      }
      if (entry.shape !== key) {
        const next = this.makePinMesh(key);
        next.position.copy(entry.pos);
        next.material.color.copy(tone);
        next.material.emissive.copy(tone).multiplyScalar(0.25);
        this.world.remove(entry.pin);
        if (entry.pin.geometry) entry.pin.geometry.dispose();
        if (entry.pin.material) entry.pin.material.dispose();
        this.world.add(next);
        entry.pin = next;
        entry.shape = key;
      }
    }
    for (const entry of this.pins.values()) {
      if (entry.label) entry.label.classList.toggle("is-focus", entry === focus);
    }
    this.focus = focus;
    if (this.mode !== "deco") {
      this.el.setAttribute("data-worst", data.worst || "normal");
      if (window.PG && PG.motion && PG.motion.syncAlert) PG.motion.syncAlert();
    }
  }

  async refresh() {
    if (document.visibilityState === "hidden") return;
    try {
      const res = await fetch(this.url, { credentials: "same-origin", headers: { Accept: "application/json" } });
      if (!res.ok) return;
      const data = await res.json();
      const ids = (data.zones || []).map((z) => String(z.id)).sort().join(",");
      if (ids !== this.zoneIds) this.build(data);
      else this.applyStatus(data);
    } catch (e) {
      /* se conserva la última vista buena */
    }
  }

  /* ---------- Cámara, tamaño y eventos ---------- */
  resize() {
    const w = this.stage.clientWidth || this.el.clientWidth;
    const h = this.stage.clientHeight || this.el.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.width = w;
    const aspect = w / h;
    let halfH = this.viewH / 2;
    if (this.viewW / aspect > this.viewH) halfH = this.viewW / aspect / 2;
    const halfW = halfH * aspect;
    Object.assign(this.camera, { left: -halfW, right: halfW, top: halfH, bottom: -halfH });
    this.camera.updateProjectionMatrix();
  }

  bindEvents() {
    this.onResize = () => this.resize();
    this.ro = new ResizeObserver(this.onResize);
    this.ro.observe(this.el);
    this.io = new IntersectionObserver((entries) => {
      this.visible = entries.some((e) => e.isIntersecting);
      this.wake();
    });
    this.io.observe(this.el);
    this.onVisibility = () => this.wake();
    document.addEventListener("visibilitychange", this.onVisibility);
    if (this.mode !== "live") return;
    this.onDown = (event) => {
      if (event.button !== 0 || event.target.closest(".mine3d__label")) return;
      this.dragging = { x: event.clientX, az: this.manualAz };
      this.stage.setPointerCapture(event.pointerId);
    };
    this.onMove = (event) => {
      if (!this.dragging) return;
      const delta = ((event.clientX - this.dragging.x) / Math.max(this.width, 1)) * SWAY * 2;
      this.manualAz = Math.max(-SWAY * 2, Math.min(SWAY * 2, this.dragging.az + delta));
    };
    this.onUp = () => { this.dragging = null; };
    this.stage.addEventListener("pointerdown", this.onDown);
    this.stage.addEventListener("pointermove", this.onMove);
    this.stage.addEventListener("pointerup", this.onUp);
    this.stage.addEventListener("pointercancel", this.onUp);
    const targetSel = this.el.getAttribute("data-zone-target");
    if (targetSel && this.labelLayer) {
      this.onLabelClick = (event) => {
        const label = event.target.closest(".mine3d__label");
        if (!label || label.tagName !== "A") return;
        const entry = [...this.pins.values()].find((item) => item.label === label);
        if (!entry || !entry.zone) return;
        event.preventDefault();
        if (window.htmx) {
          htmx.ajax("GET", `/fragmentos/zona/${entry.zone.id}`, { target: targetSel, swap: "innerHTML" });
        }
      };
      this.labelLayer.addEventListener("click", this.onLabelClick);
    }
    this.bindControls();
  }

  bindControls() {
    const spinBtn = this.el.querySelector("[data-mine-spin]");
    const zoomIn = this.el.querySelector("[data-mine-zoom-in]");
    const zoomOut = this.el.querySelector("[data-mine-zoom-out]");
    const reset = this.el.querySelector("[data-mine-reset]");
    const view2d = this.el.querySelector("[data-mine-2d]");
    if (spinBtn) {
      spinBtn.addEventListener("click", () => {
        this.spin = !this.spin;
        spinBtn.setAttribute("aria-pressed", this.spin ? "true" : "false");
        const on = this.el.getAttribute("data-label-spin-on") || "Dejar de girar";
        const off = this.el.getAttribute("data-label-spin") || "Girar";
        spinBtn.setAttribute("aria-label", this.spin ? on : off);
        spinBtn.setAttribute("title", this.spin ? on : off);
      });
    }
    if (zoomIn) {
      zoomIn.addEventListener("click", () => {
        this.userZoom = Math.min(2.4, this.userZoom + 0.2);
      });
    }
    if (zoomOut) {
      zoomOut.addEventListener("click", () => {
        this.userZoom = Math.max(0.7, this.userZoom - 0.2);
      });
    }
    if (reset) {
      reset.addEventListener("click", () => {
        this.userZoom = 1;
        this.manualAz = 0;
        this.autoAz = 0;
        this.phase = 0;
        this.focus = null;
        this.target.copy(this.baseTarget);
      });
    }
    if (view2d) {
      view2d.addEventListener("click", () => {
        this.el.classList.add("is-list");
        this.el.classList.remove("is-live");
        this.destroy();
      });
    }
  }

  wake() {
    const should = this.visible && document.visibilityState !== "hidden";
    if (should && !this.running && this.renderer) {
      this.running = true;
      this.last = 0;
      this.loop(performance.now());
    } else if (!should) {
      this.running = false;
      window.cancelAnimationFrame(this.raf);
    }
  }

  loop(ts) {
    if (!this.running) return;
    this.raf = window.requestAnimationFrame((t) => this.loop(t));
    // El primer cuadro puede traer una marca anterior a this.last: nunca retroceder.
    const dt = this.last ? Math.max(0, Math.min((ts - this.last) / 1000, 0.1)) : 0;
    this.last = ts;
    const THREE = this.THREE;
    const pageAlert = document.documentElement.getAttribute("data-alert") === "on";
    const calm = reducedMotion();

    if (this.focus && this.mode !== "deco") {
      this.autoAz += (0 - this.autoAz) * Math.min(1, dt * 3);
      this.manualAz += (0 - this.manualAz) * Math.min(1, dt * 3);
      this.zoom += (1.7 * this.userZoom - this.zoom) * Math.min(1, dt * 2.5);
      this.target.lerp(this.focus.pos, Math.min(1, dt * 2.5));
    } else {
      if (this.spin && !calm && !pageAlert && !this.dragging) {
        this.phase += dt;
        this.autoAz = SWAY * Math.sin((2 * Math.PI * this.phase) / SWAY_PERIOD);
      } else if (!this.spin) {
        this.autoAz += (0 - this.autoAz) * Math.min(1, dt * 2);
      }
      if (!this.dragging) this.manualAz *= 1 - Math.min(1, dt * 0.6);
      this.zoom += (this.userZoom - this.zoom) * Math.min(1, dt * 2.5);
      this.target.lerp(this.baseTarget, Math.min(1, dt * 2.5));
    }

    const az = Math.max(-SWAY, Math.min(SWAY, this.autoAz + this.manualAz));
    const dist = 30;
    this.camera.position.set(
      this.target.x + Math.sin(az) * Math.cos(ELEVATION) * dist,
      this.target.y + Math.sin(ELEVATION) * dist,
      this.target.z + Math.cos(az) * Math.cos(ELEVATION) * dist
    );
    this.camera.lookAt(this.target);
    if (Math.abs(this.camera.zoom - this.zoom) > 1e-3) {
      this.camera.zoom = this.zoom;
      this.camera.updateProjectionMatrix();
    }

    const beat = (ts % 1600) / 1600;
    for (const entry of this.pins.values()) {
      if (entry.alert) {
        const s = calm ? 1.2 : 1 + beat * 0.8;
        entry.halo.scale.set(s, s, 1);
        entry.halo.material.opacity = calm ? 0.35 : 0.6 * (1 - beat);
      } else {
        entry.halo.material.opacity = 0;
      }
    }
    if (!calm && !pageAlert) {
      const up = new THREE.Vector3(0, 1, 0);
      for (const item of this.arrows) {
        item.t = (item.t + dt / 6) % 1;
        item.arrow.position.copy(item.curve.getPointAt(item.t));
        item.arrow.quaternion.setFromUnitVectors(up, item.curve.getTangentAt(item.t).normalize());
      }
    } else if (this.arrows.length && !this.arrowsPlaced) {
      const up = new THREE.Vector3(0, 1, 0);
      for (const item of this.arrows) {
        item.arrow.position.copy(item.curve.getPointAt(item.t));
        item.arrow.quaternion.setFromUnitVectors(up, item.curve.getTangentAt(item.t).normalize());
      }
      this.arrowsPlaced = true;
    }

    this.renderer.render(this.scene, this.camera);
    this.placeLabels();
  }

  placeLabels() {
    if (!this.labelLayer) return;
    const w = this.renderer.domElement.clientWidth;
    const h = this.renderer.domElement.clientHeight;
    const v = new this.THREE.Vector3();
    for (const entry of this.pins.values()) {
      if (!entry.label) continue;
      v.copy(entry.pos).project(this.camera);
      const x = ((v.x + 1) / 2) * w;
      const y = ((1 - v.y) / 2) * h;
      const scale = entry.label.classList.contains("is-focus") ? 1.12 : 1;
      entry.label.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -135%) scale(${scale})`;
    }
  }

  clearWorld() {
    if (!this.world) return;
    this.world.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      const mats = Array.isArray(obj.material) ? obj.material : obj.material ? [obj.material] : [];
      mats.forEach((m) => m.dispose());
    });
    this.world.clear();
    for (const entry of this.pins.values()) if (entry.label) entry.label.remove();
    this.pins.clear();
    this.arrows = [];
    this.arrowsPlaced = false;
  }

  destroy() {
    this.running = false;
    window.cancelAnimationFrame(this.raf);
    window.clearInterval(this.poll);
    if (this.ro) this.ro.disconnect();
    if (this.io) this.io.disconnect();
    document.removeEventListener("visibilitychange", this.onVisibility);
    this.clearWorld();
    if (this.renderer) {
      this.renderer.dispose();
      this.renderer.domElement.remove();
      this.renderer = null;
    }
    this.el.classList.remove("is-live");
    this.el.removeAttribute("data-worst");
    delete this.el.__mine3d;
  }
}

async function mount(container) {
  if (container.__mine3d || container.__mine3dPending) return;
  if (!canRun()) return;
  container.__mine3dPending = true;
  try {
    const mode = container.getAttribute("data-mine3d") || "live";
    let data = decoData();
    if (mode !== "deco") {
      const url = container.getAttribute("data-url");
      if (!url) return;
      const res = await fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } });
      if (!res.ok) return;
      data = await res.json();
      if (!data.zones || !data.zones.length) return;
    }
    const THREE = await loadThree();
    if (!document.contains(container)) return;
    const scene = new MineScene(container, THREE);
    container.__mine3d = scene;
    live.add(container);
    scene.start(data);
  } catch (e) {
    if (container.__mine3d) container.__mine3d.destroy();
  } finally {
    container.__mine3dPending = false;
  }
}

const live = new Set();

function destroy(container) {
  if (container.__mine3d) container.__mine3d.destroy();
  live.delete(container);
}

function mountAll(scope) {
  const root = scope && scope.querySelectorAll ? scope : document;
  if (root.matches && root.matches("[data-mine3d]")) mount(root);
  root.querySelectorAll("[data-mine3d]").forEach(mount);
}

/* Si htmx reemplaza el contenedor, se libera la escena. */
const watcher = new MutationObserver(() => {
  for (const el of Array.from(live)) if (!document.contains(el)) destroy(el);
});

function boot() {
  mountAll(document);
  watcher.observe(document.body, { childList: true, subtree: true });
  document.body.addEventListener("htmx:afterSwap", (event) => mountAll(event.detail && event.detail.target));
  document.addEventListener("vigia:motion", () => {
    if (reducedMotion()) Array.from(live).forEach(destroy);
    else mountAll(document);
  });
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
