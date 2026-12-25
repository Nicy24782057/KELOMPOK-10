// An independent clock: changing the time of day never changes traffic time.
// Scalar 0 = daylight, 1 = nighttime. Quick ease-out and reverse from the
// last rendered value when the user toggles again halfway through.
export const THEME_DURATION = 500;
export const FRAME_UP = 60; // reference pixels on the 1920 × 1080 camera
export const mix = (a, b, t) => a + (b - a) * t;

export function createThemeMotion(night) {
  const value = night ? 1 : 0;
  return { value, from: value, target: value, elapsed: THEME_DURATION, duration: THEME_DURATION };
}

export function stepTheme(motion, night, deltaMs, reducedMotion = false) {
  const target = night ? 1 : 0;
  if (reducedMotion) {
    Object.assign(motion, { value: target, from: target, target, elapsed: THEME_DURATION, duration: THEME_DURATION });
    return false;
  }
  if (target !== motion.target) {
    const distance = Math.abs(target - motion.value);
    Object.assign(motion, { from: motion.value, target, elapsed: 0, duration: Math.max(100, THEME_DURATION * distance) });
    return distance > 0;
  }
  if (motion.value === target) return false;
  // Follow elapsed time, not a fixed number of frames. Slow frames should
  // not stretch a half-second transition into several seconds.
  motion.elapsed += Math.max(0, Math.min(motion.duration, Number.isFinite(deltaMs) ? deltaMs : 0));
  const t = Math.min(1, motion.elapsed / motion.duration);
  motion.value = t === 1 ? target : mix(motion.from, target, 1 - Math.pow(1 - t, 3));
  return t < 1;
}
