// A small turning seed with leaves around it, above the assistant's welcome text.
import * as THREE from "three";
import { dispose, leafGeometry } from "../../scene3d/shared";

const LEAVES = 7;
const GREENS = [0x14532f, 0x2f8a57, 0x4ba947];

export function startOrb(host: HTMLElement): () => void {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(host.clientWidth, host.clientHeight);
  host.append(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 20);
  camera.position.set(0, 0, 4.8);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x0f3d2b, 2.2));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(2, 3, 4);
  scene.add(sun);

  const seed = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.56, 1),
    new THREE.MeshStandardMaterial({ color: 0x2f8a57, roughness: 0.55, flatShading: true }),
  );
  const ring = new THREE.Group();
  const shape = leafGeometry();
  for (let i = 0; i < LEAVES; i++) {
    const angle = (i / LEAVES) * Math.PI * 2;
    const leaf = new THREE.Mesh(
      shape, new THREE.MeshBasicMaterial({ color: GREENS[i % GREENS.length], side: THREE.DoubleSide }));
    leaf.position.set(Math.cos(angle), 0, Math.sin(angle));
    leaf.rotation.set(-Math.PI / 2 + 0.7, 0, angle);
    leaf.scale.setScalar(0.36);
    ring.add(leaf);
  }
  const tilted = new THREE.Group();
  tilted.rotation.set(0.45, 0, -0.35);
  tilted.add(ring);
  scene.add(seed, tilted);

  renderer.setAnimationLoop((now: number) => {
    const t = now / 1000;
    seed.rotation.set(t * 0.25, t * 0.4, 0);
    ring.rotation.y = t * 0.7;
    renderer.render(scene, camera);
  });

  return () => dispose(renderer, scene);
}
