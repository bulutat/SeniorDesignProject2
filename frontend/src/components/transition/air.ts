// What drifts around the appliance: cold air out of the open fridge, or soap bubbles.
import * as THREE from "three";

const spread = (i: number, step: number) => (i * step) % 1;

interface Air { points: THREE.InstancedMesh; update: (t: number) => void }

function cloud(count: number, geometry: THREE.BufferGeometry, material: THREE.Material,
               move: (i: number, t: number, at: THREE.Object3D) => void): Air {
  const points = new THREE.InstancedMesh(geometry, material, count);
  const one = new THREE.Object3D();
  const update = (t: number) => {
    for (let i = 0; i < count; i++) {
      move(i, t, one);
      one.updateMatrix();
      points.setMatrixAt(i, one.matrix);
    }
    points.instanceMatrix.needsUpdate = true;
  };
  update(0);
  return { points, update };
}

// Ice flakes that leave the fridge forwards and sink.
export const frost = () =>
  cloud(70, new THREE.OctahedronGeometry(0.035),
    new THREE.MeshBasicMaterial({ color: 0xd8f3ff, transparent: true, opacity: 0.85 }),
    (i, t, at) => {
      const p = (t * (0.28 + spread(i, 0.5698) * 0.3) + spread(i, 0.3719)) % 1;
      at.position.set(
        (spread(i, 0.618) - 0.5) * (1.2 + p * 2.6), 2.6 - p * 2.1 + Math.sin(t * 2 + i) * 0.08,
        0.4 + p * (0.8 + spread(i, 0.7548)));
      at.rotation.set(t + i, t * 1.3 + i, 0);
      const seen = Math.min(Math.max((t - 0.5) / 0.6, 0), 1); // only once the door is open
      at.scale.setScalar(seen * Math.sin(p * Math.PI) * (0.6 + spread(i, 0.4142)));
    });

export const bubbles = () =>
  cloud(46, new THREE.SphereGeometry(0.11, 20, 14),
    new THREE.MeshStandardMaterial({
      color: 0xdff6ff, emissive: 0x6fb7d6, emissiveIntensity: 0.35, transparent: true, opacity: 0.4, roughness: 0.05,
      metalness: 0.6, depthWrite: false,
    }),
    (i, t, at) => {
      const y = (spread(i, 0.3719) * 3.6 + t * (0.45 + spread(i, 0.5698) * 0.5)) % 3.6;
      at.position.set(
        (spread(i, 0.618) - 0.5) * 4.6 + Math.sin(t * 1.6 + i) * 0.12, y - 0.3,
        -1.2 + spread(i, 0.7548) * 2.6);
      at.scale.setScalar((0.35 + spread(i, 0.4142) * 1.1) * Math.min(y * 2, 1, (3.6 - y) * 2));
    });
