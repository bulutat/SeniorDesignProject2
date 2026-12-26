// Parts used by both three.js scenes (the opening scene and the assistant's leaves).
import * as THREE from "three";

export function leafGeometry(): THREE.ShapeGeometry {
  const s = new THREE.Shape();
  s.moveTo(0, -0.5);
  s.quadraticCurveTo(0.45, -0.1, 0, 0.5);
  s.quadraticCurveTo(-0.45, -0.1, 0, -0.5);
  return new THREE.ShapeGeometry(s);
}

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
  renderer.dispose();
  renderer.forceContextLoss(); // browsers allow only a few WebGL contexts at a time
  renderer.domElement.remove();
}
