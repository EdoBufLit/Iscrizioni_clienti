const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");

const copies = [
  ["assets/audio/welcome_hud_audio.wav", "public/welcome_hud_audio.wav"],
  ["assets/logo.png", "public/logo-transparent.png"],
  ["assets/sfx/rise/rise.mp3", "assets/sfx/rise/rise1.mp3"],
  [
    "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs.mp3",
    "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs (1).mp3",
  ],
  ["assets/sfx/whoosh/logo_whoosh.mp3", "assets/sfx/whoosh/whoosh1.mp3"],
  ["assets/sfx/sparkle/sparkle.mp3", "assets/sfx/sparkle/sparkle1.mp3"],
];

// `public/` and the SFX directories are fingerprinted inputs for both the
// Python renderer build cache and the Remotion bundle cache, and the fingerprint
// includes mtime. Rewriting an already identical copy would invalidate both
// caches on every build, so an up-to-date target is left untouched.
const isUpToDate = (source, target) => {
  if (!fs.existsSync(target)) {
    return false;
  }
  try {
    if (fs.statSync(source).size !== fs.statSync(target).size) {
      return false;
    }
    return fs.readFileSync(source).equals(fs.readFileSync(target));
  } catch {
    return false;
  }
};

for (const [sourceRelative, targetRelative] of copies) {
  const source = path.join(root, sourceRelative);
  const target = path.join(root, targetRelative);
  if (!fs.existsSync(source)) {
    throw new Error(`Missing canonical renderer asset: ${sourceRelative}`);
  }
  if (isUpToDate(source, target)) {
    continue;
  }
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.copyFileSync(source, target);
}
