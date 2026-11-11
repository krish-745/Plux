import type { Directive } from 'vue'

/** Plays a transitions.dev "texts reveal" as soon as the block mounts. Key the block to replay it. */
export const vReveal: Directive<HTMLElement> = {
  mounted(el) {
    void el.offsetHeight
    el.classList.add('is-shown')
  }
}
