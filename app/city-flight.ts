import { AnimationMixer, LoopOnce } from "three";
import type { GLTF } from "three/addons/loaders/GLTFLoader.js";

export function createCityFlight(gltf: GLTF) {
  const metadata: unknown = gltf.scene.userData.formbankFlight;
  if (typeof metadata !== "object" || metadata === null) return;
  const { name, approach } = metadata as Record<string, unknown>;
  if (typeof name !== "string") return;
  const clip = gltf.animations.find((animation) => animation.name === name);
  if (!clip || !Number.isFinite(clip.duration) || clip.duration <= 0) return;

  const { duration } = clip;
  const mixer = new AnimationMixer(gltf.scene);
  const action = mixer.clipAction(clip).setLoop(LoopOnce, 1);
  action.play();
  action.paused = true;

  let playing = false;
  let time = 0;
  let lastUpdate = 0;

  function seek(seconds: number) {
    time = Math.max(0, Math.min(seconds, duration));
    if (time >= duration) playing = false;
    action.time = time;
    mixer.update(0);
    gltf.scene.updateMatrixWorld(true);
    return time;
  }

  seek(0);

  return {
    duration,
    approach: typeof approach === "number" && Number.isFinite(approach)
      ? Math.min(duration, Math.max(0, approach)) : undefined,
    get playing() { return playing; },
    get time() { return time; },
    seek,
    setPlaying(next: boolean) {
      if (next && time >= duration) seek(0);
      playing = next;
    },
    tick(delta: number) {
      if (!playing) return false;
      seek(time + delta);
      if (playing && Math.abs(time - lastUpdate) < 0.1) return false;
      lastUpdate = time;
      return true;
    },
    dispose() { mixer.stopAllAction(); mixer.uncacheRoot(gltf.scene); },
  };
}
