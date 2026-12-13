import {
  ACESFilmicToneMapping, DirectionalLight, HemisphereLight, Mesh, MeshStandardMaterial,
  PerspectiveCamera, PointLight, Vector3, WebGLRenderer, type Object3D, type Scene,
} from "three";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";
import type { OrbitControls } from "three/addons/controls/OrbitControls.js";

export const cityViewLabels = { film: "Fly-in", airport: "Airport", river: "River", overview: "Overview", street: "Street level", aerial: "Aerial", chase: "Chase", rooftop: "Rooftop", curb: "Curbside" } as const;
export type CityView = keyof typeof cityViewLabels;
export type CityLighting = "day" | "night";

function readView(root: Object3D, id: CityView) {
  let view: PerspectiveCamera | undefined;
  root.traverse((node) => {
    if (node instanceof PerspectiveCamera && node.userData.formbankView === id) view = node;
  });
  const focus: unknown = view?.userData.formbankFocus;
  if (!view || !Array.isArray(focus) || focus.length !== 3 || !focus.every(Number.isFinite)) return;
  return { camera: view, focus: new Vector3(...focus), position: view.getWorldPosition(new Vector3()) };
}

export function cityPreview(
  gltf: GLTF, mount: HTMLDivElement, scene: Scene, renderer: WebGLRenderer,
  camera: PerspectiveCamera, controls: OrbitControls, sky: HemisphereLight, sun: DirectionalLight,
) {
  if (gltf.scene.userData.formbankPreview !== "city-scene") return;
  const overview = readView(gltf.scene, "overview");
  const street = readView(gltf.scene, "street");
  if (!overview || !street) return;
  const aerial = readView(gltf.scene, "aerial");
  const chase = readView(gltf.scene, "chase");
  const rooftop = readView(gltf.scene, "rooftop");
  const curb = readView(gltf.scene, "curb");
  const film = readView(gltf.scene, "film");
  const airport = readView(gltf.scene, "airport");
  const river = readView(gltf.scene, "river");
  const views = { film, airport, river, overview, street, aerial, chase, rooftop, curb };
  const viewIds: CityView[] = chase && curb
    ? ["chase", "curb", "overview"] : chase && rooftop
      ? ["chase", "rooftop", "overview"] : aerial ? ["overview", "street", "aerial"] : ["overview", "street"];
  if (film) {
    viewIds.unshift("film");
    if (airport) viewIds.push("airport");
    if (river) viewIds.push("river");
  }
  const requestedScale: unknown = gltf.scene.userData.formbankScale;
  const scale = typeof requestedScale === "number" && Number.isFinite(requestedScale)
    ? Math.max(1, Math.min(requestedScale, 30)) : 1;

  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  const lit = new Map<MeshStandardMaterial, number>();
  const movingRoot: unknown = gltf.scene.userData.formbankFlight?.movingRoot;
  const aircraft = typeof movingRoot === "string" ? gltf.scene.getObjectByName(movingRoot) : undefined;
  gltf.scene.traverse((node) => {
    if (!(node instanceof Mesh)) return;
    // The district's shadow map is static. Exclude the moving aircraft from it.
    node.castShadow = !aircraft?.getObjectById(node.id) && !node.material.transparent;
    node.receiveShadow = true;
    for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
      if (material instanceof MeshStandardMaterial && material.emissive.getHex() !== 0) {
        lit.set(material, material.emissiveIntensity);
      }
    }
  });

  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.autoUpdate = false;
  sun.shadow.bias = -0.0001;
  scene.add(sun.target);

  const lamps: PointLight[] = [];
  const points: unknown = gltf.scene.userData.formbankLampPoints;
  if (Array.isArray(points) && points.length <= 36 && points.length % 3 === 0 && points.every(Number.isFinite)) {
    for (let index = 0; index < points.length; index += 3) {
      const lamp = new PointLight(0xffbd75, 31, 11, 2);
      lamp.position.fromArray(points, index);
      scene.add(lamp);
      lamps.push(lamp);
    }
  }

  let currentView: CityView = "overview";
  let currentLighting: CityLighting = "day";

  function updateSun() {
    const night = currentLighting === "night";
    const local = currentView === "street" && scale > 1;
    const range = local ? 1 : scale;
    const extent = 24 * range;
    const focus = local ? views.street.focus : views.overview.focus;
    sun.target.position.copy(focus);
    sun.position.set(night ? 18 : -15, 29, 25).multiplyScalar(range);
    if (scale > 1) sun.position.add(focus);
    Object.assign(sun.shadow.camera, {
      left: -extent, right: extent, top: extent, bottom: -extent, near: range, far: 90 * range,
    });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.normalBias = 0.035 * range;
    sun.shadow.needsUpdate = true;
  }

  function setLighting(preset: CityLighting) {
    currentLighting = preset;
    const night = preset === "night";
    mount.dataset.studio = night ? "city-night" : "city-day";
    sun.color.setHex(night ? 0xabc7ff : 0xffe8cf);
    sun.intensity = night ? 1.05 : 2.8;
    updateSun();
    sky.color.setHex(night ? 0x8caeff : 0xe9f9ff);
    sky.groundColor.setHex(night ? 0x555a8a : 0xbfa08a);
    sky.intensity = night ? 0.75 : 1.65;
    for (const [material, original] of lit) {
      material.emissiveIntensity = night ? (film && material.name === "Windows" ? 4 : 1.35) : original;
    }
    for (const lamp of lamps) lamp.visible = night;
  }

  function resize() {
    const authored = views[currentView] ?? views.overview;
    const vertical = Math.tan(authored.camera.fov * Math.PI / 360);
    const filmView = currentView === "film" || currentView === "chase" || currentView === "rooftop" || currentView === "curb";
    const framing = currentView === "film" ? 1.36 : filmView ? 1.08 : 1.48;
    const portraitAdjustment = Math.max(1, framing / camera.aspect);
    camera.fov = Math.atan(vertical * portraitAdjustment) * 360 / Math.PI;
    camera.updateProjectionMatrix();
  }

  function setView(id: CityView) {
    const view = views[id];
    if (!view) return;
    currentView = id;
    const filmView = id === "film" || id === "chase" || id === "rooftop" || id === "curb";
    camera.near = id === "film" ? 0.07 : filmView ? 0.7 : scale > 1 && id !== "street"
      ? (id === "overview" ? 0.5 : 0.15) * scale : 0.07;
    controls.enableDamping = false;
    controls.update();
    camera.position.copy(view.position);
    controls.target.copy(view.focus);
    controls.update();
    controls.enableDamping = true;
    controls.enabled = !filmView;
    syncCamera();
    updateSun();
    resize();
  }

  function syncCamera() {
    if (controls.enabled) return;
    const source = views[currentView]?.camera;
    if (!source) return;
    source.getWorldPosition(camera.position);
    source.getWorldQuaternion(camera.quaternion);
    if (currentView === "film") {
      // Keep depth precision on long shots and clear the glass at close range.
      const distance = camera.position.distanceTo(views.overview.focus);
      const near = distance > 700 ? 3 : distance > 220 ? 0.6 : 0.06;
      if (near !== camera.near) {
        camera.near = near;
        camera.updateProjectionMatrix();
      }
    }
  }

  camera.far = 350 * scale;
  controls.minDistance = 1.2;
  controls.maxDistance = 115 * scale;
  controls.maxPolarAngle = Math.PI * 0.58;
  setLighting("day");
  const initialView: CityView = film ? "overview" : viewIds[0];
  setView(initialView);

  return { viewIds, initialView, setView, setLighting, resize, syncCamera, resetView: () => setView(currentView), dispose: () => sun.shadow.dispose() };
}
