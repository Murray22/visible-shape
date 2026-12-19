// Browser check: the drawn lines sit at the exported heights.  Reads the SVG geometry from the DOM (getBoundingClientRect of the
// drawn <line>s, measured against the drawn pitch's own bounds), never a screenshot.  Also: zero console errors, drawn defender
// positions, the printed values, and one round of the controls.
//
//   node checks/dom_check.mjs               run the check, then prove it can fail (a planted wrong height must be caught)
//   node checks/dom_check.mjs --no-selftest run the check only
//   node checks/dom_check.mjs --plant       serve one match file with the visible-only height 0.3 m too high; EXPECT a failure (exit 1)
//   node checks/dom_check.mjs --url http://127.0.0.1:5173/   use a server that is already running
//
// Needs public/data (python scripts/visible_shape_media.py --explorer) and a Chromium that playwright-core can launch.
import { spawn, spawnSync } from 'node:child_process'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = resolve(HERE, '..')
const DATA = resolve(ROOT, 'public/data')
const TOL = 0.05                                   // metres, in pitch coordinates
const args = process.argv.slice(2)
const PLANT = args.includes('--plant')
const PLANT_M = 0.3
const urlArg = args.includes('--url') ? args[args.indexOf('--url') + 1] : null

const index = JSON.parse(readFileSync(resolve(DATA, 'index.json'), 'utf8'))
const docs = new Map()
const doc = (m) => { if (!docs.has(m)) docs.set(m, JSON.parse(readFileSync(resolve(DATA, `m${m}.json`), 'utf8'))); return docs.get(m) }
const hiddenN = (fr, k) => fr.m[k].h.length

// ---- the frames checked: the step 2 video frame, then two others chosen by a fixed rule from the exported files
const videoFrame = JSON.parse(readFileSync(resolve(ROOT, '../outputs/media/video_frame.json'), 'utf8'))
function firstWhere(match, pred) {
  const d = doc(match)
  for (const fr of d.frames) for (let k = 0; k < 5; k++) if (pred(fr, k)) return { match, frame: fr.f, mask: k }
  throw new Error('no frame fits the selection rule in match ' + match)
}
const ids = index.matches.map((m) => m.match)
const CASES = [
  { name: 'video frame', match: videoFrame.match_id, frame: videoFrame.frame, mask: videoFrame.mask_index },
  { name: 'own third, 2 hidden, view 4 (last match, first fit)', ...firstWhere(ids.at(-1), (fr, k) => fr.t === 0 && hiddenN(fr, k) === 2 && k === 3) },
  { name: 'middle third, 5 or more hidden, view 5 (first match, first fit)', ...firstWhere(ids[0], (fr, k) => fr.t === 1 && hiddenN(fr, k) >= 5 && k === 4) },
  { name: 'nobody hidden, view 2 (middle match, first fit)', ...firstWhere(ids[Math.floor(ids.length / 2)], (fr, k) => hiddenN(fr, k) === 0 && k === 1) },
]

function expected(match, frameNo, mask) {
  const d = doc(match); const fr = d.frames.find((f) => f.f === frameNo)
  if (!fr) throw new Error(`frame ${frameNo} not in match ${match}`)
  const mk = fr.m[mask]
  return { L: d.L, W: d.W, truth: fr.lh, V: mk.V, F: mk.F, E: mk.E, fr, mk, d }
}

// ---- server and browser
async function startServer() {
  if (urlArg) return { url: urlArg, stop: () => {} }
  const port = 5199
  const child = spawn(resolve(ROOT, 'node_modules/.bin/vite'), ['--port', String(port), '--strictPort', '--host', '127.0.0.1'], { cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe'] })
  const url = `http://127.0.0.1:${port}/`
  for (let i = 0; i < 100; i++) {
    try { if ((await fetch(url)).ok) return { url, stop: () => child.kill() } } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 200))
  }
  child.kill(); throw new Error('dev server did not start')
}

async function launch() {
  try { return await chromium.launch() } catch { /* fall back to a Chromium already in the playwright cache */ }
  const cache = resolve(process.env.HOME, '.cache/ms-playwright')
  const dirs = existsSync(cache) ? readdirSync(cache).filter((d) => /^chromium-\d+$/.test(d)).sort().reverse() : []
  for (const d of dirs) {
    const exe = resolve(cache, d, 'chrome-linux64/chrome')
    if (existsSync(exe)) { try { return await chromium.launch({ executablePath: exe }) } catch { /* try the next */ } }
  }
  throw new Error('no Chromium found for playwright-core (run: npx playwright-core install chromium)')
}

