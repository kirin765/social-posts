import { createRequire } from 'node:module'
import { profileDirFor } from './cdp/cdp-profile.mjs'
import { readFileSync } from 'node:fs'

const require = createRequire(import.meta.url)
const { chromium } = require('playwright')

const arg = (k) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null }
const video = arg('--video'), captionFile = arg('--caption-file'), dry = process.argv.includes('--dry')

const ctx = await chromium.launchPersistentContext(profileDirFor('x-main'), { headless: false })
try {
  const page = ctx.pages()[0] || await ctx.newPage()
  await page.goto('https://x.com/compose/post')
  let attachFailed = false
  await page.setInputFiles('input[type=file][accept*=video]', video).catch(() => { attachFailed = true })
  await page.locator('[data-testid=tweetTextarea_0]').fill(readFileSync(captionFile, 'utf8'))
  if (dry) {
    await page.screenshot({ path: '/tmp/x-dry.png' }).catch(() => {})
    console.log(JSON.stringify({ ok: true, dryRun: true, screenshot: '/tmp/x-dry.png' }))
  } else if (attachFailed) {
    console.log(JSON.stringify({ ok: false, error: 'video attach failed' }))
  } else {
    await page.locator('[data-testid=tweetButton]').click()
    await page.waitForTimeout(4000)
    console.log(JSON.stringify({ ok: true, url: page.url() }))
  }
} catch (e) {
  console.log(JSON.stringify({ ok: false, error: String(e).slice(0, 300) }))
} finally {
  await ctx.close()
}
