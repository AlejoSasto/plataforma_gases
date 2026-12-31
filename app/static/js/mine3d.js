/* Corte 3D de la mina (Plan 27.5; mina en movimiento, 36.0.6). Módulo ES.
   Three.js se importa solo si hay pantalla de tableta o mayor, WebGL y movimiento
   permitido; si no, queda la lista de zonas que ya trae el HTML. */

const THREE_URL = "/static/vendor/three/0.187.0/three.module.min.js";
const POLL_MS = 30000;
const W = 12; // ancho del corte
const D = 3; // fondo
const STEP = 1.75; // de un nivel al siguiente
const GALLERY = 1.05; // alto de la galería
const SHAFT_X = -W / 2 + 0.95;
const HOME = { az: 0.38, el: 0.3 };
const MAX_AZ = 1.15;
const MIN_EL = 0.05;
const MAX_EL = 1.1;
const SWAY = 0.22;
const SWAY_PERIOD = 28;
/* Cuánta nube y qué tan rápido late cada estado. */
const GAS_POWER = { sin_datos: 0, normal: 0.05, vigilar: 0.4, actuar: 0.7, evacuar: 1 };
const STATUS_VARS = {
  normal: "--st-normal",
  vigilar: "--st-vigilar",
  actuar: "--st-actuar",
  evacuar: "--st-evacuar",
  sin_datos: "--st-sindatos",
};

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