// ---- measurement in the page: everything is derived from the drawn pitch's own bounds
function measure([L, W]) {
  const rect = (sel) => { const e = document.querySelector(sel); if (!e) throw new Error('missing element ' + sel); return e.getBoundingClientRect() }
  const pb = rect('[data-testid="pitch-bounds"]')
  const sy = pb.height / L, sx = pb.width / W
  const heightAt = (y) => (pb.bottom - y) / sy                         // metres up from the own goal line (bottom edge of the drawn pitch)
  const lines = {}
  for (const k of ['truth', 'V', 'F', 'E']) {
    const r = rect(`[data-testid="line-${k}"]`)
    lines[k] = { a: heightAt((r.top + r.bottom) / 2), spanX: r.width / sx }
  }
  const dots = (sel) => [...document.querySelectorAll(sel)].map((e) => { const r = e.getBoundingClientRect(); return { a: heightAt((r.top + r.bottom) / 2), b: ((r.left + r.right) / 2 - (pb.left + pb.right) / 2) / sx } })
  const ball = rect('[data-testid="ball"]')
  return {
    scaleRatio: sx / sy, lines,
    visible: dots('[data-testid="player-visible"] circle'), hidden: dots('[data-testid="player-hidden"] circle'),
    fills: dots('circle.fillspot'),
    ball: { a: heightAt((ball.top + ball.bottom) / 2), b: ((ball.left + ball.right) / 2 - (pb.left + pb.right) / 2) / sx },
    text: Object.fromEntries(['truth', 'V', 'F', 'E'].map((k) => [k, document.querySelector(`[data-testid="val-${k}"]`).textContent])),
  }
}

