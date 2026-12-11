// Cast outfits and hand props for "The Man Who Vanished at 10,000 Feet" (D.B. Cooper, 1971).
import { Pen, Outfit, HANDS } from "../bridge/toon";
export { CITIZEN, POLICE } from "../mona/mparts";

const INK = "#1c1c22";

export const COOPER: Outfit = {
  jacket: "#1a1c24",
  pants: "#181a22",
  boots: "#0b0b0e",
  hat: "none",
  hair: "#2a2018",
  skin: "#f0c8a0",
  buttons: "#c9ced8",
  build: "adult",
};

export const ATTENDANT: Outfit = {
  jacket: "#b82934",
  pants: "#1d2740",
  dress: "#b82934",
  boots: "#16161c",
  hat: "none",
  hair: "#5a3820",
  skin: "#f3ccb0",
  buttons: "#f0c850",
  build: "adult",
};

export const PILOT: Outfit = {
  jacket: "#1c2438",
  pants: "#1a2030",
  boots: "#101014",
  hat: "cap",
  cap: "#1c2438",
  moustache: "#4a3828",
  skin: "#ecc09b",
  buttons: "#e4c254",
  build: "adult",
};

export const FBI: Outfit = {
  jacket: "#2c303a",
  pants: "#242832",
  boots: "#101014",
  hat: "none",
  hair: "#2b221a",
  skin: "#eac09a",
  buttons: "#d0d4dc",
  build: "adult",
};

export const BOY: Outfit = {
  jacket: "#3b6e9c",
  pants: "#4b5a3c",
  boots: "#3c2b1e",
  hat: "cap",
  cap: "#c84632",
  skin: "#f4cca8",
  buttons: "#e8e8ea",
  build: "child",
};

/** Cooper's iconic wrap-around dark sunglasses + black clip-on tie */
export const shades = (p: Pen) => {
  const g = p.g;
  g.save();
  g.fillStyle = "#0e1016";
  g.strokeStyle = INK;
  g.lineWidth = 4;
  g.beginPath();
  g.roundRect(228, 272, 66, 44, 10);
  g.roundRect(306, 272, 66, 44, 10);
  g.fill();
  g.stroke();
  g.beginPath();
  g.moveTo(294, 288);
  g.lineTo(306, 288);
  g.stroke();
  // subtle lens glint
  g.strokeStyle = "rgba(255,255,255,0.45)";
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(238, 282);
  g.lineTo(256, 304);
  g.moveTo(316, 282);
  g.lineTo(334, 304);
  g.stroke();
  g.restore();
};

export const notePaper = (p: Pen, hand: "l" | "r" = "r") => {
  const g = p.g;
  const [x, y] = HANDS[hand];
  g.save();
  g.translate(x, y - 34);
  g.rotate(-0.18);
  g.fillStyle = "#fbf6e6";
  g.strokeStyle = INK;
  g.lineWidth = 4;
  g.fillRect(-38, -26, 76, 52);
  g.strokeRect(-38, -26, 76, 52);
  g.fillStyle = "#c82828";
  g.fillRect(-26, -10, 52, 6);
  g.fillStyle = "#333";
  g.fillRect(-26, 4, 42, 4);
  g.restore();
};

export const bourbonGlass = (p: Pen, hand: "l" | "r" = "l") => {
  const g = p.g;
  const [x, y] = HANDS[hand];
  g.save();
  g.translate(x, y - 24);
  g.fillStyle = "rgba(220,238,255,0.55)";
  g.strokeStyle = INK;
  g.lineWidth = 4;
  g.fillRect(-18, -28, 36, 44);
  g.strokeRect(-18, -28, 36, 44);
  g.fillStyle = "#c87a24";
  g.fillRect(-15, -6, 30, 19);
  g.restore();
};

export const briefcaseHand = (p: Pen, hand: "l" | "r" = "r") => {
  const g = p.g;
  const [x, y] = HANDS[hand];
  g.save();
  g.translate(x, y + 14);
  g.fillStyle = "#1c1e24";
  g.strokeStyle = INK;
  g.lineWidth = 5;
  g.fillRect(-46, -28, 92, 58);
  g.strokeRect(-46, -28, 92, 58);
  g.strokeRect(-16, -42, 32, 14);
  g.fillStyle = "#d9b44a";
  g.fillRect(-24, -10, 10, 12);
  g.fillRect(14, -10, 10, 12);
  g.restore();
};

export const cashBundle = (p: Pen, hand: "l" | "r" = "r") => {
  const g = p.g;
  const [x, y] = HANDS[hand];
  g.save();
  for (let k = -1; k <= 1; k++) {
    g.save();
    g.translate(x + k * 8, y - 22 - Math.abs(k) * 4);
    g.rotate(k * 0.16);
    g.fillStyle = "#88b878";
    g.strokeStyle = INK;
    g.lineWidth = 4;
    g.fillRect(-20, -48, 40, 62);
    g.strokeRect(-20, -48, 40, 62);
    g.fillStyle = "#486e3e";
    g.fillRect(-20, -24, 40, 12);
    g.restore();
  }
  g.restore();
};

export const flashlight = (p: Pen, hand: "l" | "r" = "r") => {
  const g = p.g;
  const [x, y] = HANDS[hand];
  g.save();
  g.translate(x, y - 20);
  g.rotate(-0.4);
  g.fillStyle = "#3a404c";
  g.strokeStyle = INK;
  g.lineWidth = 4;
  g.fillRect(-12, -32, 24, 62);
  g.strokeRect(-12, -32, 24, 62);
  g.fillStyle = "#ffe87a";
  g.fillRect(-16, -42, 32, 12);
  g.strokeRect(-16, -42, 32, 12);
  g.restore();
};
