// The change of category: the appliance being moved to, with cold air or soap bubbles around it.
import * as THREE from "three";
import { fridge } from "../../scene3d/fridge";
import { risingLeaves } from "../../scene3d/leaves";
import { easeOut } from "../../scene3d/shared";
import { createStage } from "../../scene3d/stage";
import { washer } from "../../scene3d/washer";
import type { SceneKind } from "../../switchScene";
import type { StartScene } from "../SceneDialog";
import { bubbles, frost } from "./air";

interface Appliance { group: THREE.Group; move: (t: number) => void; height: number }

function appliance(kind: SceneKind): Appliance {
  if (kind === "wash") {
    const wash = washer();
    return { group: wash.group, move: wash.run, height: 1.8 };
  }
  const cold = fridge();
  return { group: cold.group, move: (t) => cold.open(easeOut((t - 0.4) / 0.9) * 1.15), height: 3 };
}

export const startSwitch = (kind: SceneKind): StartScene => (host) => {
  const thing = appliance(kind);
  const middle = thing.height / 2 + 0.15;
  const stage = createStage(host, { halfWidth: 1.6, halfHeight: thing.height * 0.95, lookAt: middle });
  const air = kind === "wash" ? bubbles() : frost();
  const leaves = risingLeaves(18, 6, 4);
  stage.scene.add(thing.group, air.points, leaves.mesh);

  stage.play((t) => {
    const p = easeOut(t / 0.8);
    thing.group.scale.setScalar(0.75 + 0.25 * p);
    thing.group.position.y = (1 - p) * -0.5;
    thing.group.rotation.y = -0.55 + 0.3 * p + Math.sin(t * 0.6) * 0.05;
    thing.move(t);
    air.update(t);
    leaves.update(t);
  });

  return stage.stop;
};
