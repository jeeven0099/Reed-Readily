// Reed Readily: the 3D helper in the side rail.
// A small robot librarian built from simple shapes (no model files), drawn with Three.js.
// app.js owns what Reed says; this file only draws Reed and acts out a mood:
//   window.ReedFigure.mood("idle" | "thinking" | "happy" | "concern")
//   window.ReedFigure.wave()
import * as THREE from "three";
import { RoundedBoxGeometry } from "./vendor/three/RoundedBoxGeometry.js";

const rail = document.getElementById("reed");
const host = document.getElementById("reed-stage");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PI = Math.PI;

function fallback() {
  // No WebGL: a flat Reed so the rail is never empty.
  host.classList.add("flat");
  host.innerHTML = `<svg viewBox="0 0 200 220" role="img" aria-label="Reed Readily">
    <line x1="100" y1="22" x2="100" y2="44" stroke="#006a63" stroke-width="5"/><circle cx="100" cy="18" r="9" fill="#f99d1b"/>
    <rect x="44" y="42" width="112" height="86" rx="26" fill="#f8f2d4"/><rect x="58" y="56" width="84" height="54" rx="12" fill="#0d2537"/>
    <circle cx="82" cy="82" r="13" fill="none" stroke="#fdbf68" stroke-width="3"/><circle cx="118" cy="82" r="13" fill="none" stroke="#fdbf68" stroke-width="3"/>
    <rect x="78" y="75" width="8" height="14" rx="4" fill="#8af7ea"/><rect x="114" y="75" width="8" height="14" rx="4" fill="#8af7ea"/>
    <path d="M90 99 q10 8 20 0" stroke="#8af7ea" stroke-width="3" fill="none" stroke-linecap="round"/>
    <rect x="60" y="134" width="80" height="70" rx="34" fill="#00978d"/>
    <path d="M62 168 l38 10 l38 -10 l0 22 l-38 10 l-38 -10z" fill="#fcf8ea" stroke="#006eb8" stroke-width="4"/></svg>`;
  window.ReedFigure = { mood() {}, wave() {} };
}

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
} catch (e) {
  renderer = null;
}

if (!renderer) fallback();
else build();

