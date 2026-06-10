import { chromium } from "@playwright/test";
import { mkdirSync } from "node:fs";

const url = process.env.SIM_URL || "http://127.0.0.1:8765/";
mkdirSync("artifacts", { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 768 }, deviceScaleFactor: 1 });
await page.goto(url, { waitUntil: "networkidle" });
await page.waitForSelector("#sim-canvas");
await page.waitForTimeout(1200);

const result = await page.evaluate(() => {
  const canvas = document.querySelector("#sim-canvas");
  const rect = canvas.getBoundingClientRect();
  const sample = document.createElement("canvas");
  sample.width = Math.min(320, canvas.width);
  sample.height = Math.min(180, canvas.height);
  const ctx = sample.getContext("2d");
  ctx.drawImage(canvas, 0, 0, sample.width, sample.height);
  const data = ctx.getImageData(0, 0, sample.width, sample.height).data;
  let colored = 0;
  let dark = 0;
  for (let i = 0; i < data.length; i += 16) {
    const r = data[i];
    const g = data[i + 1];
    const b = data[i + 2];
    if (Math.max(r, g, b) - Math.min(r, g, b) > 10) colored += 1;
    if (r + g + b < 120) dark += 1;
  }
  return {
    width: rect.width,
    height: rect.height,
    colored,
    dark,
    readout: document.querySelector("#pose-readout")?.textContent || "",
  };
});

await page.screenshot({ path: "artifacts/robotkol-sim-desktop.png", fullPage: true });
await page.setViewportSize({ width: 390, height: 844 });
await page.waitForTimeout(700);
await page.screenshot({ path: "artifacts/robotkol-sim-mobile.png", fullPage: true });
await browser.close();

if (result.width < 600 || result.height < 400) {
  throw new Error(`Canvas size too small: ${JSON.stringify(result)}`);
}
if (result.colored < 60 || result.dark < 10) {
  throw new Error(`Canvas appears blank: ${JSON.stringify(result)}`);
}
if (!result.readout.includes("Tepsi ucu")) {
  throw new Error(`Readout missing: ${JSON.stringify(result)}`);
}
console.log(JSON.stringify(result, null, 2));
