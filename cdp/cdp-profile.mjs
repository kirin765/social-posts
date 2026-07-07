import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { homedir } from 'node:os'

const DEFAULT_REGISTRY = join(homedir(), '.cdp-profiles', 'registry.json')

function expand(p) {
  return p.startsWith('~') ? join(homedir(), p.slice(1).replace(/^[/\\]/, '')) : p
}

export function loadRegistry(registryPath = DEFAULT_REGISTRY) {
  return JSON.parse(readFileSync(registryPath, 'utf8'))
}

export function resolveProfile(key, registryPath = DEFAULT_REGISTRY) {
  const entry = loadRegistry(registryPath)[key]
  if (!entry) throw new Error(`unknown cdp profile key: ${key}`)
  return { key, ...entry, profileDir: expand(entry.profileDir) }
}

export function profileDirFor(key, registryPath = DEFAULT_REGISTRY) {
  return resolveProfile(key, registryPath).profileDir
}
