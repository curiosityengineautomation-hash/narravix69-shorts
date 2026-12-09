const fs = require("fs");
const path = require("path");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

function parseArgs(argv) {
  const args = {
    scene: "",
    duration: 30,
    out: "out_2d.mp4",
    fps: 30,
    width: 1080,
    height: 1920,
    validate: false,
  };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--validate") args.validate = true;
    else if (a === "--scene") args.scene = argv[++i];
    else if (a === "--duration") args.duration = parseFloat(argv[++i]);
    else if (a === "--out") args.out = argv[++i];
    else if (a === "--fps") args.fps = parseInt(argv[++i], 10);
    else if (a === "--width") args.width = parseInt(argv[++i], 10);
    else if (a === "--height") args.height = parseInt(argv[++i], 10);
  }
  if (!args.scene) throw new Error("Missing --scene <path>");
  return args;
}

function isHtmlScene(source) {
  const head = source.trim().slice(0, 64).toLowerCase();
  return head.startsWith("<!doctype") || head.startsWith("<html");
}

function wrapLegacyJsAsHtml(jsSource, width, height) {
  return `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body { margin: 0; padding: 0; width: ${width}px; height: ${height}px; overflow: hidden; background: #0d1117; }
  canvas { display: block; width: ${width}px; height: ${height}px; }
</style>
</head>
<body>
<canvas id="c" width="${width}" height="${height}"></canvas>
<script>
const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
${jsSource}
window.__setTime = function(t) {
  if (typeof draw === "function") draw(ctx, t);
};
</script>
</body>
</html>`;
}

async function main() {
  const args = parseArgs(process.argv);
  const rawSource = fs.readFileSync(args.scene, "utf8");
  const html = isHtmlScene(rawSource)
    ? rawSource
    : wrapLegacyJsAsHtml(rawSource, args.width, args.height);

  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
  });

  const errors = [];
  try {
    const page = await browser.newPage({
      viewport: { width: args.width, height: args.height },
      deviceScaleFactor: 1,
    });

    page.on("pageerror", (err) => errors.push(`PageError: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`ConsoleError: ${msg.text()}`);
    });

    await page.setContent(html, { waitUntil: "load", timeout: 30000 });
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

    if (args.validate) {
      const sampleTimes = [
        0.2,
        Math.max(0.5, args.duration * 0.25),
        Math.max(1.0, args.duration * 0.55),
        Math.max(1.2, args.duration - 0.5),
      ];
      for (const t of sampleTimes) {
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
      }
      console.log("VALIDATION_OK");
      return;
    }

    const totalFrames = Math.max(1, Math.ceil(args.duration * args.fps));
    fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });

    const ffmpeg = spawn(
      "ffmpeg",
      [
        "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-r", String(args.fps),
        "-i", "-",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        args.out,
      ],
      { stdio: ["pipe", "inherit", "inherit"] }
    );

    const ffmpegDone = new Promise((resolve, reject) => {
      ffmpeg.on("error", reject);
      ffmpeg.on("close", (code) => {
        if (code === 0) resolve();
        else reject(new Error(`ffmpeg exited with code ${code}`));
      });
    });

    for (let f = 0; f < totalFrames; f++) {
      const t = f / args.fps;
      await page.evaluate((time) => {
        window.__setTime(time);
      }, t);
      const buf = await page.screenshot({ type: "jpeg", quality: 92 });
      if (!ffmpeg.stdin.write(buf)) {
        await new Promise((resolve) => ffmpeg.stdin.once("drain", resolve));
      }
    }

    ffmpeg.stdin.end();
    await ffmpegDone;

    if (errors.length > 0) {
      throw new Error(errors.join(" | "));
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err.stack || err.message || String(err));
  process.exit(1);
});
