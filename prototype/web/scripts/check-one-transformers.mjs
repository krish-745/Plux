// V10 (Part 5 v4 §5.9): exactly one copy of Transformers.js. kokoro-js must share ours, or a second ONNX runtime loads
// that ignores the offline env settings in our workers. Run: npm run check:transformers
import { execFileSync } from "node:child_process"

const out = JSON.parse(execFileSync("npm", ["ls", "@huggingface/transformers", "--all", "--json"], { encoding: "utf8" }))
const versions = new Set()
const walk = (deps = {}) => {
  for (const [name, d] of Object.entries(deps)) {
    if (name === "@huggingface/transformers" && d.version) versions.add(d.version)
    walk(d.dependencies)
  }
}
walk(out.dependencies)
console.log(`@huggingface/transformers versions: ${[...versions].join(", ") || "none"}`)
process.exit(versions.size === 1 ? 0 : 1)
