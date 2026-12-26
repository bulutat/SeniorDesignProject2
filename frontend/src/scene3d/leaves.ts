// Leaves rising through a scene, and the shape of one leaf.
import * as THREE from "three";
import { easeOut } from "./shared";

const GREENS = [0x93cba9, 0x4ba947, 0xcfe8da, 0x2f8a57];

// A pointed leaf, folded a little along its middle so that light moves over it.
export function leafGeometry(): THREE.BufferGeometry {
  const outline = new THREE.Shape();
  outline.moveTo(0, -0.5);
  outline.quadraticCurveTo(0.45, -0.1, 0, 0.5);
  outline.quadraticCurveTo(-0.45, -0.1, 0, -0.5);
  const geometry = new THREE.ShapeGeometry(outline, 12);
  const points = geometry.attributes.position;
  for (let i = 0; i < points.count; i++) {
    const x = points.getX(i);
    const y = points.getY(i);
    points.setZ(i, Math.abs(x) * 0.5 + y * y * 0.35);
  }
  geometry.computeVertexNormals();
  return geometry;
}

// Where each leaf starts. A fixed pattern, so a scene looks the same every time.
const spread = (i: number, step: number) => (i * step) % 1;

export function risingLeaves(count: number, width: number, height: number) {
  const mesh = new THREE.InstancedMesh(
    leafGeometry(), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.6 }), count);
  const color = new THREE.Color();
  for (let i = 0; i < count; i++) mesh.setColorAt(i, color.set(GREENS[i % GREENS.length]));
  const one = new THREE.Object3D();

  const update = (t: number) => {
    for (let i = 0; i < count; i++) {
      const phase = i * 1.7;
      const y = (spread(i, 0.3719) * height + t * (0.22 + spread(i, 0.5698) * 0.35)) % height;
      one.position.set(
        (spread(i, 0.618) - 0.5) * width + Math.sin(t + phase) * 0.22, y - 0.2,
        -1.8 + spread(i, 0.7548) * 2.4);
      one.rotation.set(Math.sin(t * 0.9 + phase) * 0.9, t * 0.8 + phase, Math.sin(phase) * 1.2);
      const size = 0.12 + spread(i, 0.4142) * 0.16;
      one.scale.setScalar(size * easeOut(y / 0.5) * easeOut((height - y) / 0.8));
      one.updateMatrix();
      mesh.setMatrixAt(i, one.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  };
  update(0);
  return { mesh, update };
}
