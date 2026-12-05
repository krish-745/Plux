/**
 * Phone photos are 2 to 5 MB; the server takes at most 192 KiB per upload (prototype/api/uploads.py). So a photo is
 * shrunk in the browser first: drawn smaller on a canvas and saved as JPEG, trying lower quality and then smaller
 * sizes until it fits. Text files are never touched. If nothing fits, the caller says so.
 */
export const MAX_UPLOAD_BYTES = 192 * 1024
/** a little under the cap: the server counts the file only, but keep room so a boundary case never fails */
export const TARGET_BYTES = 176 * 1024

/** The sizes to try, largest first: [longest side in px, JPEG quality]. Pure, so the order is testable. */
export const ATTEMPTS: [number, number][] = [
  [2000, 0.82], [2000, 0.7], [1600, 0.7], [1600, 0.55], [1280, 0.6], [1280, 0.45], [1000, 0.5], [800, 0.45], [640, 0.4],
]

export type Encode = (side: number, quality: number) => Promise<Blob | null>

/** Walk ATTEMPTS with the given encoder; the first result at or under `limit` wins. null when none fits. */
export async function fitBlob(encode: Encode, limit = TARGET_BYTES): Promise<Blob | null> {
  for (const [side, q] of ATTEMPTS) {
    const b = await encode(side, q)
    if (b && b.size <= limit) return b
  }
  return null
}

/** A photo as a JPEG File under the cap, or null when even the smallest try is too big (or the browser can't decode it). */
export async function shrinkPhoto(file: File): Promise<File | null> {
  if (file.size <= TARGET_BYTES && /^image\/(png|jpeg|webp)$/.test(file.type)) return file
  let bmp: ImageBitmap
  try {
    bmp = await createImageBitmap(file)
  } catch {
    return null
  }
  const encode: Encode = (side, quality) => {
    const k = Math.min(1, side / Math.max(bmp.width, bmp.height))
    const c = document.createElement('canvas')
    c.width = Math.max(1, Math.round(bmp.width * k))
    c.height = Math.max(1, Math.round(bmp.height * k))
    const g = c.getContext('2d')
    if (!g) return Promise.resolve(null)
    g.fillStyle = '#fff' // a transparent PNG would turn black in JPEG
    g.fillRect(0, 0, c.width, c.height)
    g.drawImage(bmp, 0, 0, c.width, c.height)
    return new Promise((res) => c.toBlob(res, 'image/jpeg', quality))
  }
  const b = await fitBlob(encode)
  bmp.close?.()
  return b ? new File([b], file.name.replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' }) : null
}
