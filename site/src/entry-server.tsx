import { renderToString } from "react-dom/server"
import { App } from "./App"
import { home } from "./site.config"

export { missing } from "./site.config"
export const render = () => renderToString(<App />)

const text = "A fast disk cleaner for your Mac's terminal, written in Blood."
const alt = "See what your Mac can lose, then lose 21GB, beside a dotted drawing of an open hard disk covered in red"
export const head = () =>
  [
    `<link rel="canonical" href="${encodeURI(home)}" />`,
    `<meta property="og:type" content="website" />`,
    `<meta property="og:site_name" content="Hemorrhage" />`,
    `<meta property="og:url" content="${encodeURI(home)}" />`,
    `<meta property="og:title" content="See what your Mac can lose, then lose it" />`,
    `<meta property="og:description" content="${text}" />`,
    `<meta property="og:image" content="${encodeURI(home)}og.png" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta property="og:image:alt" content="${alt}" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
  ].join("\n    ")
