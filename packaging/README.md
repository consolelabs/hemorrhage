# Releasing hemorrhage

`packaging/prepare.mjs` builds the binary and writes every package file. It publishes nothing. Names and links come from `site/src/site.config.ts`, the version from `src/main.blood`.

## Once

1. Sign in with `gh auth login` and `npm login`. Your npm account needs publish rights in the `consolelabs` organisation, and npm asks for two-factor sign-in when you publish.
2. Clone the Homebrew tap next to this folder:

   ```sh
   gh repo clone consolelabs/homebrew-tap ../homebrew-tap
   ```

3. Make `consolelabs/hemorrhage` public before the first release. While it's private, no install method works for other people.

## Every release

Replace `VERSION`. Keep this order: steps 4 to 7 need the GitHub release from step 3.

1. Set `VERSION` in `src/main.blood`, then prepare:

   ```sh
   ./packaging/prepare.mjs
   ```

2. Commit, including the new `flake.nix` and `site/public/install.sh`, and tag:

   ```sh
   git add -A && git commit -m "chore(release): VERSION" && git tag vVERSION
   git push origin main vVERSION
   ```

3. Publish the release. This turns on `tarball`, `nix` and `mise`:

   ```sh
   gh release create vVERSION .build/release/hemorrhage-macos-arm64.tar.gz .build/release/hemorrhage-macos-arm64.tar.gz.sha256 --generate-notes
   ```

   Upload the files from this run. A new run makes a different checksum, so don't prepare again after the commit.

4. Homebrew, as a pull request on the tap:

   ```sh
   cd ../homebrew-tap && git switch main && git pull && git switch -c hemorrhage-VERSION
   cp ../bloodloss/.build/release/homebrew-tap/Formula/hemorrhage.rb Formula/
   git add Formula/hemorrhage.rb && git commit -m "chore(release): vVERSION hemorrhage formula"
   git push -u origin hemorrhage-VERSION && gh pr create --fill
   ```

5. npm:

   ```sh
   npm publish ./.build/release/npm
   ```

6. `curl`: build the site with `pnpm build` in `site/`, then put `site/dist` on your host. `install.sh` is in it.

7. MacPorts: copy `.build/release/macports/sysutils/hemorrhage` into a fork of `macports/macports-ports`, put your GitHub name in `maintainers`, run `port lint --nitpick hemorrhage`, and open a pull request. `port install` works only after they merge it.

## New releases take a day in mise and pnpm

Both skip versions younger than 24 hours. To install one sooner with mise, add `--minimum-release-age 0s`.
