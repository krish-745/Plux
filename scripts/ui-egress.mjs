// Run from a checkout with the prototype's Playwright dev dependency and its Chromium installed:
//   (cd prototype/web && npx playwright install --only-shell chromium)
//   node scripts/ui-egress.mjs
// PLAYWRIGHT_MODULE can point to a separate installation. E2E_CHANNEL can select Chrome.
import assert from "node:assert/strict"
import { spawnSync } from "node:child_process"
import { mkdtempSync, readFileSync, rmdirSync, rmSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { tmpdir } from "node:os"
import { join, resolve } from "node:path"
import { setTimeout as delay } from "node:timers/promises"
import { fileURLToPath } from "node:url"
import { browserJourney } from "./ui-egress-journey.mjs"

const project = "t112b"
const root = fileURLToPath(new URL("../", import.meta.url))
const ports = { api: 18001, web: 13000, db: 55434, adminer: 18082 }
const origin = (service) => `http://127.0.0.1:${ports[service]}`
const env = {
  ...process.env,
  COMPOSE_PROFILES: "indus",
  LLM_FAKE: "1",
  LLM_MODEL: "",
  LLM_API_KEY: "",
  LLM_API_BASE: "",
  LLM_MODELS: "",
  LLM_MODEL_BY_CALL: "",
  EMBEDDING_MODEL: "",
  EMBED_PARTS_ON_START: "0",
  FUNDA_TRACING: "off",
  SPEECH_FAKE: "1",
  VOICE_FAKE: "1",
}
const gate = "/tmp/t112b-start"
const serviceIds = new Map()
const observers = new Map()

function docker(args, quiet = true) {
  const result = spawnSync("docker", args, {
    cwd: root, env, encoding: "utf8", timeout: 900_000,
    stdio: quiet ? ["ignore", "pipe", "pipe"] : "inherit",
  })
  if (result.error) throw result.error
  if (result.status !== 0) {
    throw new Error(`docker ${args[0]} failed (${result.status}): ${result.stderr?.trim() ?? ""}`)
  }
  return result.stdout?.trim()
}

async function until(probe, label, timeout = 120_000) {
  const deadline = Date.now() + timeout
  while (Date.now() < deadline) {
    if (await probe()) return
    await delay(300)
  }
  throw new Error(`Timed out waiting for ${label}`)
}

async function ready(url) {
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 1500)
  try {
    const response = await fetch(url, { signal: controller.signal })
    await response.arrayBuffer()
    return response.ok
  } catch {
    return false
  } finally {
    clearTimeout(timeout)
  }
}

const require = createRequire(new URL("../prototype/web/package.json", import.meta.url))
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright")
const capture = readFileSync(new URL("./ui-egress-capture.py", import.meta.url), "utf8")
const temp = mkdtempSync(join(tmpdir(), "funda-ui-egress-"))
const envFile = join(temp, "empty.env")
const buildFile = join(temp, "build.json")
const gatedFile = join(temp, "compose.json")
const netLog = join(temp, "chromium.json")
writeFileSync(envFile, "")
const composeArgs = ["compose", "--env-file", envFile, "-p", project, "--profile", "indus"]
const base = [...composeArgs, "-f", "prototype/compose.yaml"]
const gated = [...composeArgs, "-f", gatedFile]
const failures = []
const report = { ports, browser: null, services: {} }
let ownsStack = false
let config

