import { createRequire } from 'node:module'
import { profileDirFor } from './cdp-profile.mjs'
import { createInterface } from 'node:readline'

const require = createRequire(import.meta.url)
const { chromium } = require('playwright')

const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null }
const key = arg('--key'), url = arg('--url'), check = arg('--check')

const ctx = await chromium.launchPersistentContext(profileDirFor(key), { headless: false })
const page = ctx.pages()[0] || await ctx.newPage()
await page.goto(url)
await new Promise((res) => {
  const rl = createInterface({ input: process.stdin })
  console.error('로그인(2FA) 완료 후 Enter…')
  rl.once('line', () => { rl.close(); res() })
})
const ok = await page.locator(check).count() > 0
await ctx.close()
console.log(JSON.stringify({ ok, key }))