const fails = []
function expectNear(label, got, want, tol = TOL) {
  const ok = Math.abs(got - want) <= tol
  console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${label}: drawn ${got.toFixed(3)} m, exported ${want.toFixed(3)} m, diff ${(got - want).toFixed(3)}`)
  if (!ok) fails.push(`${label}: drawn ${got.toFixed(3)} vs exported ${want.toFixed(3)}`)
}
function expectTrue(label, cond, detail = '') {
  console.log(`  ${cond ? 'ok  ' : 'FAIL'} ${label}${detail ? ' (' + detail + ')' : ''}`)
  if (!cond) fails.push(label + (detail ? ' (' + detail + ')' : ''))
}


async function checkView(page, label, match, frameNo, mask) {
  const e = expected(match, frameNo, mask)
  const m = await page.evaluate(measure, [e.L, e.W])
  console.log(`${label}: match ${match} frame ${frameNo} view ${mask + 1}`)
  expectNear('pitch scale (x/y)', m.scaleRatio, 1, 0.005)
  for (const k of ['truth', 'V', 'F', 'E']) {
    expectNear(`line ${k} height`, m.lines[k].a, e[k])
    expectNear(`line ${k} spans pitch width (m)`, m.lines[k].spanX, e.W, 0.2)
    expectTrue(`printed ${k} value`, m.text[k] === e[k].toFixed(2), `${m.text[k]} vs ${e[k].toFixed(2)}`)
  }
  // defenders: visible ones at their exported spots, hidden ones at their true spots, fill-in spots at the exported fills
  const vis = [], hid = [], fills = []
  e.fr.p.forEach((p, s) => { ((e.mk.v >> s) & 1 ? vis : hid).push({ a: p[0], b: p[1] }) })
  e.mk.h.forEach((p) => fills.push({ a: p[0], b: p[1] }))
  const sortKey = (p) => p.a * 1000 + p.b
  const match1 = (name, got, want) => {
    expectTrue(`${name}: count`, got.length === want.length, `${got.length} drawn, ${want.length} exported`)
    if (got.length !== want.length) return
    const g = [...got].sort((x, y) => sortKey(x) - sortKey(y)), w = [...want].sort((x, y) => sortKey(x) - sortKey(y))
    const worst = Math.max(0, ...g.map((p, i) => Math.max(Math.abs(p.a - w[i].a), Math.abs(p.b - w[i].b))))
    expectTrue(`${name}: positions within ${TOL} m`, worst <= TOL, `worst ${worst.toFixed(3)} m`)
  }
  match1('visible defenders', m.visible, vis); match1('hidden defenders (true spots)', m.hidden, hid); match1('fill-in spots', m.fills, fills)
  expectNear('ball height', m.ball.a, e.fr.ball[0]); expectNear('ball lateral', m.ball.b, e.fr.ball[1])
}

async function run() {
  const server = await startServer()
  const browser = await launch()
  const problems = []
  try {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
    const watch = (page) => {
      page.on('console', (msg) => { if (msg.type() === 'error') problems.push('console error: ' + msg.text()) })
      page.on('pageerror', (err) => problems.push('page error: ' + err.message))
      page.on('response', (r) => { if (r.status() >= 400) problems.push(`HTTP ${r.status()} for ${r.url()}`) })
    }
    const open = async (match, frameNo, mask) => {
      const page = await ctx.newPage(); watch(page)
      if (PLANT) {                                                      // serve one match file with the visible-only height wrong
        await page.route('**/data/m' + videoFrame.match_id + '.json', async (route) => {
          const body = await (await route.fetch()).json()
          for (const fr of body.frames) for (const mk of fr.m) mk.V += PLANT_M
          await route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) })
        })
      }
      await page.goto(`${server.url}#match=${match}&frame=${frameNo}&view=${mask + 1}`)
      await page.waitForSelector('[data-testid="line-truth"]', { state: 'attached', timeout: 15000 })
      await page.waitForFunction((f) => document.querySelector('[data-testid="frame-info"]') && document.body.textContent.includes('Frame ' + f), frameNo)
      return page
    }
    for (const c of CASES) {
      const page = await open(c.match, c.frame, c.mask)
      await checkView(page, c.name, c.match, c.frame, c.mask)
      await page.close()
    }
    // controls: pick another camera view, then step to the next frame in the same stratum, and check the new state against the files
    const page = await open(videoFrame.match_id, videoFrame.frame, videoFrame.mask_index)
    await page.click('[data-testid="mask-3"]')
    await checkView(page, 'after choosing camera view 3', videoFrame.match_id, videoFrame.frame, 2)
    await page.click('[data-testid="match-this"]'); await page.click('[data-testid="next"]')
    const h = new URLSearchParams(new URL(page.url()).hash.slice(1))
    const [nm, nf, nk] = [Number(h.get('match')), Number(h.get('frame')), Number(h.get('view')) - 1]
    const before = expected(videoFrame.match_id, videoFrame.frame, 2)
    expectTrue('next in stratum moved to a different frame', nf !== videoFrame.frame, `frame ${nf}`)
    const after = expected(nm, nf, nk)
    expectTrue('next in stratum keeps the depth third and the hidden count', after.fr.t === before.fr.t && after.mk.h.length === before.mk.h.length)
    await checkView(page, 'after next in stratum', nm, nf, nk)
    await page.selectOption('[data-testid="match-select"]', String(ids[3]))
    await page.waitForFunction((m) => location.hash.includes('match=' + m) && !location.hash.includes('frame=-1'), ids[3])
    await page.waitForSelector('[data-testid="line-truth"]', { state: 'attached' })
    const h2 = new URLSearchParams(new URL(page.url()).hash.slice(1))
    await checkView(page, 'after choosing another match', Number(h2.get('match')), Number(h2.get('frame')), Number(h2.get('view')) - 1)
    await page.close()
  } finally {
    await browser.close(); server.stop()
  }
  expectTrue('zero console errors, page errors and failed requests', problems.length === 0, problems.slice(0, 3).join(' | '))
  if (fails.length) {
    console.log(`\n${fails.length} problem(s):\n - ` + fails.join('\n - '))
    process.exit(1)
  }
  console.log('\nall browser checks passed')
}

if (!PLANT && !args.includes('--no-selftest') && !urlArg) {
  // run the real check in this process, then prove it can fail
  await run()
  console.log('\nself-test: serving a wrong visible-only height (+' + PLANT_M + ' m); the check must fail')
  const r = spawnSync(process.execPath, [fileURLToPath(import.meta.url), '--plant'], { encoding: 'utf8' })
  const out = r.stdout + r.stderr
  const fired = r.status === 1 && /FAIL.*line V height/.test(out)
  console.log(out.split('\n').filter((l) => /FAIL|problem/.test(l)).slice(0, 4).join('\n'))
  if (!fired) { console.log('SELF-TEST FAILED: the planted wrong height was not caught'); process.exit(2) }
  console.log('self-test passed: the planted wrong height was caught (exit 1)')
} else {
  await run()
}
