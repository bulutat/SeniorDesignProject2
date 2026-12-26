// The opening scene: a fridge and a washing machine with leaves rising around them.
import * as THREE from "three";
import { dispose, leafGeometry } from "../../scene3d/shared";
import { floorShadow, fridge, washer } from "./models";

const LEAVES = 40;
const LEAF_GREENS = [0x93cba9, 0x4ba947, 0xcfe8da];
const HEIGHT = 4.8; // leaves start again at the floor after rising this far
const HALF_VIEW = { width: 2.4, height: 3 }; // what must fit on the screen

const easeOut = (p: number) => 1 - (1 - Math.min(Math.max(p, 0), 1)) ** 3;

// Where each leaf starts. A fixed pattern, so the scene looks the same every time.
const spread = (i: number, step: number) => (i * step) % 1;
const leaf = (i: number) => ({
  x: (spread(i, 0.618) - 0.5) * 7,
  y: spread(i, 0.3719) * HEIGHT,
  z: -1.8 + spread(i, 0.7548) * 2,
  speed: 0.22 + spread(i, 0.5698) * 0.35,
  size: 0.1 + spread(i, 0.4142) * 0.13,
  phase: i * 1.7,
});

export function startScene(host: HTMLElement): () => void {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  host.append(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x3d6b52, 2));
  const sun = new THREE.DirectionalLight(0xffffff, 1.3);
  sun.position.set(3, 6, 5);
  scene.add(sun);

  const stage = new THREE.Group();
  const cold = fridge();
  const wash = washer();
  cold.position.x = -0.9;
  wash.group.position.x = 0.9;
  const shadow = floorShadow(5.2, 2.6);
  stage.add(cold, wash.group, shadow);
  scene.add(stage);

  const leaves = new THREE.InstancedMesh(
    leafGeometry(), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), LEAVES);
  const color = new THREE.Color();
  for (let i = 0; i < LEAVES; i++) leaves.setColorAt(i, color.set(LEAF_GREENS[i % LEAF_GREENS.length]));
  scene.add(leaves);

  const resize = () => {
    const { clientWidth: width, clientHeight: height } = host;
    renderer.setSize(width, height);
    camera.aspect = width / Math.max(height, 1);
    const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const distance = Math.max(HALF_VIEW.height / half, HALF_VIEW.width / (half * camera.aspect));
    camera.position.set(0, 1.6 + distance * 0.18, distance);
    camera.lookAt(0, 1.6, 0);
    camera.updateProjectionMatrix();
  };
  resize();
  window.addEventListener("resize", resize);

  const one = new THREE.Object3D();
  let first: number | undefined;
  renderer.setAnimationLoop((now: number) => {
    // The first frame draws everything once, which can be slow on some graphics drivers. The clock
    // starts after it, so that the movement does not jump.
    const t = first === undefined ? 0 : Math.max(0, now - first) / 1000;
    [cold, wash.group].forEach((thing, i) => {
      const p = easeOut((t - i * 0.25) / 1.1);
      thing.scale.setScalar(0.6 + 0.4 * p);
      thing.position.y = (1 - p) * -0.8;
    });
    stage.rotation.y = -0.32 + Math.sin(t * 0.55) * 0.14;
    wash.drum.rotation.z = -t * 2.4;
    for (let i = 0; i < LEAVES; i++) {
      const at = leaf(i);
      const y = (at.y + t * at.speed) % HEIGHT;
      one.position.set(at.x + Math.sin(t + at.phase) * 0.22, y - 0.2, at.z);
      one.rotation.set(Math.sin(t * 0.9 + at.phase) * 0.7, t * 0.8 + at.phase, Math.sin(at.phase) * 1.2);
      one.scale.setScalar(at.size * easeOut(y / 0.5) * easeOut((HEIGHT - y) / 0.8));
      one.updateMatrix();
      leaves.setMatrixAt(i, one.matrix);
    }
    leaves.instanceMatrix.needsUpdate = true;
    renderer.render(scene, camera);
    first ??= performance.now();
  });

  return () => {
    window.removeEventListener("resize", resize);
    dispose(renderer, scene);
  };
}
