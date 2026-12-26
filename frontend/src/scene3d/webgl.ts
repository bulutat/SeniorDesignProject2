// Whether this browser can draw three.js scenes. No three.js import here: this is asked before it is loaded.
let supported: boolean | undefined;

export function hasWebGL(): boolean {
  supported ??= document.createElement("canvas").getContext("webgl2") !== null;
  return supported;
}
