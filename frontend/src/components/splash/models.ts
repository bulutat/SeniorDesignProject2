// The things in the opening scene, built from simple shapes. No brand, no real product.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const paint = (color: number, roughness = 0.45) => new THREE.MeshStandardMaterial({ color, roughness });
const WHITE = 0xf4f7f5;
const METAL = 0x9fb0a5;
const DARK = 0x15211a;

function place<T extends THREE.Object3D>(object: T, x: number, y: number, z: number): T {
  object.position.set(x, y, z);
  return object;
}

const box = (w: number, h: number, d: number, color: number, radius = 0.02) =>
  new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, radius), paint(color));

const flat = (shape: THREE.BufferGeometry, color: number) =>
  new THREE.Mesh(shape, new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));

// The arrow of an energy label, pointing right.
function arrow(): THREE.Shape {
  const s = new THREE.Shape();
  s.moveTo(-0.22, -0.11);
  s.lineTo(0.12, -0.11);
  s.lineTo(0.26, 0);
  s.lineTo(0.12, 0.11);
  s.lineTo(-0.22, 0.11);
  return s;
}

export function fridge(): THREE.Group {
  const g = new THREE.Group();
  g.add(place(box(1.5, 3, 1.2, WHITE, 0.14), 0, 1.5, 0));
  g.add(place(box(1.44, 0.03, 0.02, METAL, 0.005), 0, 2.05, 0.6)); // between the two doors
  g.add(place(box(0.08, 0.55, 0.09, METAL, 0.035), -0.56, 2.45, 0.64));
  g.add(place(box(0.08, 0.8, 0.09, METAL, 0.035), -0.56, 1.45, 0.64));
  g.add(place(flat(new THREE.ShapeGeometry(arrow()), 0x00843d), 0.36, 1.72, 0.606));
  return g;
}

export interface Washer {
  group: THREE.Group;
  drum: THREE.Group; // the laundry, turned by the scene
}

export function washer(): Washer {
  const group = new THREE.Group();
  group.add(place(box(1.5, 1.75, 1.2, WHITE, 0.12), 0, 0.875, 0));
  group.add(place(box(1.44, 0.02, 0.02, METAL, 0.005), 0, 1.4, 0.6));
  const knob = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.1, 24), paint(METAL, 0.3));
  knob.rotation.x = Math.PI / 2;
  group.add(place(knob, 0.42, 1.56, 0.63));
  group.add(place(box(0.42, 0.12, 0.03, DARK, 0.015), -0.36, 1.56, 0.6));
  group.add(place(flat(new THREE.CircleGeometry(0.025, 12), 0x5fe08f), -0.04, 1.56, 0.62));

  group.add(place(flat(new THREE.CircleGeometry(0.46, 48), DARK), 0, 0.74, 0.605));
  const drum = place(new THREE.Group(), 0, 0.74, 0.625);
  [0x4a74b8, 0x2f8a57, 0xf9b200, 0xa9c2e6, 0x93cba9].forEach((color, i) => {
    const cloth = new THREE.Mesh(new THREE.SphereGeometry(0.15, 16, 12), paint(color, 0.9));
    const angle = -Math.PI / 2 + (i - 2) * 0.62;
    cloth.scale.set(1, 0.8, 0.25);
    drum.add(place(cloth, Math.cos(angle) * 0.25, Math.sin(angle) * 0.25, 0));
  });
  group.add(drum);
  const glass = flat(new THREE.CircleGeometry(0.46, 48), 0xbfe3d2);
  (glass.material as THREE.MeshBasicMaterial).transparent = true;
  (glass.material as THREE.MeshBasicMaterial).opacity = 0.18;
  group.add(place(glass, 0, 0.74, 0.69));
  group.add(place(new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.075, 16, 56), paint(METAL, 0.3)), 0, 0.74, 0.66));
  return { group, drum };
}

// A soft round shadow on the floor, instead of shadow maps.
export function floorShadow(width: number, depth: number): THREE.Mesh {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext("2d")!;
  const fade = ctx.createRadialGradient(64, 64, 8, 64, 64, 64);
  fade.addColorStop(0, "rgba(0, 0, 0, 0.45)");
  fade.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = fade;
  ctx.fillRect(0, 0, 128, 128);
  const material = new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(canvas), transparent: true, depthWrite: false,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, depth), material);
  mesh.rotation.x = -Math.PI / 2;
  return mesh;
}
