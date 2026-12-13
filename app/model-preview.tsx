"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Maximize, Minimize, Moon, Pause, Play, RotateCcw, Sun } from "lucide-react";
import { AnimationMixer, Box3, GridHelper, HemisphereLight, DirectionalLight, Mesh, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene, ShadowMaterial, SRGBColorSpace, Texture, Vector3, WebGLRenderer } from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { cityPreview, cityViewLabels, type CityLighting, type CityView } from "./city-preview";
import cityStyles from "./city-preview.module.css";
import { createCityFlight } from "./city-flight";

export default function ModelPreview({ url, name, expanded, onToggleExpanded }: {
  url: string;
  name: string;
  expanded: boolean;
  onToggleExpanded: () => void;
}) {
  const stage = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState("Loading model…");
  const [clips, setClips] = useState<string[]>([]);
  const [stillLabel, setStillLabel] = useState("Still pose");
  const clipList = useRef<HTMLDivElement>(null);
  const [scrollEdges, setScrollEdges] = useState({ start: true, end: true });
  const [selectedClip, setSelectedClip] = useState("");
  const [playing, setPlaying] = useState(false);
  const changeClip = useRef<(value: string) => void>(() => {});
  const changePlayback = useRef<(playing: boolean) => void>(() => {});
  const reset = useRef(() => {});
  const cityControls = useRef<ReturnType<typeof cityPreview>>(undefined);
  const [cityViews, setCityViews] = useState<CityView[]>([]);
  const [cityView, setCityView] = useState<CityView>("overview");
  const [cityLighting, setCityLighting] = useState<CityLighting>("day");
  const cityFlight = useRef<ReturnType<typeof createCityFlight>>(undefined);
  const [flight, setFlight] = useState<{ duration: number; approach?: number }>();
  const [flightTime, setFlightTime] = useState(0);
  const [flightPlaying, setFlightPlaying] = useState(false);

  useEffect(() => {
    const mount = stage.current;
    if (!mount) return;
    let renderer: WebGLRenderer;
    try {
      renderer = new WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      const pending = requestAnimationFrame(() => setStatus("WebGL is unavailable in this browser. You can still download the package."));
      return () => cancelAnimationFrame(pending);
    }
    renderer.outputColorSpace = SRGBColorSpace;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.domElement.setAttribute("aria-hidden", "true");
    mount.append(renderer.domElement);
    const scene = new Scene();
    const baseFov = 42;
    const camera = new PerspectiveCamera(baseFov, 1, 0.01, 1000);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    const sky = new HemisphereLight(0xffffff, 0x8d8da0, 2.2);
    scene.add(sky);
    const key = new DirectionalLight(0xffffff, 2);
    key.position.set(4, 6, 5);
    scene.add(key);

    const resize = () => {
      const { clientWidth, clientHeight } = mount;
      if (!clientWidth || !clientHeight) return;
      camera.aspect = clientWidth / clientHeight;
      if (cityControls.current) {
        cityControls.current.resize();
      } else {
        const narrowFrame = Math.max(1, 0.62 / camera.aspect);
        camera.fov = Math.atan(Math.tan(baseFov * Math.PI / 360) * narrowFrame) * 360 / Math.PI;
        camera.updateProjectionMatrix();
      }
      renderer.setSize(clientWidth, clientHeight, false);
    };
    const observer = new ResizeObserver(resize);
    observer.observe(mount);
    resize();

    let disposed = false;
    let mixer: AnimationMixer | undefined;
    let grid: GridHelper | undefined;
    let releaseStudio: (() => void) | undefined;
    let releaseModel: (() => void) | undefined;
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    loader.load(url, (gltf) => {
      const disposeModel = () => {
        gltf.scene.traverse((node) => {
          if (!(node instanceof Mesh)) return;
          node.geometry.dispose();
          for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
            for (const value of Object.values(material)) {
              if (value instanceof Texture) value.dispose();
            }
            material.dispose();
          }
        });
      };
      if (disposed) { disposeModel(); return; }
      const bounds = new Box3().setFromObject(gltf.scene);
      if (bounds.isEmpty()) {
        disposeModel();
        setStatus("This GLB has no visible geometry.");
        return;
      }
      releaseModel = disposeModel;
      const center = bounds.getCenter(new Vector3());
      const size = Math.max(bounds.getSize(new Vector3()).length(), 0.01);
      scene.add(gltf.scene);
      const city = cityPreview(gltf, mount, scene, renderer, camera, controls, sky, key);
      if (city) {
        cityControls.current = city;
        const film = createCityFlight(gltf);
        cityFlight.current = film;
        if (film) setFlight({ duration: film.duration, approach: film.approach });
        setCityView(city.initialView);
        releaseStudio = () => {
          city.dispose();
          film?.dispose();
          cityFlight.current = undefined;
          cityControls.current = undefined;
          delete mount.dataset.studio;
        };
        reset.current = city.resetView;
        setCityViews(city.viewIds);
        setStatus("");
        return;
      }
      const portrait = gltf.scene.userData.formbankPreview === "portrait-studio";
      const direction = new Vector3(0.72, 0.44, 1);
      let distance = size * 1.6 / Math.min(camera.aspect, 1);
      if (portrait) {
        mount.dataset.studio = "portrait";
        const room = new RoomEnvironment();
        const generator = new PMREMGenerator(renderer);
        const reflections = generator.fromScene(room, 0.04, 0.1, 100, { size: 128 });
        room.dispose();
        generator.dispose();
        scene.environment = reflections.texture;
        scene.environmentIntensity = 0.65;

        renderer.shadowMap.enabled = true;
        gltf.scene.traverse((node) => { if (node instanceof Mesh) node.castShadow = true; });
        key.position.copy(center).addScaledVector(new Vector3(-1.4, 1.9, 1.6), size);
        key.target.position.copy(center);
        scene.add(key.target);
        key.castShadow = true;
        Object.assign(key.shadow.camera, {
          left: -size, right: size, top: size, bottom: -size, near: size * 0.1, far: size * 6,
        });
        key.shadow.camera.updateProjectionMatrix();
        key.shadow.mapSize.set(1024, 1024);
        key.shadow.normalBias = size * 0.001;
        const floor = new Mesh(new PlaneGeometry(size * 10, size * 10), new ShadowMaterial({ opacity: 0.22 }));
        floor.rotation.x = -Math.PI / 2;
        floor.position.set(center.x, bounds.min.y - size * 0.001, center.z);
        floor.receiveShadow = true;
        scene.add(floor);
        releaseStudio = () => {
          reflections.dispose();
          key.shadow.dispose();
          floor.geometry.dispose();
          floor.material.dispose();
          delete mount.dataset.studio;
        };
        direction.set(0.16, 0.06, 1);
        const studioDirection: unknown = gltf.scene.userData.formbankStudioDirection;
        if (Array.isArray(studioDirection) && studioDirection.length === 3 && studioDirection.every(Number.isFinite)) {
          const authoredDirection = new Vector3(...studioDirection);
          if (authoredDirection.lengthSq() > 0) direction.copy(authoredDirection);
        }
        const extent = bounds.getSize(new Vector3());
        const requestedHeadroom = gltf.scene.userData.formbankHeadroom;
        const headroom = typeof requestedHeadroom === "number" && Number.isFinite(requestedHeadroom)
          ? Math.max(0, Math.min(extent.y, requestedHeadroom))
          : 0;
        center.y += headroom / 2;
        const height = Math.max(extent.y + headroom, Math.hypot(extent.x, extent.z) / camera.aspect);
        distance = 0.56 * height / Math.tan(camera.fov * Math.PI / 360) + extent.z * 0.5;
      } else {
        grid = new GridHelper(size * 2, 16, 0x777780, 0x9696a0);
        grid.position.set(center.x, bounds.min.y - size * 0.004, center.z);
        scene.add(grid);
      }
      camera.position.copy(center).addScaledVector(direction.normalize(), distance);
      camera.near = size / 1000;
      camera.far = size * 100;
      camera.updateProjectionMatrix();
      controls.target.copy(center);
      controls.update();
      controls.saveState();
      reset.current = () => controls.reset();
      mixer = new AnimationMixer(gltf.scene);
      mixer.timeScale = 0;
      const restPose = new Map();
      gltf.scene.traverse((node) => {
        restPose.set(node, {
          position: node.position.clone(),
          quaternion: node.quaternion.clone(),
          scale: node.scale.clone(),
        });
      });
      const defaultPose: unknown = gltf.scene.userData.formbankStillLabel;
      if (typeof defaultPose === "string" && defaultPose.trim().length > 0 && defaultPose.length <= 30) {
        setStillLabel(defaultPose);
      }
      setClips(gltf.animations.map((clip, index) => clip.name || `Animation ${index + 1}`));
      changeClip.current = (value) => {
        mixer?.stopAllAction();
        if (value) {
          mixer?.clipAction(gltf.animations[Number(value)]).reset().play();
          return;
        }
        for (const [node, pose] of restPose) {
          node.position.copy(pose.position);
          node.quaternion.copy(pose.quaternion);
          node.scale.copy(pose.scale);
        }
      };
      changePlayback.current = (isPlaying) => {
        if (mixer) mixer.timeScale = isPlaying ? 1 : 0;
      };
      setSelectedClip("");
      setPlaying(false);
      setStatus("");
    }, undefined, () => {
      if (!disposed) setStatus("This model could not be displayed. You can still download the package.");
    });

    let lastFrame = performance.now();
    renderer.setAnimationLoop((time) => {
      const flightDelta = Math.max(0, (time - lastFrame) / 1000);
      mixer?.update(Math.min(flightDelta, 0.05));
      lastFrame = time;
      if (cityFlight.current?.tick(flightDelta)) {
        setFlightTime(cityFlight.current.time);
        if (!cityFlight.current.playing) setFlightPlaying(false);
      }
      if (controls.enabled) controls.update();
      cityControls.current?.syncCamera();
      renderer.render(scene, camera);
    });
    return () => {
      disposed = true;
      observer.disconnect();
      renderer.setAnimationLoop(null);
      mixer?.stopAllAction();
      releaseModel?.();
      releaseStudio?.();
      grid?.dispose();
      controls.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [url]);

  useEffect(() => {
    const viewport = clipList.current;
    if (!viewport) return;
    const content = viewport.firstElementChild;
    const syncEdges = () => setScrollEdges({
      start: viewport.scrollLeft <= 1,
      end: viewport.scrollLeft + viewport.clientWidth >= viewport.scrollWidth - 1,
    });
    const observer = new ResizeObserver(syncEdges);
    observer.observe(viewport);
    if (content) observer.observe(content);
    viewport.addEventListener("scroll", syncEdges, { passive: true });
    return () => {
      observer.disconnect();
      viewport.removeEventListener("scroll", syncEdges);
    };
  }, [clips, status]);

  function scrollClips(direction: number) {
    const viewport = clipList.current;
    if (!viewport) return;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    viewport.scrollBy({ left: direction * Math.max(70, viewport.clientWidth * 0.75), behavior: reduceMotion ? "instant" : "smooth" });
  }

  function chooseClip(value: string) {
    changeClip.current(value);
    setSelectedClip(value);
    const shouldPlay = value !== "";
    changePlayback.current(shouldPlay);
    setPlaying(shouldPlay);
  }

  function togglePlayback() {
    if (!selectedClip) return;
    const nextPlaying = !playing;
    changePlayback.current(nextPlaying);
    setPlaying(nextPlaying);
  }

  function toggleFlight() {
    const film = cityFlight.current;
    if (!film) return;
    if (!film.playing && cityViews.includes("film")) selectCityView("film");
    else if (!film.playing && film.time >= film.duration) selectCityView("chase");
    film.setPlaying(!film.playing);
    setFlightPlaying(film.playing);
    setFlightTime(film.time);
  }

  function seekFlight(time: number) {
    const film = cityFlight.current;
    if (!film) return;
    if (cityViews.includes("film") && cityView !== "film") selectCityView("film");
    setFlightTime(film.seek(time));
    setFlightPlaying(film.playing);
  }

  function selectCityView(view: CityView) {
    cityControls.current?.setView(view);
    setCityView(view);
  }

  function playApproach() {
    const film = cityFlight.current;
    if (film?.approach === undefined) return;
    selectCityView(cityViews.includes("film") ? "film" : cityViews.includes("curb") ? "curb" : "rooftop");
    setFlightTime(film.seek(film.approach));
    film.setPlaying(true);
    setFlightPlaying(true);
  }

  const expandLabel = expanded ? "Exit expanded preview" : "Expand preview";
  const showClipArrows = !scrollEdges.start || !scrollEdges.end;

  return (
    <div className="preview-wrap">
      <div className="preview-frame">
        <div className={`preview-stage ${cityStyles.stage}`} role="img" aria-label={`Interactive 3D preview of ${name}`} ref={stage} />
        {!status && (
          <div className="preview-tools" role="group" aria-label="Preview view controls">
            <button type="button" className="icon-button" onClick={() => reset.current()}
              aria-label="Reset view" title="Reset view"><RotateCcw size={16} /></button>
            <button type="button" className="icon-button" onClick={onToggleExpanded} aria-label={expandLabel} title={expandLabel}>
              {expanded ? <Minimize size={17} /> : <Maximize size={17} />}
            </button>
          </div>
        )}
      </div>
      {status && <div role="status" className="preview-message">{status}</div>}
      {!status && (cityViews.length > 0 || flight || clips.length > 0) && (
        <div className="preview-controls">
          {cityViews.length > 0 && (
            <div className={cityStyles.controls}>
              <div className={cityStyles.toggle} role="group" aria-label="Camera view">
                {cityViews.map((view) => (
                  <button type="button" className="clip-option" key={view} aria-pressed={cityView === view}
                    onClick={() => selectCityView(view)}>
                    {cityViewLabels[view]}
                  </button>
                ))}
              </div>
              <div className={cityStyles.toggle} role="group" aria-label="Scene lighting">
                {(["day", "night"] as const).map((lighting) => (
                  <button type="button" className="clip-option" key={lighting} aria-pressed={cityLighting === lighting}
                    onClick={() => { cityControls.current?.setLighting(lighting); setCityLighting(lighting); }}>
                    {lighting === "day" ? <Sun size={14} /> : <Moon size={14} />}
                    {lighting === "day" ? "Day" : "Night"}
                  </button>
                ))}
              </div>
            </div>
          )}
          {flight && (
            <div className={cityStyles.flight} role="group" aria-label="Flight playback">
              <button type="button" className="icon-button clip-play" onClick={toggleFlight}
                aria-label={flightPlaying ? "Pause flight" : flightTime >= flight.duration ? "Replay flight" : "Play flight"}>
                {flightPlaying ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
              </button>
              <input className={cityStyles.timeline} type="range" min={0} max={flight.duration} step={0.05}
                aria-label="Flight timeline" aria-valuetext={`${flightTime.toFixed(1)} seconds`}
                value={flightTime} onChange={(event) => seekFlight(Number(event.target.value))} />
              <span className={cityStyles.time}>{flightTime.toFixed(1)} / {flight.duration.toFixed(0)} s</span>
              {flight.approach !== undefined && (
                <button className="clip-option" type="button" onClick={playApproach}>{cityViews.includes("film") ? "Tower" : cityViews.includes("curb") ? "Arrival" : "Landing"}</button>
              )}
            </div>
          )}
          {clips.length > 0 && (
            <div className="clip-picker" role="group" aria-label="Preview animation">
              {showClipArrows && <button type="button" className="icon-button clip-scroll" aria-label="Scroll to earlier poses"
                disabled={scrollEdges.start} onClick={() => scrollClips(-1)}><ChevronLeft size={16} /></button>}
              <div ref={clipList} className="clip-viewport">
                <div className="clip-track">
                  <button type="button" className={`clip-option ${selectedClip === "" ? "is-selected" : ""}`}
                    aria-pressed={selectedClip === ""} onClick={() => chooseClip("")}>{stillLabel}</button>
                  {clips.map((clip, index) => (
                    <button type="button" key={index} className={`clip-option ${selectedClip === String(index) ? "is-selected" : ""}`}
                      aria-pressed={selectedClip === String(index)} onClick={() => chooseClip(String(index))}>{clip}</button>
                  ))}
                </div>
              </div>
              {showClipArrows && <button type="button" className="icon-button clip-scroll" aria-label="Scroll to more poses"
                disabled={scrollEdges.end} onClick={() => scrollClips(1)}><ChevronRight size={16} /></button>}
              <button type="button" className="icon-button clip-play" aria-label={playing ? "Pause animation" : "Play animation"}
                title={playing ? "Pause animation" : "Play animation"} disabled={!selectedClip} onClick={togglePlayback}>
                {playing ? <Pause size={16} fill="currentColor" /> : <Play size={16} fill="currentColor" />}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
