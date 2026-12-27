export type Path = [path: string, gb: number]
export type Row = { name: string; gb: number; listed?: number; detail?: string; age: string; paths: Path[]; keep?: Path[]; stays?: Path[]; on: boolean; branch?: "┌" | "└" }
export type Listing = {
  title: string
  hint: string
  noun: [string, string]
  place: [string, string]
  files: number
  trash: boolean
  rows: Row[]
}
export type Folder = { name: string; gb: number; age?: string; inside?: Folder[] }

export const gb = (n: number) => (n === 0 ? "0B" : n >= 1 ? `${n.toFixed(2)}GB` : n >= 0.001 ? `${(n * 1000).toFixed(1)}MB` : "4KB")
export const comma = (n: number) => Math.round(n).toLocaleString("en-US")
export const FREE = 124

const cache = (name: string, size: number, detail: string, age: string, path: string): Row => ({ name, gb: size, detail, age, paths: [[path, size]], on: true })
const left = (project: string, size: number, kind: string, age: string, branch?: Row["branch"], on = true): Row => ({
  name: `~/code/${project}`,
  gb: size,
  detail: kind,
  age,
  paths: [[`~/code/${project}/${kind}`, size]],
  on,
  branch,
})
const file = (name: string, size: number, where: string, age: string): Row => ({ name, gb: size, detail: where, age, paths: [[`~/${where}/${name}`, size]], on: false })
const app = (name: string, size: number, age: string, extra: Partial<Row> = {}): Row => ({
  name,
  gb: size + (extra.keep ?? []).reduce((n, p) => n + p[1], 0) + (extra.paths ?? []).reduce((n, p) => n + p[1], 0),
  listed: size,
  age,
  on: false,
  ...extra,
  paths: [[`~/Applications/${name}.app`, size], ...(extra.paths ?? [])],
})

export const listings = {
  clean: {
    title: "CLEAN",
    hint: "untick what you want to keep, then press enter.",
    noun: ["cache", "caches"],
    place: ["place", "places"],
    files: 71148,
    trash: false,
    rows: [
      cache("Xcode DerivedData", 14.28, "2 items", "1mo", "~/Library/Developer/Xcode/DerivedData"),
      cache("npm cache directory", 5.17, "1 item", "1mo", "~/.npm/_cacache/content-v2"),
      cache("Homebrew cache", 4.6, "1 item", "2mo", "~/Library/Caches/Homebrew/downloads/data"),
      cache("Chrome cache", 3.24, "1 item", "21d", "~/Library/Caches/Google/Chrome/Default"),
      cache("uv cache", 2.92, "1 item", "1mo", "~/.cache/uv/wheels-v5"),
      cache("User app cache", 2.22, "go-build", "2mo", "~/Library/Caches/go-build"),
      cache("Rust cargo cache", 1.91, "98 items", "2mo", "~/.cargo/registry/cache"),
      cache("User app cache", 1.71, "CocoaPods", "4mo", "~/Library/Caches/CocoaPods"),
      cache("User app cache", 1.62, "Yarn", "3mo", "~/Library/Caches/Yarn"),
      cache("User app cache", 1.31, "pip", "2mo", "~/Library/Caches/pip"),
      cache("Orphaned bun cache", 1.21, "98 items", "28d", "~/.bun/install/cache"),
      cache("User app cache", 0.6417, "com.example.blobfish", "6mo", "~/Library/Caches/com.example.blobfish"),
      cache("User app cache", 0.3808, "com.example.lantern", "1mo", "~/Library/Caches/com.example.lantern"),
      cache("User app logs", 0.3003, "Logs", "2mo", "~/Library/Logs"),
    ],
  },
  uninstall: {
    title: "UNINSTALL",
    hint: "tick blobfish, then press enter.",
    noun: ["app", "apps"],
    place: ["app", "apps"],
    files: 1204,
    trash: true,
    rows: [
      app("Blobfish", 1.4, "1y ago", {
        paths: [
          ["~/Library/Logs/Blobfish", 0.2103],
          ["~/Library/Caches/com.example.blobfish", 0.6417],
        ],
        keep: [
          ["~/Library/Application Support/com.example.blobfish", 0.83],
          ["~/Library/Containers/com.example.blobfish", 0.26],
          ["~/Library/WebKit/com.example.blobfish", 0.044],
          ["~/Library/HTTPStorages/com.example.blobfish", 0.012],
          ["~/Library/Preferences/com.example.blobfish.plist", 0.000004],
        ],
        stays: [["~/Library/Application Support/Blobfish", 0.095]],
      }),
      app("Moth", 2.1, "1y ago"),
      app("Driftwood", 0.7801, "7mo ago"),
      app("Kettle", 0.3101, "3mo ago"),
      app("Lantern", 0.5201, "1mo ago", { paths: [["~/Library/Caches/com.example.lantern", 0.3808]] }),
      app("Paperclip", 0.1451, "1w ago"),
      app("Sundial", 0.2101, "yesterday"),
    ],
  },
  purge: {
    title: "PURGE",
    hint: "driftwood is only 3 days old, so it starts unticked.",
    noun: ["artifact", "artifacts"],
    place: ["place", "places"],
    files: 40711,
    trash: false,
    rows: [
      left("tide-engine", 7.62, "target", "4mo"),
      left("pinecone", 3.91, "target", "10mo"),
      left("orbit-web", 1.85, "node_modules", "2mo", "┌"),
      left("orbit-web", 0.945, ".next", "2mo", "└"),
      left("lantern-ios", 1.41, "Pods", "3mo"),
      left("moss", 1.24, "node_modules", "7mo", "┌"),
      left("moss", 0.1609, "dist", "7mo", "└"),
      left("kettle-api", 1.13, ".venv", "1mo", "┌"),
      left("kettle-api", 0.0404, "__pycache__", "1mo", "└"),
      left("driftwood", 0.9187, "node_modules", "3d", undefined, false),
    ],
  },
  installer: {
    title: "INSTALLER",
    hint: "tick the ones you're done with, then press enter.",
    noun: ["file", "files"],
    place: ["file", "files"],
    files: 6,
    trash: false,
    rows: [
      file("old-laptop.dmg", 9.4, "Desktop", "1y"),
      file("Blobfish-4.2.dmg", 0.42, "Downloads", "6mo"),
      file("Lantern.pkg", 0.26, "Downloads", "1mo"),
      file("Sundial-setup.dmg", 0.18, "Downloads", "2mo"),
      file("Xcode_26.xip", 3.1, "Downloads", "2mo"),
      file("ubuntu-26.04-arm64.iso", 2.8, "Downloads", "4mo"),
    ],
  },
} satisfies Record<string, Listing>

