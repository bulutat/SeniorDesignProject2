// The frame around a scene: renderer, soft studio light, a camera that keeps the scene in view and
// a clock. Used by the opening scene and the category change.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { dispose } from "./shared";

export interface View {
  halfWidth: number; // what must fit on the screen, around the point looked at
  halfHeight: number;
  lookAt: number; // height of that point
}

export interface Stage {
  scene: THREE.Scene;
  // `update` gets the seconds since the first drawn frame; `zoom` > 1 moves the camera back.
  play: (update: (t: number) => void, zoom?: (t: number) => number) => void;
  stop: () => void;
}

export function createStage(host: HTMLElement, view: View): Stage {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.NeutralToneMapping; // keeps the site's colours
  host.append(renderer.domElement);

  const scene = new THREE.Scene();
  const room = new RoomEnvironment();
  const generator = new THREE.PMREMGenerator(renderer);
  scene.environment = generator.fromScene(room, 0.04).texture; // reflections on paint and metal
  scene.environmentIntensity = 0.55;
  room.dispose();
  generator.dispose();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x1f4a34, 0.9));
  const sun = new THREE.DirectionalLight(0xffffff, 1.5);
  sun.position.set(3, 6, 5);
  const rim = new THREE.DirectionalLight(0x8fe8bb, 1.4); // a green edge from behind
  rim.position.set(-4, 3, -3);
  scene.add(sun, rim);

  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  let distance = 10;
  const aim = (zoom: number) => {
    camera.position.set(0, view.lookAt + distance * zoom * 0.18, distance * zoom);
    camera.lookAt(0, view.lookAt, 0);
  };
  const resize = () => {
    const { clientWidth: width, clientHeight: height } = host;
    renderer.setSize(width, height);
    camera.aspect = width / Math.max(height, 1);
    const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    distance = Math.max(view.halfHeight / half, view.halfWidth / (half * camera.aspect));
    camera.updateProjectionMatrix();
    aim(1);
  };
  resize();
  window.addEventListener("resize", resize);

  return {
    scene,
    play(update, zoom = () => 1) {
      let first: number | undefined;
      renderer.setAnimationLoop((now: number) => {
        // The first frame draws everything once, which can be slow on some graphics drivers. The
        // clock starts after it, so that the movement does not jump.
        const t = first === undefined ? 0 : Math.max(0, now - first) / 1000;
        update(t);
        aim(zoom(t));
        renderer.render(scene, camera);
        first ??= performance.now();
      });
    },
    stop() {
      window.removeEventListener("resize", resize);
      dispose(renderer, scene);
    },
  };
}
