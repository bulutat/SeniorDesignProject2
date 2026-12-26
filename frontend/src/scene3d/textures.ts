// Flat details drawn on a canvas and put on the appliances. No brand, no real product.
import * as THREE from "three";

function drawn(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d")!);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

// A flat sign that is not shaded, so that it stays readable.
export function sign(width: number, height: number, map: THREE.Texture): THREE.Mesh {
  return new THREE.Mesh(
    new THREE.PlaneGeometry(width, height),
    new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false }),
  );
}

const CLASS_COLORS = ["#00843d", "#4ba947", "#bdd630", "#fff200", "#fcb814", "#f36f21", "#e2001a"];

// The arrows of the EU energy scale, A at the top.
export const energyScale = () =>
  drawn(256, 320, (ctx) => {
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.roundRect(4, 4, 248, 312, 18);
    ctx.fill();
    CLASS_COLORS.forEach((color, i) => {
      const y = 26 + i * 40;
      const w = 70 + i * 19;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(22, y);
      ctx.lineTo(22 + w, y);
      ctx.lineTo(40 + w, y + 16);
      ctx.lineTo(22 + w, y + 32);
      ctx.lineTo(22, y + 32);
      ctx.fill();
      ctx.fillStyle = i > 1 && i < 5 ? "#15211a" : "#ffffff";
      ctx.font = "bold 24px sans-serif";
      ctx.fillText("ABCDEFG"[i], 32, y + 25);
    });
  });

// A dark display with glowing text, such as "4°C".
export const display = (text: string) =>
  drawn(256, 96, (ctx) => {
    ctx.fillStyle = "#101c16";
    ctx.beginPath();
    ctx.roundRect(2, 2, 252, 92, 20);
    ctx.fill();
    ctx.fillStyle = "#8ff0bc";
    ctx.font = "bold 46px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 128, 50);
  });

// The inside of a washing drum seen from the front: dark, with rows of holes.
export const drumInside = () =>
  drawn(256, 256, (ctx) => {
    const depth = ctx.createRadialGradient(128, 128, 10, 128, 128, 128);
    depth.addColorStop(0, "#0a120d");
    depth.addColorStop(1, "#40574a");
    ctx.fillStyle = depth;
    ctx.beginPath();
    ctx.arc(128, 128, 128, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "rgba(190, 227, 210, 0.45)";
    for (const [radius, holes] of [[46, 14], [72, 22], [98, 30]] as const) {
      for (let i = 0; i < holes; i++) {
        const a = (i / holes) * Math.PI * 2;
        ctx.beginPath();
        ctx.arc(128 + Math.cos(a) * radius, 128 + Math.sin(a) * radius, 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  });

// A soft round shadow on the floor, instead of shadow maps.
export function floorShadow(width: number, depth: number, strength = 0.45): THREE.Mesh {
  const map = drawn(128, 128, (ctx) => {
    const fade = ctx.createRadialGradient(64, 64, 8, 64, 64, 64);
    fade.addColorStop(0, `rgba(0, 0, 0, ${strength})`);
    fade.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = fade;
    ctx.fillRect(0, 0, 128, 128);
  });
  const mesh = sign(width, depth, map);
  mesh.rotation.x = -Math.PI / 2;
  return mesh;
}
