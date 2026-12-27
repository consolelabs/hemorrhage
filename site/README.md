# hemorrhage site

```sh
pnpm install
pnpm dev
```

`pnpm build` writes a static site to `dist/`. Any static host works, and it can sit in a subfolder.

## Before you publish

Fill in `src/site.config.ts`:

- `owner`: the GitHub account or organisation
- `domain`: where the site lives, without `https://`

The build lists what is still missing. Every install command and link is made from that file. If a package gets a different name somewhere, change `brew`, `npm`, `port` or `tarball` there. To drop a way to install, delete its line from `methods`.

The same blanks are in two files outside the site, and the build does not check them:

- `skills/hemorrhage/SKILL.md`: `<owner>`
- the root `README.md`: `<owner>` and `<domain>`

`curl` expects an `install.sh` at the root of the domain. Put it in `public/`.

## Deploy

The site is live at https://hemorrhage.console.so. `pnpm run deploy` builds it and publishes it again. It is a static Cloudflare Worker called `hemorrhage` on the Console Labs account, set up in `wrangler.jsonc`. It needs Node 22 and a Cloudflare login (`pnpm dlx wrangler@4.172.1 login`).

## Where things are

- `src/parts/`: the sections of the page
- `src/parts/demo-data.ts`: the made-up files in the playable screens
- `src/dots/Scene.tsx`: the one 60fps loop every drawing runs on. It lowers the detail by itself when frames come late
- `src/dots/disk.ts`: the disk you can touch: spin, arm, blocks, and where they are on screen
- `src/dots/drops.ts`: the falling blood
- `src/dots/shaders.ts` and `scenes.ts`: the drawings. The disk is the same shader as in the CLI
- `public/card.png`: the picture shown when the link is shared
- `public/disk.png`: shown when the browser has no WebGL

People who ask for reduced motion get still pictures, and everything still works.

OpenMono and Anton are under the SIL Open Font License, included in `public/fonts/`.
