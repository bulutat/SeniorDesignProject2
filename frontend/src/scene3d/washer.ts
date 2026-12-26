// A washing machine built from simple shapes, with a turning load, water and bubbles.
import * as THREE from "three";
import { box } from "./fridge";
import { paint, place } from "./shared";
import { display, drumInside, floorShadow, sign } from "./textures";

const WHITE = 0xf4f7f5;
const CHROME = 0xc9d6ce;
const RADIUS = 0.47; // of the window
const BUBBLES = 9;

// The water line in the window: a half disc whose flat edge waves.
function water() {
  const geometry = new THREE.CircleGeometry(RADIUS, 48, Math.PI, Math.PI);
  const material = new THREE.MeshBasicMaterial({ color: 0x6fb4e8, transparent: true, opacity: 0.42, depthWrite: false });
  const mesh = new THREE.Mesh(geometry, material);
  const points = geometry.attributes.position;
  const rest = Float32Array.from(points.array as Float32Array);
  const wave = (t: number) => {
    for (let i = 0; i < points.count; i++) {
      const x = rest[i * 3];
      if (rest[i * 3 + 1] > -0.001) points.setY(i, Math.sin(x * 9 + t * 4) * 0.035 - 0.06);
    }
    points.needsUpdate = true;
  };
  return { mesh, wave };
}

export interface Washer {
  group: THREE.Group;
  run: (t: number) => void; // the drum turns, the water moves and bubbles rise
}

export function washer(): Washer {
  const group = new THREE.Group();
  const white = () => paint(WHITE, 0.32, 0.08);
  const chrome = () => paint(CHROME, 0.22, 0.9);
  group.add(place(box(1.5, 1.75, 1.2, white(), 0.11), 0, 0.925, 0));
  group.add(place(box(1.44, 0.016, 0.02, paint(0x9fb0a5), 0.004), 0, 1.45, 0.601));
  group.add(place(box(0.44, 0.2, 0.02, paint(0xe7eee9, 0.4), 0.03), -0.45, 1.62, 0.6)); // detergent drawer
  group.add(place(sign(0.36, 0.135, display("40°  1400")), 0.05, 1.62, 0.612));
  const knob = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.13, 0.11, 32), chrome());
  knob.rotation.x = Math.PI / 2;
  group.add(place(knob, 0.49, 1.62, 0.64), place(box(0.02, 0.08, 0.02, paint(0x15211a)), 0.49, 1.66, 0.7));

  const inside = new THREE.Mesh(
    new THREE.CircleGeometry(RADIUS, 56), new THREE.MeshBasicMaterial({ map: drumInside() }));
  group.add(place(inside, 0, 0.78, 0.606));
  const load = place(new THREE.Group(), 0, 0.78, 0.63);
  [0x4a74b8, 0x2f8a57, 0xf9b200, 0xa9c2e6, 0x93cba9].forEach((color, i) => {
    const cloth = new THREE.Mesh(new THREE.TorusKnotGeometry(0.09, 0.045, 48, 8), paint(color, 0.85));
    const angle = -Math.PI / 2 + (i - 2) * 0.66;
    cloth.scale.set(1, 1, 0.25);
    cloth.rotation.z = i;
    load.add(place(cloth, Math.cos(angle) * 0.25, Math.sin(angle) * 0.25, 0));
  });
  const wet = water();
  group.add(load, place(wet.mesh, 0, 0.78, 0.67));
  const bubbles = Array.from({ length: BUBBLES }, () => {
    const bubble = new THREE.Mesh(
      new THREE.SphereGeometry(0.022, 12, 8),
      new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7 }));
    group.add(bubble);
    return bubble;
  });

  const glass = new THREE.MeshStandardMaterial({
    color: 0xd9f2e7, transparent: true, opacity: 0.16, roughness: 0.04, metalness: 0.6, depthWrite: false,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.66, 40, 16, 0, Math.PI * 2, 0, 0.8), glass);
  dome.rotation.x = Math.PI / 2;
  group.add(place(dome, 0, 0.78, 0.245));
  group.add(place(new THREE.Mesh(new THREE.TorusGeometry(RADIUS, 0.028, 16, 64), paint(0x34453b, 0.8)), 0, 0.78, 0.63));
  group.add(place(new THREE.Mesh(new THREE.TorusGeometry(RADIUS + 0.09, 0.07, 20, 72), chrome()), 0, 0.78, 0.66));
  group.add(place(box(0.07, 0.24, 0.07, chrome(), 0.025), RADIUS + 0.1, 0.78, 0.74)); // door handle
  for (const x of [-0.6, 0.6]) group.add(place(box(0.14, 0.1, 0.14, paint(0x1b2a21, 0.9)), x, 0.05, 0.4));
  group.add(place(floorShadow(2.4, 1.9), 0, 0.004, 0));

  const run = (t: number) => {
    load.rotation.z = -t * 2.4;
    wet.wave(t);
    bubbles.forEach((bubble, i) => {
      const p = (t * (0.35 + (i % 3) * 0.12) + i / BUBBLES) % 1;
      bubble.position.set(Math.sin(i * 2.4) * 0.3 + Math.sin(t * 3 + i) * 0.02, 0.45 + p * 0.55, 0.69);
      bubble.scale.setScalar((0.5 + (i % 4) * 0.25) * Math.sin(p * Math.PI));
    });
  };
  run(0);
  return { group, run };
}
