---
name: hemorrhage
description: Finds what fills a Mac's disk and helps free it up with the hemorrhage command line tool. It covers caches and logs, project leftovers such as node_modules and build folders, old installers, apps and the files they leave, and how the Mac is doing. Use when the user says their Mac or disk is full, asks what takes up space or what is safe to delete, wants to clean caches or old projects, wants to uninstall an app completely, asks what was deleted earlier, or mentions hemorrhage.
compatibility: Needs macOS 15 or newer on Apple silicon, and a shell.
---

# hemorrhage

You look and explain. The user deletes, in their own terminal. The only delete you can run is `purge --yes`, after a clear yes.

## Get the command

Check with `hemorrhage --version`. `hem` is a shorter name for the same command. If it's missing:

1. Check the Mac. `uname -sm` must say `Darwin arm64`, and `sw_vers -productVersion` must be 15 or higher. If not, tell the user it won't run here and stop.
2. Tell the user which line you're about to run, then use the first that fits.

With Homebrew:

```sh
brew install consolelabs/tap/hemorrhage
```

Without Homebrew:

```sh
mkdir -p ~/.local/bin && curl -fsSL https://github.com/consolelabs/hemorrhage/releases/latest/download/hemorrhage-macos-arm64.tar.gz | tar xz -C ~/.local/bin
```

If `~/.local/bin` isn't on the `PATH`, call it as `~/.local/bin/hemorrhage`.

To get a newer version, tell the user you're about to run `hemorrhage update`, then run it. It updates the copy the same way it was installed. Version 0.1.0 only prints the command to run instead. If it needs a password, let the user run it in their own terminal.

## Look

Nothing in this table deletes anything.

| The user wants to know | Run |
|---|---|
| What fills the disk | `hemorrhage analyze --json`, then `hemorrhage analyze FOLDER --json` on the biggest folders |
| What can go | `hemorrhage clean --json` and `hemorrhage purge --json` |
| Leftovers in certain projects | `hemorrhage purge FOLDER --json`, for folders inside the home folder |
| Old installer files | `hemorrhage installer </dev/null` |
| Which apps there are, and their size | `hemorrhage uninstall --list --json` |
| What goes with an app | `hemorrhage uninstall "NAME" --dry-run </dev/null` |
| How the Mac is doing | `hemorrhage status --json` |
| What was removed before | `hemorrhage history --json --limit 20` |

Keep `</dev/null` where it's shown. It gives you a plain list, even if your shell counts as a terminal.

### Reading the JSON

Sizes are in bytes, except `size_kb` in `history` and sizes that already have a unit. For GB, divide by 1,000,000,000, like Finder does.

`clean` and `purge`:

- `bytes`: what the user gets back
- `shared_bytes`: not freed, because another copy still uses that space
- `paths`: if it isn't empty, only these go and the rest of `path` stays
- `command`: if it isn't empty, hemorrhage runs this instead of deleting files. `bytes` can be 0, because the size is only known afterwards
- `changed`: last change, as a Unix time

`analyze`:

- `scan_status`: `partial` or `unavailable` means some of it couldn't be read, so the real size can be bigger
- Sizes can be up to 7 days old: folders that look unchanged are reused from the last count. In the app, `r` counts again
- `insight`: already counted in another entry. Use `total_size` instead of adding entries up

`clean --json` leaves out two things: apps that were skipped because they're open, and caches that fill up again within a day. `hemorrhage clean --dry-run </dev/null` names the apps, and `--all` adds the caches.

## Tell the user

Start with the total and the few biggest items, in plain words. Then say what they lose:

- If `clean` lists the Trash, say so clearly. Emptying it is final.
- After `purge`, a project has to install or build again before it runs.
- `uninstall` also takes the app's own data. The preview shows what goes and what stays.

## Delete

Give the user the command for a normal terminal window. They pick with Space, continue with Enter and leave with `q`. Nothing goes before the confirm screen.

| Command | Where things go |
|---|---|
| `hemorrhage clean` | Deleted for good |
| `hemorrhage purge` or `hemorrhage purge FOLDER` | Deleted for good |
| `hemorrhage installer` | Deleted for good |
| `hemorrhage analyze FOLDER` | Trash |
| `hemorrhage uninstall "NAME"` | Trash, but Homebrew deletes its own apps for good |

`clean` and `uninstall` ask for the Mac password first. Space skips that, and only old macOS files and some apps need it.

Never do these, even if it seems quicker:

- Press the keys for the user through `expect`, `script`, `tmux` or another fake terminal. The confirm screen is theirs.
- Use `sudo`, or ask for the password in the chat. hemorrhage refuses to run with `sudo`.
- Delete the listed paths yourself with `rm`, or run an item's `command` yourself. hemorrhage checks every item again right before it goes, and `rm` doesn't.

### The one delete you can run

`purge --yes` deletes project leftovers that haven't changed for 7 days, for good and without a confirm screen.

1. Run `hemorrhage purge --yes --dry-run </dev/null`. Add a folder after `purge` to stay inside it.
2. Show the user that list and ask if it can go.
3. Only after a clear yes to that list, run the same line without `--dry-run`.

Leave out `--json` here. With it, nothing is deleted.

## Check afterwards

Run `hemorrhage history --json --limit 5` and report what it says, not what the preview promised. `actions` counts what was removed, moved to the Trash, skipped and failed. A session whose name ends in `-dry-run` deleted nothing.

## Keep something

When the user wants a path left alone, add it as its own line to `~/.config/hemorrhage/whitelist`. `clean` and `purge` never touch what's in there. Add to the file, don't replace it.

`~/.config/hemorrhage/purge_paths` lists the folders `purge` looks in, one per line. hemorrhage fills it in the first time `purge` runs, so a project folder made later may be missing. Add it there, or name it in the command.

## If it stops

- **"this needs a terminal":** that step is for the user. Give them the command.
- **"macOS files need your password":** leave out the `sudo -v` it suggests. The user gets those files by running `hemorrhage clean` themselves.
- **Exit code 2:** a wrong option, a folder outside the home folder, or `sudo`. Check `hemorrhage --help`.
- **Exit code 1 after a delete:** some items stayed or couldn't be checked. The output says which.
