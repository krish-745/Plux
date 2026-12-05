/**
 * Optical size per icon. Boxy icons (a frame, a page) carry more ink than open ones (a sunrise, a person), so at the same
 * box they look bigger and darker. Each concept icon is scaled toward the same ink coverage (27% of its box, measured at
 * 96 px in the Direction lab), within 0.93 to 1.06. Utility glyphs (arrows, check, close, plus) stay as drawn, like Allo's symbols.
 */
export const OPTICAL: Record<string, number> = {
  sunrise: 1.060,
  route: 0.960,
  board: 0.930,
  user: 1.060,
  flame: 1.031,
  bolt: 1.058,
  book: 0.948,
  notes: 0.930,
  mic: 1.015,
  keyboard: 0.930,
  clock: 0.954,
  lock: 0.979,
  flag: 1.052,
  quotes: 1.060,
  undo: 1.060,
  trash: 0.935,
  bell: 1.049,
  pen: 1.060,
  list: 1.060,
  mute: 1.059,
  camera: 0.930,
  panel: 0.930,
  exit: 1.056,
  bus: 0.930,
}

/** Stroke in 24-unit space so the line lands near Allo's label stem at each size: thicker units when small, thinner when large. */
export const strokeFor = (size: number) => +(((0.62 + size * 0.064) * 24) / size).toFixed(2)