export const disk: Folder = {
  name: "~/",
  gb: 122.22,
  inside: [
    {
      name: "Library/",
      gb: 32.64,
      inside: [
        {
          name: "Caches/",
          gb: 16.82,
          inside: [
            { name: "Homebrew/", gb: 4.6 },
            { name: "Google/", gb: 3.24 },
            { name: "go-build/", gb: 2.22 },
            { name: "CocoaPods/", gb: 1.71 },
            { name: "Yarn/", gb: 1.62 },
            { name: "pip/", gb: 1.31 },
            { name: "ms-playwright/", gb: 1.1 },
            { name: "com.example.blobfish/", gb: 0.6417 },
            { name: "com.example.lantern/", gb: 0.3808 },
          ],
        },
        { name: "Developer/", gb: 14.28, inside: [{ name: "Xcode/", gb: 14.28 }] },
        { name: "Application Support/", gb: 0.925 },
        { name: "Logs/", gb: 0.3003 },
        { name: "Containers/", gb: 0.26 },
        { name: "WebKit/", gb: 0.044 },
        { name: "HTTPStorages/", gb: 0.012 },
      ],
    },
    {
      name: "Movies/",
      gb: 25.7,
      inside: [
        { name: "holiday-2024.mov", gb: 11.2, age: ">1y" },
        { name: "wedding-raw.mov", gb: 8.1, age: ">10mo" },
        { name: "screen-recording.mov", gb: 6.4 },
      ],
    },
    {
      name: "code/",
      gb: 19.23,
      inside: [
        { name: "tide-engine/", gb: 7.62 },
        { name: "pinecone/", gb: 3.91 },
        { name: "orbit-web/", gb: 2.79 },
        { name: "lantern-ios/", gb: 1.41 },
        { name: "moss/", gb: 1.4 },
        { name: "kettle-api/", gb: 1.17 },
        { name: "driftwood/", gb: 0.9187 },
      ],
    },
    { name: "Desktop/", gb: 9.4, inside: [{ name: "old-laptop.dmg", gb: 9.4, age: ">1y" }] },
    {
      name: "Downloads/",
      gb: 6.76,
      inside: [
        { name: "Xcode_26.xip", gb: 3.1 },
        { name: "ubuntu-26.04-arm64.iso", gb: 2.8 },
        { name: "Blobfish-4.2.dmg", gb: 0.42 },
        { name: "Lantern.pkg", gb: 0.26 },
        { name: "Sundial-setup.dmg", gb: 0.18 },
      ],
    },
    {
      name: "Applications/",
      gb: 5.47,
      inside: [
        { name: "Moth.app/", gb: 2.1 },
        { name: "Blobfish.app/", gb: 1.4 },
        { name: "Driftwood.app/", gb: 0.7801 },
        { name: "Lantern.app/", gb: 0.5201 },
        { name: "Kettle.app/", gb: 0.3101 },
        { name: "Sundial.app/", gb: 0.2101 },
        { name: "Paperclip.app/", gb: 0.1451 },
      ],
    },
    { name: "Pictures/", gb: 5.3, inside: [{ name: "library.bin", gb: 5.3 }] },
    { name: ".npm/", gb: 5.17 },
    { name: ".cache/", gb: 2.92 },
    { name: ".gradle/", gb: 2.42 },
    { name: "Documents/", gb: 2.2, inside: [{ name: "archive.zip", gb: 2.2 }] },
    { name: ".cargo/", gb: 1.91 },
    { name: "Music/", gb: 1.9, inside: [{ name: "sessions.bin", gb: 1.9 }] },
    { name: ".bun/", gb: 1.21 },
  ],
}
