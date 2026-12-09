const fs = require("fs");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

async function main() {
  const args = process.argv.slice(2);
  const validateOnly = args.includes("--validate");
  const pos = args.filter((a) => a !== "--validate");
  const [htmlPath, outMp4, durStr, fpsStr] = pos;
  const duration = parseFloat(durStr || "30");
  const fps = parseInt(fpsStr || "30", 10);

  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  try {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text());
    });

    await page.goto("file://" + fs.realpathSync(htmlPath), { waitUntil: "load" });
    await page.evaluate(() => document.fonts && document.fonts.ready);

    if (validateOnly) {
      const checks = [0.2, duration * 0.25, duration * 0.5, duration * 0.75, Math.max(0.5, duration - 0.5)];
      for (const t of checks) {
        await page.evaluate((time) => window.renderFrame(time), t);
      }
      if (errors.length) {
        console.error("JS_ERRORS:" + errors.join(" | "));
        process.exit(1);
      }
      console.log("VALID_OK");
      return;
    }

    const ff = spawn("ffmpeg", [
      "-y", "-loglevel", "error",
      "-f", "image2pipe", "-vcodec", "mjpeg", "-r", String(fps), "-i", "-",
      "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
      outMp4,
    ]);

    let ffErr = "";
    ff.stderr.on("data", (d) => (ffErr += d.toString()));
    const ffDone = new Promise((res, rej) => {
      ff.on("close", (code) => (code === 0 ? res() : rej(new Error(ffErr || `ffmpeg exit ${code}`))));
    });

    const total = Math.ceil(duration * fps);
    for (let i = 0; i < total; i++) {
      const t = i / fps;
      await page.evaluate((time) => window.renderFrame(time), t);
      const buf = await page.screenshot({ type: "jpeg", quality: 92 });
      if (!ff.stdin.write(buf)) {
        await new Promise((r) => ff.stdin.once("drain", r));
      }
      if (i % 150 === 0) console.log(`frame ${i}/${total}`);
    }
    ff.stdin.end();
    await ffDone;
  } finally {
    await browser.close();
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