function radialTexture(stops) {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d");
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  stops.forEach(([at, col]) => gr.addColorStop(at, col));
  g.fillStyle = gr;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function build() {
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(27, 1, 0.1, 50);
  camera.position.set(0, 0.4, 8.4);
  camera.lookAt(0, 0.08, 0);

  scene.add(new THREE.HemisphereLight(0xfaf6e4, 0x12354e, 1.35));
  const key = new THREE.DirectionalLight(0xfdf6e0, 2.4);
  key.position.set(3, 4.5, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x7ac1a7, 2.2);
  rim.position.set(-4, 2.5, -3.5);
  scene.add(rim);
  const rim2 = new THREE.DirectionalLight(0xfdbf68, 1.1);
  rim2.position.set(4, 1, -3);
  scene.add(rim2);

  const M = {
    body: new THREE.MeshPhysicalMaterial({ color: 0x00978d, roughness: 0.32, metalness: 0.05, clearcoat: 0.7, clearcoatRoughness: 0.2 }),
    trim: new THREE.MeshStandardMaterial({ color: 0x006a63, roughness: 0.45 }),
    shell: new THREE.MeshPhysicalMaterial({ color: 0xf8f2d4, roughness: 0.38, clearcoat: 0.6, clearcoatRoughness: 0.25 }),
    visor: new THREE.MeshPhysicalMaterial({ color: 0x0d2537, roughness: 0.12, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.05 }),
    glow: new THREE.MeshBasicMaterial({ color: 0x8af7ea, toneMapped: false }),
    gold: new THREE.MeshStandardMaterial({ color: 0xfdbf68, roughness: 0.3, metalness: 0.45 }),
    bulb: new THREE.MeshStandardMaterial({ color: 0xf99d1b, emissive: 0xf99d1b, emissiveIntensity: 1.6, roughness: 0.3, toneMapped: false }),
    cover: new THREE.MeshStandardMaterial({ color: 0x006eb8, roughness: 0.55 }),
    page: new THREE.MeshStandardMaterial({ color: 0xfcf8ea, roughness: 0.92, side: THREE.DoubleSide }),
    ink: new THREE.MeshBasicMaterial({ color: 0x546e80 }),
    cheek: new THREE.MeshBasicMaterial({ color: 0xff8fa3, transparent: true, opacity: 0, toneMapped: false, depthWrite: false }),
  };
  const glowTex = radialTexture([[0, "rgba(255,255,255,1)"], [0.25, "rgba(255,255,255,.55)"], [1, "rgba(255,255,255,0)"]]);
  const sprite = (color, size) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
    s.scale.set(size, size, 1);
    return s;
  };
  const mesh = (geo, mat, x = 0, y = 0, z = 0) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    return m;
  };

  const fig = new THREE.Group();
  scene.add(fig);
  const bob = new THREE.Group();
  fig.add(bob);

  // body
  const torso = mesh(new THREE.CapsuleGeometry(0.6, 0.4, 12, 40), M.body, 0, -0.62, 0);
  torso.scale.set(1, 1, 0.9);
  bob.add(torso);
  const belt = mesh(new THREE.TorusGeometry(0.6, 0.045, 12, 64), M.trim, 0, -0.66, 0);
  belt.rotation.x = PI / 2;
  belt.scale.set(1.005, 0.905, 1);
  bob.add(belt);
  const badge = mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.04, 32), M.gold, 0, -0.26, 0.555);
  badge.rotation.x = PI / 2 - 0.27;
  bob.add(badge);
  bob.add(mesh(new THREE.CylinderGeometry(0.15, 0.2, 0.22, 24), M.trim, 0, -0.02, 0));

  // head
  const head = new THREE.Group();
  head.position.set(0, 0.6, 0);
  bob.add(head);
  head.add(mesh(new RoundedBoxGeometry(1.42, 1.06, 1.0, 6, 0.3), M.shell));
  head.add(mesh(new RoundedBoxGeometry(1.12, 0.68, 0.1, 5, 0.08), M.visor, 0, 0.0, 0.48));
  const face = new THREE.Group();
  face.position.z = 0.555;
  head.add(face);
  const eyes = new THREE.Group();
  face.add(eyes);
  const eyeGeo = new THREE.CapsuleGeometry(0.068, 0.085, 6, 16);
  const eyeL = mesh(eyeGeo, M.glow, -0.24, 0.03, 0);
  const eyeR = mesh(eyeGeo, M.glow, 0.24, 0.03, 0);
  const glowAt = (x) => { const g = sprite(0x6ff2e2, 0.42); g.position.set(x, 0.03, 0.02); return g; };
  eyes.add(eyeL, eyeR, glowAt(-0.24), glowAt(0.24));
  const browGeo = new THREE.BoxGeometry(0.19, 0.032, 0.02);
  const browL = mesh(browGeo, M.glow, -0.24, 0.24, 0);
  const browR = mesh(browGeo, M.glow, 0.24, 0.24, 0);
  face.add(browL, browR);
  const mouth = mesh(new THREE.TorusGeometry(0.095, 0.021, 8, 32, PI), M.glow, 0, -0.18, 0);
  mouth.rotation.z = PI;
  face.add(mouth);
  const cheekGeo = new THREE.CircleGeometry(0.065, 24);
  face.add(mesh(cheekGeo, M.cheek, -0.42, -0.14, -0.005), mesh(cheekGeo, M.cheek, 0.42, -0.14, -0.005));
  // reading glasses
  const rimGeo = new THREE.TorusGeometry(0.16, 0.02, 12, 48);
  head.add(mesh(rimGeo, M.gold, -0.24, 0.03, 0.6), mesh(rimGeo, M.gold, 0.24, 0.03, 0.6));
  const bridge = mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.16, 12), M.gold, 0, 0.07, 0.6);
  bridge.rotation.z = PI / 2;
  head.add(bridge);
  // ears and antenna
  for (const s of [-1, 1]) {
    const ear = mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.12, 32), M.body, s * 0.74, 0.02, 0);
    ear.rotation.z = PI / 2;
    const cap = mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.14, 24), M.gold, s * 0.76, 0.02, 0);
    cap.rotation.z = PI / 2;
    head.add(ear, cap);
  }
  head.add(mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.34, 12), M.trim, 0, 0.68, 0));
  const bulb = mesh(new THREE.SphereGeometry(0.085, 24, 16), M.bulb, 0, 0.88, 0);
  const bulbGlow = sprite(0xf99d1b, 0.7);
  bulbGlow.position.set(0, 0.88, 0);
  head.add(bulb, bulbGlow);

  // arms (pivot at the shoulder)
  const arms = [-1, 1].map((s) => {
    const g = new THREE.Group();
    g.position.set(s * 0.58, -0.36, 0.08);
    g.add(mesh(new THREE.CapsuleGeometry(0.095, 0.36, 8, 20), M.body, 0, -0.27, 0));
    g.add(mesh(new THREE.SphereGeometry(0.125, 24, 16), M.shell, 0, -0.55, 0));
    g.userData.s = s;
    bob.add(g);
    return g;
  });

  // the open book, pages turned to the viewer
  const book = new THREE.Group();
  book.position.set(0, -0.74, 0.72);
  bob.add(book);
  const halves = [-1, 1].map((s) => {
    const g = new THREE.Group();
    g.add(mesh(new THREE.BoxGeometry(0.52, 0.035, 0.7), M.cover, s * 0.26, 0, 0));
    g.add(mesh(new THREE.BoxGeometry(0.47, 0.06, 0.64), M.page, s * 0.245, 0.045, 0));
    for (let i = 0; i < 6; i++) {
      const w = i === 5 ? 0.2 : 0.34;
      g.add(mesh(new THREE.BoxGeometry(w, 0.004, 0.018), M.ink, s * (0.06 + w / 2), 0.077, -0.22 + i * 0.085));
    }
    g.rotation.z = -s * 0.2;
    book.add(g);
    return g;
  });
  const flip = new THREE.Group();
  flip.add(mesh(new THREE.BoxGeometry(0.46, 0.006, 0.62), M.page, 0.23, 0.08, 0));
  flip.visible = false;
  book.add(flip);

  // soft shadow on the "floor"
  const shadow = mesh(new THREE.PlaneGeometry(2.4, 2.4), new THREE.MeshBasicMaterial({
    map: radialTexture([[0, "rgba(0,0,0,.55)"], [0.5, "rgba(0,0,0,.18)"], [1, "rgba(0,0,0,0)"]]), transparent: true, depthWrite: false }), 0, -1.5, 0);
  shadow.rotation.x = -PI / 2;
  fig.add(shadow);

  // ---------------------------------------------------------------- behaviour
  const MOODS = {
    idle:     { brow: 0,     browY: 0.24, mouth: 1,    mouthW: 1,    eye: 1,    cheek: 0,    tilt: 0,     pitch: 0,    bulb: 0xf99d1b, book: 0.55 },
    thinking: { brow: 0.1,   browY: 0.27, mouth: 0.25, mouthW: 0.55, eye: 0.8,  cheek: 0,    tilt: 0.13,  pitch: 0.2,  bulb: 0x6fe3ff, book: 0.95 },
    happy:    { brow: -0.12, browY: 0.27, mouth: 1.15, mouthW: 1.35, eye: 0.38, cheek: 0.85, tilt: -0.07, pitch: 0,    bulb: 0x8be08a, book: 0.55 },
    concern:  { brow: 0.34,  browY: 0.25, mouth: -0.8, mouthW: 0.75, eye: 0.85, cheek: 0,    tilt: -0.12, pitch: 0.06, bulb: 0xff7a59, book: 0.55 },
  };
  const cur = { ...MOODS.idle, look: new THREE.Vector2() };
  const bulbColor = new THREE.Color(MOODS.idle.bulb);
  let mood = "idle", moodAt = 0, waveAt = -10, nextBlink = 2, blinkAt = -1, flipAt = 0;
  const pointer = new THREE.Vector2();
  addEventListener("pointermove", (e) => {
    const r = host.getBoundingClientRect();
    pointer.set(((e.clientX - (r.left + r.width / 2)) / innerWidth) * 2.2, ((e.clientY - (r.top + r.height * 0.3)) / innerHeight) * 2.2);
  }, { passive: true });

  const clock = new THREE.Clock();
  window.ReedFigure = {
    mood(m) {
      if (!MOODS[m] || m === mood) return;
      mood = m;
      moodAt = clock.elapsedTime;
    },
    wave() { waveAt = clock.elapsedTime; },
  };
  window.ReedFigure.mood(rail.dataset.mood || "idle");
  host.addEventListener("click", () => window.ReedFigure.wave());

  const resize = () => {
    const w = host.clientWidth || 1, h = host.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(host);
  resize();
  let onScreen = true;
  new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; }).observe(host);

  const ease = (dt, speed = 6) => 1 - Math.exp(-dt * speed);
  const amp = reduce ? 0.25 : 1;

  function frame() {
    requestAnimationFrame(frame);
    const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
    if (document.hidden || !onScreen) return;
    const target = MOODS[mood], k = ease(dt);
    for (const key of ["brow", "browY", "mouth", "mouthW", "eye", "cheek", "tilt", "pitch", "book"]) cur[key] += (target[key] - cur[key]) * k;
    bulbColor.lerp(new THREE.Color(target.bulb), k);

    // float, and a hop for good news
    const since = t - moodAt;
    const hop = mood === "happy" && since < 1.3 && !reduce ? Math.abs(Math.sin(since * 7.5)) * 0.16 * (1 - since / 1.3) : 0;
    bob.position.y = Math.sin(t * 1.6) * 0.07 * amp + hop;
    bob.rotation.z = Math.sin(t * 0.9) * 0.025 * amp;
    const sc = 1 - bob.position.y * 0.35;
    shadow.scale.set(sc, sc, 1);
    shadow.material.opacity = 0.9 - bob.position.y;

    // where Reed looks: at you, or down at the book while thinking
    const want = mood === "thinking" ? new THREE.Vector2(Math.sin(t * 1.3) * 0.25, 0.55) : pointer.clone().clampScalar(-1, 1);
    cur.look.lerp(want, ease(dt, 4));
    head.rotation.y = cur.look.x * 0.45;
    head.rotation.x = cur.look.y * 0.22 + cur.pitch;
    head.rotation.z = cur.tilt + (mood === "concern" ? Math.sin(t * 2) * 0.02 : 0);
    eyes.position.set(cur.look.x * 0.05, -cur.look.y * 0.035, 0);

    // blink
    if (t > nextBlink) { blinkAt = t; nextBlink = t + 2.2 + Math.random() * 3.5; }
    const b = t - blinkAt < 0.14 ? 0.12 : 1;
    eyeL.scale.y = eyeR.scale.y = cur.eye * b;
    browL.position.y = cur.browY;
    browR.position.y = cur.browY + (mood === "thinking" ? 0.035 : 0);
    browL.rotation.z = cur.brow;
    browR.rotation.z = -cur.brow;
    mouth.scale.set(cur.mouthW, cur.mouth, 1);
    M.cheek.opacity = cur.cheek;
    const pulse = mood === "thinking" ? 0.6 + 0.4 * Math.sin(t * 6) : 1;
    M.bulb.color.copy(bulbColor);
    M.bulb.emissive.copy(bulbColor);
    M.bulb.emissiveIntensity = 1.6 * pulse;
    bulbGlow.material.color.copy(bulbColor);
    bulbGlow.material.opacity = 0.9 * pulse;

    // book: shown to you, or raised to read while thinking; pages turn while thinking
    book.rotation.x = 0.35 + (1 - cur.book) * 0.9;
    halves.forEach((g, i) => (g.rotation.z = (i ? -1 : 1) * -0.2));
    if (mood === "thinking" && !reduce) {
      const p = ((t - flipAt) % 1.6) / 1.6;
      flip.visible = p < 0.75;
      flip.rotation.z = 0.2 + Math.min(p / 0.75, 1) * (PI - 0.4);
    } else {
      flip.visible = false;
      flipAt = t;
    }

    // arms hold the book; the right one waves when asked
    const w = t - waveAt;
    arms.forEach((g) => {
      const s = g.userData.s;
      let rx = -1.2 - (1 - cur.book) * 0.35, rz = -s * 0.42;
      if (s === 1 && w < 1.8) {
        const up = Math.min(w / 0.25, 1) * Math.min((1.8 - w) / 0.3, 1);
        rx = rx * (1 - up);
        rz = rz + up * (2.9 + Math.sin(w * 13) * 0.32 - rz);
      }
      g.rotation.x += (rx - g.rotation.x) * ease(dt, 10);
      g.rotation.z += (rz - g.rotation.z) * ease(dt, 10);
    });

    renderer.render(scene, camera);
  }
  frame();
}
