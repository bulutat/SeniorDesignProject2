// Which scene plays when the user moves to another category. Pure, so that it can be tested.
export type SceneKind = "cold" | "wash";

const SCENES: ReadonlyMap<string, SceneKind> = new Map([
  ["refrigerator", "cold"],
  ["washing_machine", "wash"],
]);

interface Device { reducedMotion: boolean; webgl: boolean }

export function switchScene(from: string | null, to: string, device: Device): SceneKind | null {
  if (from === null || from === to || device.reducedMotion || !device.webgl) return null;
  return SCENES.get(to) ?? null;
}
