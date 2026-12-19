// Takes the two review screenshots (1440x900 and 1067x1587, the tablet in portrait) into out/.  Also reports text that
// overflows the viewport sideways or boxes that overlap, from the DOM.   node checks/screenshots.mjs [--url URL]
import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const OUT = resolve(ROOT, 'out'); mkdirSync(OUT, { recursive: true })
const urlArg = process.argv.includes('--url') ? process.argv[process.argv.indexOf('--url') + 1] : null
const SIZES = [[1440, 900], [1067, 1587]]

let child = null, url = urlArg
if (!url) {
  child = spawn(resolve(ROOT, 'node_modules/.bin/vite'), ['--port', '5198', '--strictPort', '--host', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' })
  url = 'http://127.0.0.1:5198/'
  for (let i = 0; i < 100; i++) { try { if ((await fetch(url)).ok) break } catch { /* wait */ } await new Promise((r) => setTimeout(r, 200)) }
}
async function launch() {
  try { return await chromium.launch() } catch { /* use the cached Chromium */ }
  const cache = resolve(process.env.HOME, '.cache/ms-playwright')
  for (const d of readdirSync(cache).filter((x) => /^chromium-\d+$/.test(x)).sort().reverse()) {
    const exe = resolve(cache, d, 'chrome-linux64/chrome')
    if (existsSync(exe)) return chromium.launch({ executablePath: exe })
  }
  throw new Error('no Chromium found')
}
const browser = await launch()
try {
  for (const [w, h] of SIZES) {
    const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage()
    await page.goto(url)
    await page.waitForSelector('[data-testid="line-truth"]', { state: 'attached' })
    const probs = await page.evaluate(() => {
      const out = []
      const de = document.documentElement
      if (de.scrollWidth > de.clientWidth + 1) out.push(`page scrolls sideways: ${de.scrollWidth} > ${de.clientWidth}`)
      const boxes = [...document.querySelectorAll('.controls, .pitch-wrap, .side > section, footer')].map((e) => [e.className || e.tagName, e.getBoundingClientRect()])
      for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i][1], b = boxes[j][1]
        if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) out.push(`${boxes[i][0]} overlaps ${boxes[j][0]}`)
      }
      return out
    })
    const file = resolve(OUT, `explorer_${w}x${h}.png`)
    await page.screenshot({ path: file, fullPage: true })
    console.log(`${file}  ${probs.length ? 'PROBLEMS: ' + probs.join('; ') : 'no sideways scroll, no overlapping blocks'}`)
  }
} finally { await browser.close(); child?.kill() }
