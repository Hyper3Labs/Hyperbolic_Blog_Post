// Chapter banner: a branching hierarchy on the hyperboloid (Lorentz) model of the
// hyperbolic plane, projected onto the Poincaré disk. Every curve is computed from
// the model, so the scene is a diagram, not decoration.
//
// Bundled by `npm run build:hero` into assets/js/hyperbolic-hero.js.
import {
  BufferGeometry, Float32BufferAttribute, Group, LineBasicMaterial, LineSegments,
  PerspectiveCamera, Points, PointsMaterial, Scene, Timer, Vector3, WebGLRenderer,
} from "three";

const RHO_STEP = 0.46; // hyperbolic distance between tree levels
const DEPTH = 5;
const RHO_MAX = RHO_STEP * DEPTH;
const SEGMENTS = 14; // samples per geodesic
const GROW_SECONDS = 2.2;
const TURN_SECONDS = 140; // one full turn
const REST_ANGLE = 0.6; // pose used for the first frame and for reduced motion
const VIEW = new Vector3(0, 6.4, 19).normalize(); // camera direction: slightly above the rim
const MODEL_HEIGHT = 6.2; // disk to rim, in model units, used to keep the scene inside the banner

// ---- hyperboloid geometry: points are [x0, x1, x2] with -x0² + x1² + x2² = -1 ----
const onSheet = (rho, theta) => [Math.cosh(rho), Math.sinh(rho) * Math.cos(theta), Math.sinh(rho) * Math.sin(theta)];
const minkowski = (p, q) => -p[0] * q[0] + p[1] * q[1] + p[2] * q[2];

function geodesic(p, q, samples) {
  const d = Math.acosh(Math.max(1, -minkowski(p, q)));
  const points = [];
  for (let i = 0; i <= samples; i++) {
    const t = i / samples;
    if (d < 1e-9) { points.push(p); continue; }
    const a = Math.sinh((1 - t) * d) / Math.sinh(d);
    const b = Math.sinh(t * d) / Math.sinh(d);
    points.push([a * p[0] + b * q[0], a * p[1] + b * q[1], a * p[2] + b * q[2]]);
  }
  return points;
}

// The Poincaré disk is the plane x0 = 0, reached by projecting from (-1, 0, 0).
const toDisk = ([x0, x1, x2]) => [0, x1 / (1 + x0), x2 / (1 + x0)];
// three.js is +Y up, so the model's time-like axis x0 becomes Y.
const world = ([x0, x1, x2]) => [x1, x0, x2];

// A hierarchy whose root splits three ways and then branches in two, with a
// deterministic jitter so the tree looks organic but renders the same every time.
function buildTree() {
  let seed = 11;
  const random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const nodes = [{ depth: 0, point: onSheet(0, 0), parent: null }];
  const grow = (node, from, to) => {
    if (node.depth === DEPTH) return;
    const count = node.depth === 0 ? 3 : 2;
    const wedge = (to - from) / count;
    for (let c = 0; c < count; c++) {
      const theta = from + wedge * (c + 0.5) + (random() - 0.5) * wedge * 0.35;
      const rho = RHO_STEP * (node.depth + 1) * (1 + (random() - 0.5) * 0.08);
      const child = { depth: node.depth + 1, point: onSheet(rho, theta), parent: node };
      nodes.push(child);
      grow(child, from + wedge * c + wedge * 0.06, from + wedge * (c + 1) - wedge * 0.06);
    }
  };
  grow(nodes[0], 0.35, 0.35 + Math.PI * 2);
  return nodes.sort((a, b) => a.depth - b.depth); // reveal order: root first, leaves last
}

const circle = (radius, x0 = 0, samples = 160) => Array.from({ length: samples + 1 }, (_, i) => {
  const theta = (i / samples) * Math.PI * 2;
  return [x0, radius * Math.cos(theta), radius * Math.sin(theta)];
});

function segmentsGeometry(paths, map) {
  const positions = [];
  for (const path of paths) {
    for (let i = 0; i < path.length - 1; i++) positions.push(...world(map(path[i])), ...world(map(path[i + 1])));
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(positions, 3));
  return geometry;
}

