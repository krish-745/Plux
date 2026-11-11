/** Plays a transitions.dev "texts reveal" as soon as the block mounts. Key the block to replay it. Use as `ref={reveal}`. */
export function reveal(el: HTMLElement | null) {
  if (!el) return
  void el.offsetHeight
  el.classList.add('is-shown')
}
