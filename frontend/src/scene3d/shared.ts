// Small parts used by every three.js scene.
import * as THREE from "three";

export const paint = (color: number, roughness = 0.45, metalness = 0) =>
  new THREE.MeshStandardMaterial({ color, roughness, metalness });

export function place<T extends THREE.Object3D>(object: T, x: number, y: number, z: number): T {
  object.position.set(x, y, z);
  return object;
}

export const easeOut = (p: number) => 1 - (1 - Math.min(Math.max(p, 0), 1)) ** 3;

// Frees the graphics memory of a scene and takes its canvas off the page.
export function dispose(renderer: THREE.WebGLRenderer, scene: THREE.Scene): void {
  renderer.setAnimationLoop(null);
  scene.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) return;
    object.geometry.dispose();
    const material = object.material as THREE.MeshBasicMaterial;
    material.map?.dispose();
    material.dispose();
  });
  scene.environment?.dispose();
  renderer.dispose();
  renderer.forceContextLoss(); // browsers allow only a few WebGL contexts at a time
  renderer.domElement.remove();
}
