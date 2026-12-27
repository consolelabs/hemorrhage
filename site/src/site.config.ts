export const site = {
  owner: "consolelabs",
  domain: "hemorrhage.console.so",
  brew: "consolelabs/tap/hemorrhage",
  npm: "@consolelabs/hemorrhage",
  port: "hemorrhage",
  tarball: "hemorrhage-macos-arm64.tar.gz",
}

export const repo = `https://github.com/${site.owner}/hemorrhage`
export const home = `https://${site.domain}/`

export type Method = { id: string; lines: string[]; note: string }

export const methods: Method[] = [
  {
    id: "skill",
    lines: [`install this skill ${repo}/tree/main/skills/hemorrhage`],
    note: "paste it to your agent. it installs the cli too.",
  },
  { id: "homebrew", lines: [`brew install ${site.brew}`], note: "update it with brew upgrade." },
  { id: "curl", lines: [`curl -fsSL https://${site.domain}/install.sh | sh`], note: "downloads the newest release." },
  { id: "npm", lines: [`npm install -g ${site.npm}`], note: "pnpm add -g and bun add -g work too." },
  { id: "nix", lines: [`nix profile install github:${site.owner}/hemorrhage`], note: "needs flakes turned on." },
  { id: "mise", lines: [`mise use -g github:${site.owner}/hemorrhage`], note: "takes the binary from the github release." },
  { id: "macports", lines: [`sudo port install ${site.port}`], note: "update it with port upgrade." },
  {
    id: "tarball",
    lines: [`curl -fsSL ${repo}/releases/latest/download/${site.tarball} | tar xz`, "sudo mkdir -p /usr/local/bin && sudo mv hemorrhage /usr/local/bin/"],
    note: "one file. put it anywhere on your path.",
  },
  {
    id: "source",
    lines: [`git clone ${repo}`, "cd hemorrhage && ./build.sh"],
    note: "needs blood 0.0.22. you get ./hemorrhage.",
  },
]

export const missing = ["owner", "domain"].filter((key) => `<${key}>` === site[key as "owner" | "domain"])
