import { readFile, rm, writeFile } from "node:fs/promises"
import { render, head, missing } from "./.ssr/entry-server.js"

const file = new URL("./dist/index.html", import.meta.url)
const page = await readFile(file, "utf8")
await writeFile(file, page.replace("<!--head-->", head()).replace("<!--app-->", render()))
await rm(new URL("./.ssr", import.meta.url), { recursive: true })
if (missing.length) console.warn(`\nfill these in before you publish (src/site.config.ts): ${missing.join(", ")}`)
