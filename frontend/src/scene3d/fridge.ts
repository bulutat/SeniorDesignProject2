// A fridge-freezer built from simple shapes. The upper door opens to a lit inside.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { paint, place } from "./shared";
import { display, energyScale, floorShadow, sign } from "./textures";

const WHITE = 0xf4f7f5;
const CHROME = 0xc9d6ce;

export const box = (w: number, h: number, d: number, material: THREE.Material, radius = 0.02) =>
  new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, radius), material);

// A bar handle standing on two short posts.
function handle(length: number): THREE.Group {
  const g = new THREE.Group();
  const chrome = paint(CHROME, 0.22, 0.9);
  g.add(place(box(0.07, length, 0.06, chrome, 0.03), 0, 0, 0.09));
  for (const y of [-length / 2 + 0.08, length / 2 - 0.08]) g.add(place(box(0.05, 0.05, 0.08, chrome), 0, y, 0.04));
  return g;
}

// What is seen when the door is open: walls, a light, glass shelves and a few things on them.
function inside(): THREE.Group {
  const g = new THREE.Group();
  const liner = () => paint(0xe3f4ec, 0.7);
  const glow = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xeafff4, emissiveIntensity: 0.55 });
  g.add(place(box(1.42, 1.86, 0.06, glow), 0, 2.02, -0.5));
  for (const x of [-0.71, 0.71]) g.add(place(box(0.08, 1.9, 1.04, liner()), x, 2.02, 0));
  g.add(place(box(1.5, 0.08, 1.04, liner()), 0, 2.97, 0));
  g.add(place(box(1.34, 0.06, 1.0, liner()), 0, 1.12, 0));
  for (const y of [1.62, 2.14, 2.58]) {
    const glass = new THREE.MeshStandardMaterial({ color: 0xbfe3d2, transparent: true, opacity: 0.55, roughness: 0.1 });
    g.add(place(box(1.34, 0.035, 0.9, glass, 0.01), 0, y, 0));
  }
  const bottle = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.34, 20), paint(0x4a74b8, 0.2));
  g.add(place(bottle, -0.4, 1.81, 0.1), place(box(0.34, 0.24, 0.3, paint(0xf9b200, 0.6), 0.04), 0.3, 1.76, 0.1));
  for (const [x, color] of [[-0.3, 0xd1493f], [-0.04, 0x4ba947], [0.24, 0xd1493f]] as const) {
    g.add(place(new THREE.Mesh(new THREE.SphereGeometry(0.12, 20, 16), paint(color, 0.4)), x, 2.28, 0.15));
  }
  return g;
}

export interface Fridge {
  group: THREE.Group;
  open: (angle: number) => void; // the upper door, in radians
}

export function fridge(): Fridge {
  const group = new THREE.Group();
  const white = () => paint(WHITE, 0.32, 0.08);
  group.add(place(box(1.5, 0.04, 1.14, paint(0x2b3a31, 0.8)), 0, 1.07, -0.03)); // shows as the gap
  group.add(place(box(1.5, 0.95, 1.2, white(), 0.1), 0, 0.575, 0)); // freezer drawer
  group.add(place(box(0.7, 0.05, 0.07, paint(CHROME, 0.22, 0.9), 0.02), 0, 0.93, 0.65));
  group.add(inside());

  const door = place(new THREE.Group(), -0.75, 0, 0.56); // hinged on the left
  door.add(place(box(1.5, 1.9, 0.14, white(), 0.07), 0.75, 2.05, 0));
  door.add(place(handle(0.95), 1.34, 1.85, 0.05));
  door.add(place(sign(0.52, 0.2, display("4°C")), 0.6, 2.66, 0.075));
  door.add(place(sign(0.42, 0.52, energyScale()), 0.42, 1.78, 0.075));
  group.add(door);

  for (const x of [-0.6, 0.6]) group.add(place(box(0.14, 0.1, 0.14, paint(0x1b2a21, 0.9)), x, 0.05, 0.4));
  group.add(place(floorShadow(2.4, 1.9), 0, 0.004, 0));
  return { group, open: (angle) => { door.rotation.y = -angle; } };
}