try {
  assert.equal(docker(["ps", "-aq", "--filter", `label=com.docker.compose.project=${project}`]), "",
    `Compose project ${project} already has containers`)
  assert.equal(docker(["volume", "ls", "-q", "--filter", `label=com.docker.compose.project=${project}`]), "",
    `Compose project ${project} already has volumes`)
  assert.equal(docker(["network", "ls", "-q", "--filter", `label=com.docker.compose.project=${project}`]), "",
    `Compose project ${project} already has a network`)
  config = JSON.parse(docker([...base, "config", "--format", "json"]))
  assert.deepEqual(Object.keys(config.services).sort(), ["adminer", "api", "db", "voice", "web"])
  if (!process.argv.includes("--no-build")) {
    // The pinned ONNX package tries to download a CUDA binary on Linux. This audit is CPU-only.
    const build = structuredClone(config)
    const web = build.services.web.build
    const recipe = readFileSync(resolve(web.context, web.dockerfile), "utf8")
    assert(recipe.includes("RUN npm ci "), "Web Dockerfile install step changed")
    web.dockerfile_inline = recipe
      .replace("RUN npm ci ", "RUN ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm ci ")
      .replace("RUN apt-get update", String.raw`RUN sed -i 's/\r$//' scripts/fetch-speech-models.sh speech-models.lock
RUN apt-get update`)
      .replaceAll("$", () => "$$")
    delete web.dockerfile
    writeFileSync(buildFile, JSON.stringify(build))
    docker([...composeArgs, "-f", buildFile, "build"], false)
  }
  docker([...base, "pull", "--policy", "missing", "db", "adminer"], false)

  for (const [name, service] of Object.entries(config.services)) {
    service.image ??= `${project}-${name}`
    const image = JSON.parse(docker(["image", "inspect", service.image]))[0].Config
    if (ports[name]) {
      assert.equal(service.ports.length, 1, `Expected one published port on ${name}`)
      Object.assign(service.ports[0], { host_ip: "127.0.0.1", published: String(ports[name]) })
    }
    // Preserve the original entrypoint and arguments; hold startup until capture is ready.
    const entrypoint = service.entrypoint ?? image.Entrypoint ?? []
    const command = service.command ?? (service.entrypoint ? [] : image.Cmd ?? [])
    service.entrypoint = ["/bin/sh", "-ec",
      `while [ ! -e ${gate} ]; do sleep 0.1; done; exec "$@"`,
      "egress-gate", ...[...entrypoint, ...command].map((arg) => arg.replaceAll("$", () => "$$"))]
    service.command = []
    service.environment ??= {}
    for (const variable of ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"]) {
      service.environment[variable] = ""
      service.environment[variable.toLowerCase()] = ""
    }
    delete service.depends_on
    delete service.build
  }
  writeFileSync(gatedFile, JSON.stringify(config))
  ownsStack = true
  docker([...gated, "create", "--no-build", "--pull", "never"], false)

  for (const name of Object.keys(config.services)) {
    const id = docker([...gated, "ps", "-a", "-q", name])
    assert.match(id, /^[a-f0-9]{12,64}$/, `Expected one container for ${name}`)
    serviceIds.set(name, id)
    docker(["start", id])
    const observer = docker(["run", "--pull", "never", "-d", "--no-healthcheck", "--network", `container:${id}`,
      "--cap-drop", "ALL", "--cap-add", "NET_RAW", "--cap-add", "NET_ADMIN", "--user", "0", "--entrypoint", "python",
      config.services.api.image, "-u", "-c", capture])
    observers.set(name, observer)
    await until(() => docker(["logs", observer]).split(/\r?\n/).includes("ready"), `${name} packet capture`, 10_000)
  }
  const release = (name) => docker(["exec", serviceIds.get(name), "touch", gate])
  const healthy = (name) => docker(["inspect", "--format", "{{.State.Health.Status}}", serviceIds.get(name)]) === "healthy"
  release("db")
  await until(() => healthy("db"), "Postgres")
  for (const name of ["api", "voice", "web", "adminer"]) release(name)
  await until(() => ready(`${origin("api")}/api/health`), "API")
  await until(() => healthy("voice"), "voice")
  await until(() => ready(origin("web")), "web")
  await until(() => ready(origin("adminer")), "Adminer")
  report.browser = await browserJourney(chromium, origin("web"), origin("adminer"), netLog,
    config.services.db.environment)
  failures.push(...report.browser.failures)
} catch (error) {
  failures.push(error.message)
} finally {
  if (config && observers.size) {
    const localIp = new Set(["127.0.0.1", "127.0.0.11", "::1"])
    const localDns = new Set(["localhost", ...serviceIds.keys()])
    try {
      const [network] = JSON.parse(docker(["network", "inspect", config.networks.default.name]))
      for (const member of Object.values(network.Containers)) {
        localDns.add(member.Name)
        for (const address of [member.IPv4Address, member.IPv6Address]) {
          if (address) localIp.add(address.split("/")[0])
        }
      }
    } catch (error) {
      failures.push(error.message)
    }
    for (const [name, observer] of observers) {
      try {
        docker(["stop", "-t", "3", observer])
        const lines = docker(["logs", observer]).split(/\r?\n/)
        const captured = JSON.parse(lines.at(-1))
        const outside = captured.seen.filter(([kind, host]) => !(kind === "dns" ? localDns : localIp).has(host))
        report.services[name] = { ...captured, outside }
        if (!captured.packets) failures.push(`${name} captured zero packets`)
        if (captured.dropped) failures.push(`${name} dropped ${captured.dropped} packets`)
        if (outside.length) failures.push(`${name} outside hosts: ${outside.map(([, host]) => host).join(", ")}`)
      } catch (error) {
        failures.push(`${name} capture incomplete: ${error.message}`)
      } finally {
        try { docker(["rm", "-f", observer]) } catch (error) { failures.push(error.message) }
      }
    }
  }
  if (ownsStack) {
    try { docker([...gated, "down", "--volumes"], false) } catch (error) { failures.push(error.message) }
  }
  for (const file of [netLog, gatedFile, buildFile, envFile]) rmSync(file, { force: true })
  rmdirSync(temp)
  console.log(JSON.stringify({ ...report, failures }, null, 2))
  process.exitCode = failures.length === 0 ? 0 : 1
}
