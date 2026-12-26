// The opening scene: a fridge and a washing machine arrive, the fridge door opens, the washer runs.
import * as THREE from "three";
import { fridge } from "../../scene3d/fridge";
import { risingLeaves } from "../../scene3d/leaves";
import { easeOut } from "../../scene3d/shared";
import { createStage } from "../../scene3d/stage";
import { floorShadow } from "../../scene3d/textures";
import { washer } from "../../scene3d/washer";

export function startScene(host: HTMLElement): () => void {
  const stage = createStage(host, { halfWidth: 2.4, halfHeight: 3, lookAt: 1.6 });
  const set = new THREE.Group();
  const cold = fridge();
  const wash = washer();
  cold.group.position.x = -0.92;
  wash.group.position.x = 0.92;
  set.add(cold.group, wash.group, floorShadow(6, 3.2, 0.28));
  const leaves = risingLeaves(46, 7, 4.8);
  stage.scene.add(set, leaves.mesh);

  stage.play((t) => {
    [cold.group, wash.group].forEach((thing, i) => {
      const p = easeOut((t - i * 0.25) / 1.1);
      thing.scale.setScalar(0.6 + 0.4 * p);
      thing.position.y = (1 - p) * -0.8;
    });
    set.rotation.y = -0.3 + Math.sin(t * 0.55) * 0.12;
    cold.open(easeOut((t - 1.6) / 1.3) * 1.15);
    wash.run(t);
    leaves.update(t);
  }, (t) => 1.16 - 0.16 * easeOut(t / 2.2)); // the camera moves in

  return stage.stop;
}