function pointsGeometry(points, map) {
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(points.flatMap((p) => world(map(p))), 3));
  return geometry;
}

const same = (p) => p;

// The canvas fills the full-bleed banner header; the title stays in its own column above it.
const header = document.querySelector("#title-block-header");
if (header) start(header);

function start(host) {
  const stage = document.createElement("div");
  stage.className = "hero-scene";
  stage.setAttribute("aria-hidden", "true");
  host.prepend(stage);

  let renderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  } catch {
    stage.remove();
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 0);
  stage.append(renderer.domElement);
  host.classList.add("has-scene");

  // ---- geometry ----
  const nodes = buildTree();
  const edges = nodes.filter((node) => node.parent).map((node) => geodesic(node.parent.point, node.point, SEGMENTS));
  const leaves = nodes.filter((node) => node.depth === DEPTH);

  // Circles of constant hyperbolic distance from the root, and radial geodesics.
  const rings = Array.from({ length: DEPTH }, (_, i) => circle(Math.sinh(RHO_STEP * (i + 1)), Math.cosh(RHO_STEP * (i + 1)), 120));
  const spokes = Array.from({ length: 24 }, (_, i) => geodesic(onSheet(0, 0), onSheet(RHO_MAX, (i / 24) * Math.PI * 2), 24));
  const diskBoundary = circle(1); // the ideal boundary: infinitely far away
  const rays = leaves.map((leaf) => [leaf.point, toDisk(leaf.point)]);

  const materials = {
    grid: new LineBasicMaterial({ transparent: true, depthWrite: false }),
    tree: new LineBasicMaterial({ transparent: true, depthWrite: false }),
    disk: new LineBasicMaterial({ transparent: true, depthWrite: false }),
    rays: new LineBasicMaterial({ transparent: true, depthWrite: false }),
    nodes: new PointsMaterial({ size: 3.2, sizeAttenuation: false, transparent: true, depthWrite: false }),
  };

  const model = new Group();
  const sheetGrid = new LineSegments(segmentsGeometry([...rings, ...spokes], same), materials.grid);
  const sheetTree = new LineSegments(segmentsGeometry(edges, same), materials.tree);
  const sheetNodes = new Points(pointsGeometry(nodes.map((n) => n.point), same), materials.nodes);
  const diskGrid = new LineSegments(segmentsGeometry([diskBoundary, ...rings.map((r) => r.map(toDisk))], same), materials.grid);
  const diskTree = new LineSegments(segmentsGeometry(edges, toDisk), materials.disk);
  const diskNodes = new Points(pointsGeometry(nodes.map((n) => n.point), toDisk), materials.nodes);
  const projection = new LineSegments(segmentsGeometry(rays, same), materials.rays);
  model.add(sheetGrid, diskGrid, projection, sheetTree, diskTree, sheetNodes, diskNodes);
  model.position.y = -Math.cosh(RHO_MAX) * 0.46;

  const scene = new Scene();
  const pivot = new Group();
  pivot.add(model);
  scene.add(pivot);
  const camera = new PerspectiveCamera(30, 1, 0.1, 200);

  // ---- growth: reveal geometry in depth order ----
  const growable = [
    [sheetTree, sheetTree.geometry.attributes.position.count, 0],
    [sheetNodes, sheetNodes.geometry.attributes.position.count, 0],
    [diskTree, diskTree.geometry.attributes.position.count, 0.35],
    [diskNodes, diskNodes.geometry.attributes.position.count, 0.35],
    [projection, projection.geometry.attributes.position.count, 0.6],
  ];
  const ease = (t) => 1 - Math.pow(1 - Math.min(Math.max(t, 0), 1), 3);
  const reveal = (progress) => {
    for (const [object, count, delay] of growable) {
      const local = ease((progress - delay) / (1 - delay));
      const step = object.isPoints ? 1 : 2;
      object.geometry.setDrawRange(0, Math.floor((count * local) / step) * step);
    }
  };

  // ---- theme: read the page's own tokens ----
  const paint = () => {
    const style = getComputedStyle(document.body);
    const token = (name, fallback) => style.getPropertyValue(name).trim() || fallback;
    const light = document.body.classList.contains("quarto-light");
    materials.grid.color.set(token("--plot-line", "#456b90"));
    materials.grid.opacity = light ? 0.38 : 0.42;
    materials.tree.color.set(token("--accent", "#9acbff"));
    materials.tree.opacity = light ? 0.9 : 0.95;
    materials.disk.color.set(token("--accent", "#9acbff"));
    materials.disk.opacity = 0.85;
    materials.rays.color.set(token("--plot-line", "#456b90"));
    materials.rays.opacity = light ? 0.32 : 0.3;
    materials.nodes.color.set(token("--plot-point", "#a6d7ff"));
    materials.nodes.opacity = 1;
  };
  paint();

  // ---- framing ----
  // Fit the model into the free region beside the title, measured from the live layout,
  // so it never crosses the text whatever the viewport or font. Narrow banners centre it
  // behind the title under a scrim instead.
  const frame = () => {
    const width = stage.clientWidth;
    const height = stage.clientHeight;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.fov = 30;

    const stageBox = stage.getBoundingClientRect();
    // Measure the rendered text, not the heading's box, which can be wider than its lines.
    const textRight = [...host.querySelectorAll("h1.title, .description")].reduce((edge, element) => {
      const range = document.createRange();
      range.selectNodeContents(element);
      return Math.max(edge, range.getBoundingClientRect().right);
    }, stageBox.left);
    const frameRight = width - parseFloat(getComputedStyle(host).paddingRight || "0");
    const left = textRight - stageBox.left + 56;
    const right = Math.min(width - 24, frameRight + (width - frameRight) * 0.5);
    const side = right - left >= 400;
    stage.dataset.layout = side ? "side" : "behind";
    const targetWidth = side ? right - left : width * 0.95;
    const centerX = side ? (left + right) / 2 : width / 2;

    const tan = Math.tan((camera.fov * Math.PI) / 360);
    const span = 2 * Math.sinh(RHO_MAX) * 1.3; // rim diameter plus room for the near rim's perspective
    const distance = Math.max(span * height / (2 * tan * targetWidth), MODEL_HEIGHT / (2 * tan * 0.78));
    camera.position.copy(VIEW).multiplyScalar(distance);
    camera.lookAt(0, 0.15, 0);
    camera.updateProjectionMatrix();
    pivot.position.x = (centerX - width / 2) * (2 * tan * distance / height);
    draw();
  };

  const timer = new Timer();
  timer.connect(document);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  let elapsed = 0;
  let pointerX = 0;
  let tiltX = 0;
  let visible = true;

  function draw() {
    renderer.render(scene, camera);
  }

  function tick() {
    timer.update();
    const delta = Math.min(timer.getDelta(), 0.1);
    elapsed += delta;
    reveal(elapsed / GROW_SECONDS);
    tiltX += (pointerX - tiltX) * Math.min(1, delta * 2.5);
    model.rotation.y = REST_ANGLE + (elapsed / TURN_SECONDS) * Math.PI * 2 + tiltX * 0.35;
    draw();
  }

  const run = () => {
    if (reduced.matches || !visible) {
      renderer.setAnimationLoop(null);
      reveal(1);
      model.rotation.y = REST_ANGLE;
      draw();
    } else {
      renderer.setAnimationLoop(tick);
    }
  };

  new ResizeObserver(frame).observe(stage);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; run(); }).observe(stage);
  new MutationObserver(() => { paint(); draw(); }).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  reduced.addEventListener("change", run);
  window.addEventListener("pointermove", (event) => {
    pointerX = (event.clientX / window.innerWidth - 0.5) * 2;
  }, { passive: true });

  model.rotation.y = REST_ANGLE;
  frame();
  document.fonts?.ready.then(frame); // the title box changes once the web font arrives
  run();
  requestAnimationFrame(() => stage.classList.add("is-ready"));
}
