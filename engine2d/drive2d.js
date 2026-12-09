const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

function parseArgs(argv) {
  let validate = false;
  const pos = [];
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--validate") validate = true;
    else pos.push(argv[i]);
  }
  if (pos.length < 3) {
    throw new Error("Usage: node drive2d.js [--validate] <html_path> <out_mp4> <duration> [fps]");
  }
  return {
    validate,
    scene: pos[0],
    out: pos[1],
    duration: parseFloat(pos[2]),
    fps: parseInt(pos[3] || "30", 10),
    width: 1080,
    height: 1920,
  };
}

async function openScenePage(browser, html, width, height, scaleFactor, errors) {
  const page = await browser.newPage({
    viewport: { width, height },
    deviceScaleFactor: scaleFactor,
  });
  page.on("pageerror", (err) => errors.push(`PageError: ${err.message}`)); page.on("console", (msg) => { if (msg.type() === "error") errors.push(`ConsoleError: ${msg.text()}`);
  });
  await page.setContent(html, { waitUntil: "load", timeout: 60000 });
  await page.evaluate(() =>
    Promise.race([
      document.fonts ? document.fonts.ready : Promise.resolve(),
      new Promise((r) => setTimeout(r, 2500)),
    ])
  );
  const hasSetTime = await page.evaluate(() => typeof window.__setTime === "function");
  if (!hasSetTime) {
    throw new Error("Scene is missing window.__setTime(t) function");
  }
  return page;
}

async function main() {
  const args = parseArgs(process.argv);
  const html = fs.readFileSync(args.scene, "utf8");
  const is3d = /\bTHREE\b|three(\.min)?\.js/i.test(html);
  const maxRenderMin = parseFloat(process.env.MAX_RENDER_MINUTES || "45");
  let scaleFactor = !args.validate && is3d ? 0.75 : 1;

  const browser = await chromium.launch({
    headless: true,
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu-sandbox",
      "--enable-webgl",
      "--use-gl=angle",
      "--use-angle=swiftshader",
      "--enable-unsafe-swiftshader",
      "--js-flags=--max-old-space-size=4096",
    ],
  });

  const errors = [];
  let page;
  try {
    page = await openScenePage(browser, html, args.width, args.height, scaleFactor, errors);

    if (args.validate) {
      const sampleTimes = [
        0.2,
        Math.max(0.5, args.duration * 0.25),
        Math.max(1.0, args.duration * 0.55),
        Math.max(1.2, args.duration - 0.5),
      ];
      const sceneDir = path.dirname(path.resolve(args.scene));
      for (let i = 0; i < sampleTimes.length; i++) {
        const t = sampleTimes[i];
        await page.evaluate((time) => {
          window.__setTime(time);
        }, t);
        await page.evaluate(() => new Promise((r) => requestAnimationFrame(r)));

        const check = await page.evaluate(() => {
          const textLen = (document.body.innerText || "").trim().length;
          const svgCount = document.querySelectorAll("svg").length;
          const canvasCount = document.querySelectorAll("canvas").length;
          return { textLen, svgCount, canvasCount, htmlLen: document.body.innerHTML.length };
        });

        if (errors.length > 0) {
          throw new Error(errors.join(" | "));
        }
        if (check.htmlLen < 120 || (check.svgCount === 0 && check.canvasCount === 0 && check.textLen === 0)) {
          throw new Error(`Blank or empty frame at t=${t.toFixed(2)}s`);
        }
        const shot = await page.screenshot({ type: "jpeg", quality: 80 });
        fs.writeFileSync(path.join(sceneDir, `val_${i}.jpg`), shot); } console.log("VALIDATION_OK"); return; }  const totalFrames = Math.max(1, Math.ceil(args.duration * args.fps));  const benchFrames = Math.min(8, totalFrames); const b0 = Date.now(); for (let i = 0; i < benchFrames; i++) { await page.evaluate((time) => { window.__setTime(time); }, (i / benchFrames) * args.duration); await page.screenshot({ type: "jpeg", quality: 92 }); } const benchRate = benchFrames / Math.max(0.1, (Date.now() - b0) / 1000); let estMin = totalFrames / Math.max(0.01, benchRate) / 60; console.log(`[drive2d] benchmark @ ${scaleFactor}x: ${benchRate.toFixed(2)} fps -> est ~${estMin.toFixed(1)}m for ${totalFrames} frames`);  if (estMin > maxRenderMin && scaleFactor > 0.5) { scaleFactor = 0.5; console.log(`[drive2d] est ${estMin.toFixed(1)}m > ${maxRenderMin}m budget; stepping down to${scaleFactor}x (540x960 -> 1080x1920)`);
      await page.close();
      page = await openScenePage(browser, html, args.width, args.height, scaleFactor, errors);
    }

    const outDir = path.dirname(path.resolve(args.out));
    const framesDir = path.join(outDir, "frames");
    fs.rmSync(framesDir, { recursive: true, force: true });
    fs.mkdirSync(framesDir, { recursive: true });

    const ffmpegArgs = [
      "-y",
      "-f", "image2pipe",
      "-vcodec", "mjpeg",
      "-r", String(args.fps),
      "-i", "-",
    ];
    if (scaleFactor !== 1) {
      ffmpegArgs.push("-vf", `scale=${args.width}:${args.height}:flags=bicubic`);
    }
    ffmpegArgs.push(
      "-c:v", "libx264",
      "-preset", "fast",
      "-crf", "18",
      "-pix_fmt", "yuv420p",
      "-movflags", "+faststart",
      args.out
    );

    const ffmpeg = spawn("ffmpeg", ffmpegArgs, { stdio: ["pipe", "inherit", "inherit"] });

    const ffmpegDone = new Promise((resolve, reject) => {
      ffmpeg.on("error", reject);
      ffmpeg.on("close", (code) => {
        if (code === 0) resolve();
        else reject(new Error(`ffmpeg exited with code ${code}`));
      });
    });

    const t0 = Date.now();
    for (let f = 0; f < totalFrames; f++) {
      const t = f / args.fps;
      await page.evaluate((time) => {
        window.__setTime(time);
      }, t);
      const buf = await page.screenshot({ type: "jpeg", quality: 92 });
      const framePath = path.join(framesDir, `frame_${String(f).padStart(6, "0")}.jpg`); fs.writeFileSync(framePath, buf); if (!ffmpeg.stdin.write(buf)) { await new Promise((resolve) => ffmpeg.stdin.once("drain", resolve)); } if (f + 1 === 25 \vert{}\vert{} (f + 1) \% 100 === 0 \vert{}\vert{} f + 1 === totalFrames) { const elapsed = (Date.now() - t0) / 1000; const rate = (f + 1) / Math.max(0.1, elapsed); const etaMin = ((totalFrames - (f + 1)) / Math.max(0.01, rate) / 60).toFixed(1); console.log(`[drive2d] frame ${f + 1}/${totalFrames} (${rate.toFixed(2)} fps, ${elapsed.toFixed(0)}s elapsed, ~${etaMin}m left)`);
      }
    }

    ffmpeg.stdin.end();
    await ffmpegDone;

    if (errors.length > 0) {
      throw new Error(errors.join(" | "));
    }
    fs.rmSync(framesDir, { recursive: true, force: true });
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err.stack || err.message || String(err));
  process.exit(1);
});
