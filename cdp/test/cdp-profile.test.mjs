import { test } from 'node:test'
import assert from 'node:assert/strict'
import { writeFileSync, mkdtempSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir, homedir } from 'node:os'
import { resolveProfile, profileDirFor } from '../cdp-profile.mjs'

function fixture() {
  const dir = mkdtempSync(join(tmpdir(), 'reg-'))
  const p = join(dir, 'registry.json')
  writeFileSync(p, JSON.stringify({
    'tiktok-aigroove99': { platform: 'tiktok', account: 'aigroove99', profileDir: '~/.cdp-profiles/tiktok-aigroove99', purpose: 'x', status: 'live' },
  }))
  return p
}

test('resolveProfile 는 ~ 를 홈으로 확장한다', () => {
  const r = resolveProfile('tiktok-aigroove99', fixture())
  assert.equal(r.profileDir, join(homedir(), '.cdp-profiles/tiktok-aigroove99'))
  assert.equal(r.platform, 'tiktok')
})

test('unknown key 는 throw', () => {
  assert.throws(() => resolveProfile('nope', fixture()), /nope/)
})

test('profileDirFor 는 경로만 돌려준다', () => {
  assert.equal(profileDirFor('tiktok-aigroove99', fixture()), join(homedir(), '.cdp-profiles/tiktok-aigroove99'))
})