/* Azar repetible: la mina se ve igual en cada visita. */
function pseudo(n) {
  const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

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
    this.stations = new Map();
    this.movers = [];
    /* Cámara en órbita: az gira, el inclina, dist acerca. Los valores «to» son el destino. */
    this.view = { az: HOME.az, el: HOME.el, zoom: 1 };
    this.to = { az: HOME.az, el: HOME.el, zoom: 1 };
    this.sway = true;
    this.phase = 0;
    this.time = 0;
    this.hover = null;
    this.running = false;
    this.visible = true;
    this.raf = 0;
    this.last = 0;
    this.dragging = null;
    this.stationIds = "";
    this.readColor = makeColorReader(THREE, container);
  }

  start(data) {
    const THREE = this.THREE;
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    const canvas = this.renderer.domElement;
    canvas.setAttribute("aria-hidden", "true");
    canvas.setAttribute("role", "presentation");
    this.stage.appendChild(canvas);
    canvas.addEventListener("webglcontextlost", (event) => {
      event.preventDefault();
      this.destroy();
    });

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(30, 1, 0.1, 200);
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x8a9a92, 2.4));
    const sun = new THREE.DirectionalLight(0xffffff, 2.8);
    sun.position.set(-7, 12, 11);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 8, bottom: -10, near: 1, far: 40 });
    sun.shadow.bias = -0.0008;
    sun.shadow.normalBias = 0.03;
    this.scene.add(sun);
    this.world = new THREE.Group();
    this.scene.add(this.world);
    this.raycaster = new THREE.Raycaster();

    this.el.classList.add("is-live");
    this.build(data);
    this.resize();
    this.bindEvents();
    this.running = true;
    this.loop(performance.now());
    if (this.mode !== "deco" && this.url) this.poll = window.setInterval(() => this.refresh(), POLL_MS);
  }

  /* ---------- Construcción ---------- */
  material(color, extra) {
    return new this.THREE.MeshStandardMaterial(Object.assign({ color, roughness: 0.9, metalness: 0 }, extra || {}));
  }

  mesh(geometry, material, x, y, z, parent) {
    const mesh = new this.THREE.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    (parent || this.world).add(mesh);
    return mesh;
  }

  build(data) {
    const THREE = this.THREE;
    const color = this.readColor;
    this.clearWorld();
    this.data = data;
    const levels = (data.levels || []).slice().sort((a, b) => a.depth - b.depth);
    this.levelIndex = new Map(levels.map((lv, i) => [lv.key, i]));
    this.depth = Math.max(levels.length - 1, 1);
    const tone = {
      grass: color(["--mine-vegetation", "--c-bosque"]),
      rockTop: color(["--mine-rock-1", "--c-frailejon"]),
      rockDeep: color(["--mine-rock-2", "--c-liquen"]),
      dark: color(["--c-roca"]),
      wood: color(["--data-4"]),
      steel: color(["--chart-neutral-4"]),
      light: color(["--st-vigilar"]),
      air: color(["--chart-neutral-2"]),
      accent: color(["--accent"]),
    };
    this.tone = tone;

    this.buildGround(tone);
    for (let i = 1; i <= this.depth; i += 1) this.buildGallery(i, tone);
    this.buildShaft(tone);
    this.buildFan(tone);
    this.buildSurface(tone);
    this.placeStations(data);

    this.center = new THREE.Vector3(0, -this.depth * STEP * 0.5 + 0.55, 0);
    /* De fondo en el ingreso: arriba, para no pasar por detrás del texto. */
    if (this.mode === "deco") this.center.y -= 1.6;
    this.stationIds = this.idsOf(data);
    this.applyStatus(data);
  }

  /* Terreno en capas; la cara del frente queda abierta para ver las galerías. */
  buildGround(tone) {
    const THREE = this.THREE;
    const total = this.depth * STEP + 0.5;
    const back = new THREE.BoxGeometry(W, total, D / 2);
    this.mesh(back, this.material(tone.rockDeep.clone().multiplyScalar(0.8)), 0, -total / 2, -D / 4);
    for (let i = 1; i <= this.depth; i += 1) {
      const t = this.depth > 1 ? (i - 1) / (this.depth - 1) : 0;
      const rock = tone.rockTop.clone().lerp(tone.rockDeep, t);
      const roof = STEP - GALLERY;
      this.mesh(new THREE.BoxGeometry(W, roof, D / 2), this.material(rock), 0, -(i - 1) * STEP - roof / 2, D / 4);
      /* Vetas de carbón */
      const seam = this.material(tone.dark, { roughness: 0.5 });
      this.mesh(new THREE.BoxGeometry(W + 0.01, 0.07, D / 2 + 0.01), seam, 0, -(i - 1) * STEP - roof * 0.62, D / 4);
      /* Piedras sueltas sobre el corte, siempre en el mismo sitio. */
      for (let k = 0; k < 16; k += 1) {
        const r = 0.05 + pseudo(i * 31 + k) * 0.09;
        const stone = this.mesh(
          new THREE.DodecahedronGeometry(r, 0),
          this.material(rock.clone().multiplyScalar(0.8 + pseudo(k * 7 + i) * 0.4)),
          (pseudo(k + i * 17) - 0.5) * (W - 0.5),
          -(i - 1) * STEP - 0.12 - pseudo(k * 3 + i * 5) * (roof - 0.24),
          D / 2
        );
        stone.rotation.set(k, k * 2, 0);
      }
    }
    this.mesh(new THREE.BoxGeometry(W, 0.5, D / 2), this.material(tone.rockDeep), 0, -this.depth * STEP - 0.25, D / 4);
    this.mesh(new THREE.BoxGeometry(W + 0.06, 0.16, D + 0.06), this.material(tone.grass), 0, 0.08, 0);
  }

  buildGallery(i, tone) {
    const THREE = this.THREE;
    const floor = this.floorOf(i);
    const wood = this.material(tone.wood);
    const steel = this.material(tone.steel, { metalness: 0.6, roughness: 0.4 });
    const post = new THREE.BoxGeometry(0.09, GALLERY, 0.09);
    const beam = new THREE.BoxGeometry(0.1, 0.09, D / 2);
    const lamp = new THREE.SphereGeometry(0.055, 10, 8);
    const glow = new THREE.MeshBasicMaterial({ color: tone.light });
    for (let x = -W / 2 + 0.3; x <= W / 2 - 0.2; x += 1.5) {
      this.mesh(post, wood, x, floor + GALLERY / 2, 0.08);
      this.mesh(beam, wood, x, floor + GALLERY - 0.05, D / 4);
      const bulb = new THREE.Mesh(lamp, glow);
      bulb.position.set(x + 0.75, floor + GALLERY - 0.1, 0.35);
      this.world.add(bulb);
    }
    const light = new THREE.PointLight(tone.light, 5, 7, 1.6);
    light.position.set(i % 2 ? 1.5 : -1.5, floor + GALLERY - 0.15, 0.9);
    this.world.add(light);
    /* Rieles y traviesas */
    const rail = new THREE.BoxGeometry(W - 1.6, 0.04, 0.04);
    [0.62, 0.98].forEach((z) => this.mesh(rail, steel, 0.6, floor + 0.05, z));
    const tie = new THREE.BoxGeometry(0.08, 0.03, 0.56);
    for (let x = -W / 2 + 1.6; x <= W / 2 - 0.3; x += 0.4) this.mesh(tie, wood, x, floor + 0.02, 0.8);
    this.addCart(i, floor, tone, steel);
    this.addAir(i, floor, tone);
  }

  addCart(i, floor, tone, steel) {
    const THREE = this.THREE;
    const cart = new THREE.Group();
    this.mesh(new THREE.BoxGeometry(0.62, 0.26, 0.42), this.material(tone.accent, { metalness: 0.3, roughness: 0.5 }), 0, 0.27, 0, cart);
    for (let k = 0; k < 7; k += 1) {
      this.mesh(new THREE.DodecahedronGeometry(0.1, 0), this.material(tone.dark, { roughness: 0.4 }), (k - 3) * 0.08, 0.42 + (k % 2) * 0.04, ((k % 3) - 1) * 0.1, cart);
    }
    const wheels = [];
    [-0.2, 0.2].forEach((x) => [-0.18, 0.18].forEach((z) => {
      const wheel = this.mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.04, 14), steel, x, 0.1, z, cart);
      wheel.rotation.x = Math.PI / 2;
      wheels.push(wheel);
    }));
    cart.position.set(0, floor + 0.02, 0.8);
    this.world.add(cart);
    const from = -W / 2 + 2;
    const to = W / 2 - 0.9;
    this.movers.push((time) => {
      /* Va, se detiene, vuelve. */
      const t = (Math.sin(time * 0.22 + i * 2.1) * 1.15);
      const x = from + ((Math.max(-1, Math.min(1, t)) + 1) / 2) * (to - from);
      wheels.forEach((w) => { w.rotation.y -= (x - cart.position.x) / 0.08; });
      cart.position.x = x;
    });
  }

  /* Aire que recorre la galería hacia el pozo. */
  addAir(i, floor, tone) {
    const THREE = this.THREE;
    const n = 46;
    const seeds = Array.from({ length: n }, (_v, k) => [pseudo(k + i * 11), pseudo(k * 5 + i), pseudo(k * 9 + i)]);
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(n * 3);
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const points = new THREE.Points(geo, new THREE.PointsMaterial({ color: tone.air, size: 0.06, transparent: true, opacity: 0.75, depthWrite: false }));
    points.frustumCulled = false;
    this.world.add(points);
    this.movers.push((time) => {
      seeds.forEach((s, k) => {
        const run = (s[0] + time * (0.035 + s[1] * 0.02)) % 1;
        pos[k * 3] = W / 2 - 0.2 - run * (W - 1);
        pos[k * 3 + 1] = floor + 0.18 + s[2] * (GALLERY - 0.35) + Math.sin(time + k) * 0.03;
        pos[k * 3 + 2] = 0.2 + s[1] * (D / 2 - 0.3);
      });
      geo.attributes.position.needsUpdate = true;
    });
  }

  /* Pozo con castillete, polea y jaula que sube y baja. */
  buildShaft(tone) {
    const THREE = this.THREE;
    const x = SHAFT_X;
    const bottom = this.floorOf(this.depth);
    const steel = this.material(tone.steel, { metalness: 0.6, roughness: 0.4 });
    const height = -bottom;
    this.mesh(new THREE.BoxGeometry(0.95, height, 0.06), this.material(tone.dark), x, bottom + height / 2, D / 2 + 0.02);
    [-0.45, 0.45].forEach((dx) => this.mesh(new THREE.BoxGeometry(0.07, height, 0.07), steel, x + dx, bottom + height / 2, D / 2 + 0.12));
    const top = 1.75;
    const leg = (dx, dz) => {
      const a = new THREE.Vector3(x + dx, 0.16, D / 2 - 0.3 + dz);
      const b = new THREE.Vector3(x + dx * 0.25, top, D / 2 - 0.3);
      const bar = this.mesh(new THREE.CylinderGeometry(0.04, 0.05, a.distanceTo(b), 8), steel, 0, 0, 0);
      bar.position.copy(a).lerp(b, 0.5);
      bar.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    };
    [-0.6, 0.6].forEach((dx) => [-0.5, 0.4].forEach((dz) => leg(dx, dz)));
    const wheel = new THREE.Group();
    this.mesh(new THREE.TorusGeometry(0.28, 0.035, 8, 28), steel, 0, 0, 0, wheel);
    for (let k = 0; k < 3; k += 1) {
      this.mesh(new THREE.BoxGeometry(0.54, 0.03, 0.03), steel, 0, 0, 0, wheel).rotation.z = (k * Math.PI) / 3;
    }
    wheel.position.set(x, top + 0.12, D / 2 + 0.12);
    this.world.add(wheel);
    const cage = this.mesh(new THREE.BoxGeometry(0.6, 0.55, 0.2), this.material(tone.light, { roughness: 0.5 }), x, 0, D / 2 + 0.14);
    const rope = this.mesh(new THREE.CylinderGeometry(0.015, 0.015, 1, 6), steel, x, 0, D / 2 + 0.14);
    this.movers.push((time) => {
      const t = (1 - Math.cos(time * 0.35)) / 2;
      const y = 0.45 + t * (bottom - 0.12);
      wheel.rotation.z = y * 3.5;
      cage.position.y = y;
      rope.scale.y = top - y;
      rope.position.y = (top + y) / 2;
    });
  }

  buildFan(tone) {
    const THREE = this.THREE;
    const steel = this.material(tone.steel, { metalness: 0.5, roughness: 0.4 });
    const fan = new THREE.Group();
    fan.position.set(W / 2 - 1.1, 0.72, D / 2 - 0.7);
    this.world.add(fan);
    this.mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.45, 28, 1, true), this.material(tone.accent, { side: THREE.DoubleSide, metalness: 0.3 }), 0, 0, 0, fan).rotation.x = Math.PI / 2;
    const blades = new THREE.Group();
    for (let k = 0; k < 5; k += 1) {
      const blade = this.mesh(new THREE.BoxGeometry(0.42, 0.15, 0.02), steel, 0.23, 0, 0, new THREE.Group());
      blade.rotation.x = 0.5;
      blade.parent.rotation.z = (k * Math.PI * 2) / 5;
      blades.add(blade.parent);
    }
    this.mesh(new THREE.SphereGeometry(0.08, 12, 10), steel, 0, 0, 0, blades);
    fan.add(blades);
    this.movers.push((_time, dt) => { blades.rotation.z -= dt * 6; });
  }

  buildSurface(tone) {
    const THREE = this.THREE;
    const wall = this.material(tone.steel);
    this.mesh(new THREE.BoxGeometry(1.5, 0.7, 0.9), wall, -1.2, 0.5, -0.4);
    const roof = this.mesh(new THREE.ConeGeometry(1.15, 0.45, 4), this.material(tone.accent), -1.2, 1.07, -0.4);
    roof.rotation.y = Math.PI / 4;
    roof.scale.set(1, 1, 0.68);
    for (let k = 0; k < 11; k += 1) {
      const x = -W / 2 + 0.5 + pseudo(k * 13 + 1) * (W - 1);
      const s = 0.7 + pseudo(k + 40) * 0.6;
      const z = -D / 2 + 0.3 + pseudo(k * 7) * 0.7;
      this.mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.25, 6), this.material(tone.wood), x, 0.26, z);
      const crown = this.mesh(new THREE.ConeGeometry(0.24 * s, 0.75 * s, 8), this.material(tone.grass.clone().multiplyScalar(1.15)), x, 0.32 + 0.38 * s, z);
      this.movers.push((time) => { crown.rotation.z = Math.sin(time * 0.9 + k) * 0.035; });
    }
  }

  floorOf(level) {
    return -level * STEP;
  }

  /* ---------- Estaciones: un gas por punto, o una zona por punto si hay muchas ---------- */
  itemsOf(data) {
    const zones = data.zones || [];
    if (zones.length > 2) {
      return zones.map((z) => ({ id: `z${z.id}`, zone: z.id, level: z.level, label: z.name, status: z.status, reading: z.reading, href: z.href }));
    }
    return zones.flatMap((z) =>
      (z.gases && z.gases.length ? z.gases : [{ code: z.name, status: z.status, reading: z.reading, href: z.href }]).map((g) => ({
        id: `z${z.id}-${g.code}`,
        zone: z.id,
        sensor: g.sensor_id,
        label: g.code,
        title: g.name || g.code,
        status: g.status,
        reading: g.reading,
        href: g.href,
      }))
    );
  }

  idsOf(data) {
    return this.itemsOf(data).map((s) => s.id).sort().join(",");
  }

  placeStations(data) {
    const items = this.itemsOf(data);
    /* Sin ubicación registrada, se reparten por las galerías solo para que se lean bien. */
    const rows = Array.from({ length: this.depth }, () => []);
    items.forEach((item, k) => rows[k % this.depth].push(item));
    rows.forEach((row, r) => {
      row.forEach((item, k) => {
        const x = -W / 2 + 2.6 + ((k + 0.5) / row.length) * (W - 3.2) + (r % 2 ? 0.35 : -0.35);
        this.addStation(item, new this.THREE.Vector3(x, this.floorOf(r + 1), 0.32));
      });
    });
  }

  addStation(item, base) {
    const THREE = this.THREE;
    const group = new THREE.Group();
    group.position.copy(base);
    this.world.add(group);
    const steel = this.material(this.tone.steel, { metalness: 0.5, roughness: 0.4 });
    this.mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.42, 8), steel, 0, 0.21, 0, group);
    const lampMat = new THREE.MeshStandardMaterial({ roughness: 0.3, emissiveIntensity: 1.4 });
    const lamp = this.mesh(new THREE.SphereGeometry(0.15, 22, 16), lampMat, 0, 0.5, 0, group);
    const ringMat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.2, 0.25, 40), ringMat);
    ring.position.set(0, 0.5, 0.12);
    group.add(ring);
    const n = 40;
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(n * 3);
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const gasMat = new THREE.PointsMaterial({ size: 0.13, transparent: true, depthWrite: false });
    const gas = new THREE.Points(geo, gasMat);
    gas.frustumCulled = false;
    group.add(gas);
    /* Blanco invisible y amplio para acertar con el dedo o el ratón. */
    const target = new THREE.Mesh(new THREE.BoxGeometry(0.9, GALLERY, 0.8), new THREE.MeshBasicMaterial({ visible: false }));
    target.position.set(0, GALLERY / 2, 0.2);
    group.add(target);
    const station = { item, group, lamp, ring, gas, pos, target, power: 0, scale: 1, anchor: base.clone().add(new THREE.Vector3(0, 0.72, 0.1)) };
    target.userData.station = station;
    station.label = this.mode === "deco" ? null : this.makeLabel(item);
    if (station.label) {
      station.label.addEventListener("pointerenter", () => { this.hover = station; });
      station.label.addEventListener("pointerleave", () => { if (this.hover === station) this.hover = null; });
    }
    this.stations.set(item.id, station);
  }

  makeLabel(item) {
    const label = document.createElement("a");
    label.className = "mine3d__label";
    label.href = item.href || "#";
    const icon = document.createElement("span");
    icon.className = "mine3d__icon";
    const name = document.createElement("span");
    name.className = "name";
    const reading = document.createElement("span");
    reading.className = "reading";
    label.append(icon, name, reading);
    this.labelLayer.appendChild(label);
    return label;
  }

  /* ---------- Estado (solo colores y textos; no reconstruye) ---------- */
  applyStatus(data) {
    const fresh = new Map(this.itemsOf(data).map((s) => [s.id, s]));
    for (const station of this.stations.values()) {
      const item = fresh.get(station.item.id) || station.item;
      station.item = item;
      const key = STATUS_VARS[item.status] ? item.status : "sin_datos";
      const tone = this.readColor([STATUS_VARS[key]]);
      station.lamp.material.color.copy(tone);
      station.lamp.material.emissive.copy(tone);
      station.ring.material.color.copy(tone);
      station.gas.material.color.copy(tone);
      station.power = GAS_POWER[key];
      if (!station.label) continue;
      station.label.className = `mine3d__label st-${key}`;
      station.label.setAttribute("aria-label", this.openLabel.replace("{zona}", `${item.title || item.label}, ${item.reading || ""}`));
      station.label.querySelector(".name").textContent = item.label || "—";
      station.label.querySelector(".reading").textContent = item.reading || "";
      const tpl = this.el.querySelector(`template[data-icon="${key}"]`);
      station.label.querySelector(".mine3d__icon").replaceChildren(tpl ? tpl.content.cloneNode(true) : document.createTextNode(""));
    }
    if (this.mode !== "deco") {
      this.el.setAttribute("data-worst", data.worst || "normal");
      if (window.PG && PG.motion && PG.motion.syncAlert) PG.motion.syncAlert();
    }
  }

  async refresh() {
    if (document.visibilityState === "hidden") return;
    try {
      const res = await fetch(this.url, { credentials: "same-origin", headers: { Accept: "application/json" } });
      if (!res.ok || !this.renderer) return;
      const data = await res.json();
      if (this.idsOf(data) !== this.stationIds) this.build(data);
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
    this.height = h;
    const aspect = w / h;
    this.camera.aspect = aspect;
    this.camera.updateProjectionMatrix();
    const half = Math.tan((this.camera.fov * Math.PI) / 360);
    const tall = this.depth * STEP + 4;
    this.dist = Math.max((W + 1.4) / 2 / (half * aspect), tall / 2 / half) + D / 2;
  }

  bindEvents() {
    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(this.el);
    this.io = new IntersectionObserver((entries) => {
      this.visible = entries.some((e) => e.isIntersecting);
      this.wake();
    });
    this.io.observe(this.el);
    this.onVisibility = () => this.wake();
    document.addEventListener("visibilitychange", this.onVisibility);
    this.onTheme = () => { if (this.renderer && this.data) this.build(this.data); };
    document.addEventListener("vigia:theme", this.onTheme);
    if (this.mode !== "live") return;

    this.stage.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      this.dragging = { x: event.clientX, y: event.clientY, az: this.to.az, el: this.to.el, moved: false };
      this.stage.setPointerCapture(event.pointerId);
    });
    this.stage.addEventListener("pointermove", (event) => {
      const drag = this.dragging;
      if (!drag) {
        this.hover = this.pick(event);
        this.stage.classList.toggle("is-over", !!this.hover);
        return;
      }
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 5) drag.moved = true;
      this.to.az = clamp(drag.az - (dx / this.width) * 2.4, -MAX_AZ, MAX_AZ);
      this.to.el = clamp(drag.el + (dy / this.height) * 1.6, MIN_EL, MAX_EL);
    });
    const release = (event) => {
      const drag = this.dragging;
      this.dragging = null;
      if (event.type === "pointerup" && drag && !drag.moved) {
        const station = this.pick(event);
        if (station) this.open(station);
      }
    };
    this.stage.addEventListener("pointerup", release);
    this.stage.addEventListener("pointercancel", release);
    this.stage.addEventListener("pointerleave", () => { if (!this.dragging) this.hover = null; });
    this.stage.addEventListener("wheel", (event) => {
      if (!event.ctrlKey) return;
      event.preventDefault();
      this.setZoom(this.to.zoom * (event.deltaY < 0 ? 1.12 : 0.9));
    }, { passive: false });
    this.labelLayer.addEventListener("click", (event) => {
      const label = event.target.closest(".mine3d__label");
      const station = label && [...this.stations.values()].find((s) => s.label === label);
      if (!station || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      this.open(station);
    });
    this.bindControls();
  }

  pick(event) {
    const box = this.stage.getBoundingClientRect();
    const at = new this.THREE.Vector2(
      ((event.clientX - box.left) / box.width) * 2 - 1,
      1 - ((event.clientY - box.top) / box.height) * 2
    );
    this.raycaster.setFromCamera(at, this.camera);
    const hit = this.raycaster.intersectObjects([...this.stations.values()].map((s) => s.target))[0];
    return hit ? hit.object.userData.station : null;
  }

  open(station) {
    const { sensor, href } = station.item;
    if (sensor && window.PG && PG.openModal) PG.openModal(`/fragmentos/equipos/${sensor}/ficha`, station.label);
    else if (href) window.location.assign(href);
  }

  setZoom(value) {
    this.to.zoom = clamp(value, 0.7, 2.6);
  }

  bindControls() {
    const on = (sel, fn) => {
      const btn = this.el.querySelector(sel);
      if (btn && !btn.__mine) {
        btn.__mine = true;
        btn.addEventListener("click", () => { const s = this.el.__mine3d; if (s) fn(s, btn); });
      }
      return btn;
    };
    const paint = (scene, btn) => {
      const text = scene.el.getAttribute(scene.sway ? "data-label-spin-on" : "data-label-spin") || "";
      btn.setAttribute("aria-pressed", scene.sway ? "true" : "false");
      btn.setAttribute("aria-label", text);
      btn.setAttribute("title", text);
    };
    const spin = on("[data-mine-spin]", (s, btn) => { s.sway = !s.sway; paint(s, btn); });
    if (spin) paint(this, spin);
    on("[data-mine-zoom-in]", (s) => s.setZoom(s.to.zoom + 0.25));
    on("[data-mine-zoom-out]", (s) => s.setZoom(s.to.zoom - 0.25));
    on("[data-mine-reset]", (s) => { s.to = { az: HOME.az, el: HOME.el, zoom: 1 }; s.phase = 0; });
    on("[data-mine-2d]", (s) => {
      s.el.classList.add("is-list");
      s.destroy();
    });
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
    this.time += dt;
    /* Con un aviso grave la cámara se queda quieta; lo que sigue moviéndose es el gas. */
    const alarm = document.documentElement.getAttribute("data-alert") === "on";
    if (this.sway && !this.dragging && !alarm) this.phase += dt;
    const swing = this.sway ? SWAY * Math.sin((2 * Math.PI * this.phase) / SWAY_PERIOD) : 0;
    const ease = Math.min(1, dt * 5);
    this.view.az += (this.to.az + swing - this.view.az) * ease;
    this.view.el += (this.to.el - this.view.el) * ease;
    this.view.zoom += (this.to.zoom - this.view.zoom) * ease;
    const dist = this.dist / this.view.zoom;
    this.camera.position.set(
      this.center.x + Math.sin(this.view.az) * Math.cos(this.view.el) * dist,
      this.center.y + Math.sin(this.view.el) * dist,
      this.center.z + Math.cos(this.view.az) * Math.cos(this.view.el) * dist
    );
    this.camera.lookAt(this.center);

    this.movers.forEach((move) => move(this.time, dt));
    for (const s of this.stations.values()) this.animateStation(s, dt);
    this.renderer.render(this.scene, this.camera);
    this.placeLabels();
  }

  animateStation(s, dt) {
    const time = this.time;
    const over = this.hover === s;
    s.scale += ((over ? 1.35 : 1) - s.scale) * Math.min(1, dt * 8);
    s.lamp.scale.setScalar(s.scale * (1 + Math.sin(time * (2 + s.power * 4)) * 0.05 * (1 + s.power * 2)));
    const beat = (time * (0.35 + s.power * 0.5)) % 1;
    s.ring.scale.setScalar(1 + beat * (0.8 + s.power * 1.8));
    s.ring.material.opacity = (0.3 + s.power * 0.6) * (1 - beat);
    /* Más nube cuanto más grave: en Normal apenas se insinúa. */
    const spread = 0.16 + s.power * 0.5;
    const n = s.pos.length / 3;
    for (let k = 0; k < n; k += 1) {
      const life = (pseudo(k) + time * (0.12 + pseudo(k * 3) * 0.12)) % 1;
      const turn = k * 2.4 + time * 0.4;
      const radius = spread * (0.3 + life);
      s.pos[k * 3] = Math.cos(turn) * radius;
      s.pos[k * 3 + 1] = 0.35 + life * 0.45;
      s.pos[k * 3 + 2] = 0.1 + Math.sin(turn) * radius * 0.6;
    }
    s.gas.geometry.attributes.position.needsUpdate = true;
    s.gas.material.opacity = 0.12 + s.power * 0.5;
    if (s.label) s.label.classList.toggle("is-focus", over);
  }

  placeLabels() {
    if (!this.labelLayer) return;
    const v = new this.THREE.Vector3();
    const placed = [];
    for (const s of this.stations.values()) {
      if (!s.label) continue;
      v.copy(s.anchor).project(this.camera);
      const half = s.label.offsetWidth / 2 + 4;
      const x = clamp(((v.x + 1) / 2) * this.width, half, this.width - half);
      let y = ((1 - v.y) / 2) * this.height;
      /* Los rótulos nunca se tapan: el que choca sube hasta quedar libre. */
      const tall = s.label.offsetHeight + 4;
      for (let tries = 0; tries < placed.length; tries += 1) {
        const hit = placed.find((p) => Math.abs(p.x - x) < p.half + half && Math.abs(p.y - y) < tall);
        if (!hit) break;
        y = hit.y - tall;
      }
      y = Math.max(y, tall);
      placed.push({ x, y, half });
      s.label.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -100%)`;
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
    for (const s of this.stations.values()) if (s.label) s.label.remove();
    this.stations.clear();
    this.movers = [];
    this.hover = null;
  }

  destroy() {
    this.running = false;
    window.cancelAnimationFrame(this.raf);
    window.clearInterval(this.poll);
    if (this.ro) this.ro.disconnect();
    if (this.io) this.io.disconnect();
    document.removeEventListener("visibilitychange", this.onVisibility);
    document.removeEventListener("vigia:theme", this.onTheme);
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
