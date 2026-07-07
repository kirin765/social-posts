import { homedir } from 'node:os'
import { join } from 'node:path'
import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

// TikTok posting pipeline for the dispatcher. Delegates to the tiktok-upload
// skill lib (its uploadClip dismisses TikTok's react-joyride onboarding tour,
// which the game-shorts poster could not) and prints a single JSON result line.

function arg(name) {
  const i = process.argv.indexOf(name)
  return i >= 0 ? process.argv[i + 1] : null
}

const account = arg('--account')
const video = arg('--video')
const captionFile = arg('--caption-file')
const dry = process.argv.includes('--dry')
const caption = captionFile ? readFileSync(captionFile, 'utf8') : ''

const skill = pathToFileURL(join(homedir(), '.claude/skills/tiktok-upload/lib/tiktok.mjs')).href
const { openContext, uploadClip } = await import(skill)

const logs = []
const log = (...a) => logs.push(a.join(' '))
let out
try {
  const ctx = await openContext(account, { headless: false })
  try {
    const res = await uploadClip(ctx, { video, caption, dryRun: dry, log })
    out = { ok: true, ...res }
  } finally {
    await ctx.close()
  }
} catch (e) {
  out = { ok: false, error: String(e && e.message || e) }
}
process.stderr.write(logs.join('\n') + '\n')
process.stdout.write(JSON.stringify(out) + '\n')
process.exit(out.ok ? 0 : 1)
