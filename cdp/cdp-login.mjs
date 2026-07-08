import { createRequire } from 'node:module'
import { profileDirFor } from './cdp-profile.mjs'
import { createInterface } from 'node:readline'

const require = createRequire(import.meta.url)
const { chromium } = require('playwright')

const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null }
const key = arg('--key'), url = arg('--url'), check = arg('--check'), cookie = arg('--cookie')
const timeoutSec = parseInt(arg('--timeout') || '300', 10)

const ctx = await chromium.launchPersistentContext(profileDirFor(key), { headless: false })
const page = ctx.pages()[0] || await ctx.newPage()
await page.goto(url)
console.error(`[${key}] waiting for login (2FA); auto-detects success (up to ${timeoutSec}s), or press Enter when done.`)

const loggedIn = cookie
  ? async () => (await ctx.cookies().catch(() => [])).some((c) => c.name === cookie && c.value)
  : () => page.locator(check).count().catch(() => 0).then((n) => n > 0)

const polled = (async () => {
  const iters = Math.ceil((timeoutSec * 1000) / 3000)
  for (let i = 0; i < iters; i++) {
    if (await loggedIn()) return
    await page.waitForTimeout(3000)
  }
})()
const viaStdin = new Promise((res) => {
  const rl = createInterface({ input: process.stdin })
  rl.once('line', () => { rl.close(); res() })
})

await Promise.race([polled, viaStdin])
await page.waitForTimeout(1500)
const ok = await loggedIn()
await ctx.close()
console.log(JSON.stringify({ ok, key }))
