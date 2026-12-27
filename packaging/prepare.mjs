#!/usr/bin/env -S node --experimental-strip-types --no-warnings
import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"
import { chmodSync, copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs"
import { dirname, join, relative } from "node:path"
import { missing, repo, site } from "../site/src/site.config.ts"

const top = join(import.meta.dirname, "..")
const out = join(top, ".build/release")
const read = (path) => readFileSync(join(top, path), "utf8")
const run = (program, args, options = {}) => execFileSync(program, args, { cwd: top, encoding: "utf8", ...options })
const stop = (lines) => {
  console.error(lines.join("\n"))
  process.exit(1)
}

const licenses = [
  { text: /GNU GENERAL PUBLIC LICENSE Version 3/, spdx: "GPL-3.0-only", port: "GPL-3" },
  { text: /Apache License Version 2\.0/, spdx: "Apache-2.0", port: "Apache-2" },
  { text: /MIT License/, spdx: "MIT", port: "MIT" },
]
const systems = {
  15: { name: "sequoia", darwin: 24 },
  26: { name: "tahoe", darwin: 25 },
}

const terms = existsSync(join(top, "LICENSE")) ? read("LICENSE").replace(/\s+/g, " ") : ""
const license = licenses.find((l) => l.text.test(terms))
const needs = missing.map((key) => `- ${key}: set it in site/src/site.config.ts`)
for (const file of ["README.md", "skills/hemorrhage/SKILL.md"]) {
  const left = ["<owner>", "<domain>"].filter((word) => read(file).includes(word))
  if (left.length) needs.push(`- ${left.join(" and ")}: replace in ${file}`)
}
if (!license) needs.push("- LICENSE: add a GPL-3.0, MIT or Apache-2.0 licence file at the top of the repo")
if (needs.length) stop(["not ready yet. still missing:", ...needs])

const version = read("src/main.blood").match(/pub const VERSION: str = "([^"]+)"/)[1]
const name = "hemorrhage"
const binary = join(out, name)
const tarball = join(out, site.tarball)

rmSync(out, { recursive: true, force: true })
mkdirSync(out, { recursive: true })
run("./build.sh", [relative(top, binary)], { stdio: "inherit" })
const said = run(binary, ["--version"]).trim()
if (said !== `${name} ${version}`) stop([`the build says "${said}", expected "${name} ${version}".`])

const macos = run("otool", ["-l", binary]).match(/minos (\d+)/)[1]
const system = systems[macos]
if (!system) stop([`the build needs macOS ${macos}. add it to "systems" in packaging/prepare.mjs.`])

run(
  "tar",
  ["--no-xattrs", "--no-mac-metadata", "--uid", "0", "--gid", "0", "--uname", "root", "--gname", "wheel", "-czf", tarball, "-C", out, name],
  { env: { ...process.env, COPYFILE_DISABLE: "1" } },
)

const bytes = readFileSync(tarball)
const hash = (kind, form) => createHash(kind).update(bytes).digest(form)
const values = {
  version,
  repo,
  owner: site.owner,
  homepage: `https://${site.domain}/`,
  npm: site.npm,
  port: site.port,
  tarball: site.tarball,
  distname: site.tarball.replace(/\.tar\.gz$/, ""),
  license: license.spdx,
  portLicense: license.port,
  macos,
  macosName: system.name,
  darwin: String(system.darwin),
  sha256: hash("sha256", "hex"),
  sri: `sha256-${hash("sha256", "base64")}`,
  rmd160: hash("ripemd160", "hex"),
  size: String(bytes.length),
}

const made = [tarball, `${tarball}.sha256`]
writeFileSync(`${tarball}.sha256`, `${values.sha256}  ${site.tarball}\n`)

const fill = (template, path) => {
  const text = readFileSync(join(import.meta.dirname, "templates", template), "utf8").replace(/\{\{(\w+)\}\}/g, (_, key) => {
    if (!(key in values)) stop([`${template} asks for "${key}", which prepare.mjs doesn't know.`])
    return values[key]
  })
  mkdirSync(dirname(path), { recursive: true })
  writeFileSync(path, text)
  made.push(path)
}

fill("hemorrhage.rb", join(out, "homebrew-tap/Formula", `${name}.rb`))
fill("package.json", join(out, "npm/package.json"))
fill("Portfile", join(out, "macports/sysutils", site.port, "Portfile"))
fill("flake.nix", join(top, "flake.nix"))
fill("install.sh", join(top, "site/public/install.sh"))

mkdirSync(join(out, "npm/bin"))
copyFileSync(binary, join(out, "npm/bin", name))
chmodSync(join(out, "npm/bin", name), 0o755)
for (const file of ["README.md", "LICENSE"]) copyFileSync(join(top, file), join(out, "npm", file))

console.log([`\n${name} ${version} is ready to publish:`, ...made.map((path) => `  ${relative(top, path)}`), "\nnext: packaging/README.md"].join("\n"))
