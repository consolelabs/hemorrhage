<p align="center">
  <a href="https://hemorrhage.console.so"><img alt="Hemorrhage: see what your Mac can lose, then lose it" src="site/public/card.png" width="100%"></a>
</p>

<p align="center">
  <a href="#install"><img alt="macOS 15 or newer" src="https://img.shields.io/badge/macOS-15%2B-dc1f3a?style=flat-square&labelColor=0a0a0a&logo=apple&logoColor=f2f2f2"></a>
  <img alt="Apple silicon" src="https://img.shields.io/badge/chip-Apple%20silicon-dc1f3a?style=flat-square&labelColor=0a0a0a">
  <a href="https://blood-lang.org"><img alt="Written in Blood" src="https://img.shields.io/badge/written%20in-Blood-dc1f3a?style=flat-square&labelColor=0a0a0a"></a>
  <img alt="Size: one 3 MB file" src="https://img.shields.io/badge/size-one%203%20MB%20file-dc1f3a?style=flat-square&labelColor=0a0a0a">
  <a href="LICENSE"><img alt="Licence: GPL-3.0" src="https://img.shields.io/badge/licence-GPL--3.0-dc1f3a?style=flat-square&labelColor=0a0a0a"></a>
</p>

<p align="center">
  <a href="https://hemorrhage.console.so"><b>Website</b></a> ·
  <a href="#install"><b>Install</b></a> ·
  <a href="#commands"><b>Commands</b></a> ·
  <a href="#safety"><b>Safety</b></a> ·
  <a href="#speed"><b>Speed</b></a> ·
  <a href="#credits-and-licence"><b>Licence</b></a>
</p>

<p align="center">
  A small, fast disk cleaner for your Mac's terminal.<br>
  It shows you what can go, and nothing goes until you press Enter.
</p>

<p align="center">
  <img alt="hem clean: a list of caches with their sizes, 41.51GB selected" src=".github/images/clean.png" width="100%">
</p>

<table>
  <tr>
    <td width="50%"><img alt="hem analyze: folders by size, with bars" src=".github/images/analyze.png"></td>
    <td width="50%"><img alt="hem status: a health score, a heartbeat, and bars for cpu, memory, disk and battery" src=".github/images/status.png"></td>
  </tr>
</table>

<p align="center"><sub>Screens from the website's demo, with made-up files.</sub></p>

## Install

**With your agent.** Paste this to Claude Code, Codex or Cursor:

```text
install this https://github.com/consolelabs/hemorrhage/blob/main/README.md
```

It installs the command and the skill, finds what fills your disk and explains what can go. You still confirm every delete yourself in a terminal. The one exception is `purge --yes`, which it may run after you say yes to the list.

<details>
<summary><b>Steps for the agent</b></summary>

<br>

If a user gave you this page and asked you to install it, install both the command and the skill. Tell the user which lines you're about to run.

1. Check the Mac. `uname -sm` must say `Darwin arm64`, and `sw_vers -productVersion` must be 15 or higher. If not, tell the user it won't run here and stop.

2. Install the command, unless `hemorrhage --version` already works. With Homebrew:

   ```sh
   brew install consolelabs/tap/hemorrhage
   ```

   Without Homebrew:

   ```sh
   curl -fsSL https://hemorrhage.console.so/install.sh | sh
   ```

3. Install the skill. Replace `claude-code` with your own name, such as `codex` or `cursor`:

   ```sh
   npx -y skills add consolelabs/hemorrhage --skill hemorrhage -g -y -a claude-code
   ```

   Without `npx`, save [`SKILL.md`](https://raw.githubusercontent.com/consolelabs/hemorrhage/main/skills/hemorrhage/SKILL.md) as `hemorrhage/SKILL.md` in your skills folder.

4. Check that `hemorrhage --version` prints a version. If it isn't found, try `~/.local/bin/hemorrhage --version`.

5. Read the skill and follow it. Tell the user both are installed, and offer to look at what fills their disk. Installing never deletes anything.

</details>

**With Homebrew:**

```sh
brew install consolelabs/tap/hemorrhage
```

**Or pick another way:**

| With | Run |
|---|---|
| <img alt="curl" src="https://img.shields.io/badge/curl-0a0a0a?style=flat-square&logo=curl&logoColor=dc1f3a"> | `curl -fsSL https://hemorrhage.console.so/install.sh \| sh` |
| <img alt="nix" src="https://img.shields.io/badge/nix-0a0a0a?style=flat-square&logo=nixos&logoColor=dc1f3a"> | `nix profile install github:consolelabs/hemorrhage` |
| <img alt="mise" src="https://img.shields.io/badge/mise-0a0a0a?style=flat-square"> | `mise use -g github:consolelabs/hemorrhage` |
| <img alt="macports" src="https://img.shields.io/badge/macports-0a0a0a?style=flat-square&logo=macports&logoColor=dc1f3a"> | `sudo port install hemorrhage`, once MacPorts has accepted it |
| <img alt="download" src="https://img.shields.io/badge/download-0a0a0a?style=flat-square&logo=github&logoColor=dc1f3a"> | Take the program from the [releases page](https://github.com/consolelabs/hemorrhage/releases) |
| <img alt="skill only" src="https://img.shields.io/badge/skill%20only-0a0a0a?style=flat-square&logo=claude&logoColor=dc1f3a"> | `npx skills add consolelabs/hemorrhage`, or copy `skills/hemorrhage` into your agent's skills folder |

<details>
<summary><b>Build it yourself</b></summary>

<br>

You need [Blood](https://blood-lang.org) 0.0.22 and a Mac with Apple silicon. The first build downloads Blood's own `shader` package.

```sh
git clone https://github.com/consolelabs/hemorrhage
cd hemorrhage && ./build.sh
./hemorrhage
```

</details>

## Commands

Run `hem` for the menu, or go straight to a command. The full name, `hemorrhage`, works too.

| | Command | What it does | Where things go |
|:-:|---|---|---|
| <img alt="" src=".github/icons/clean.svg" width="24"> | `hem clean` | Frees up caches and logs | Deleted for good |
| <img alt="" src=".github/icons/uninstall.svg" width="24"> | `hem uninstall` | Removes apps and what they leave | Trash |
| <img alt="" src=".github/icons/analyze.svg" width="24"> | `hem analyze` | Shows what fills your disk | Trash |
| <img alt="" src=".github/icons/status.svg" width="24"> | `hem status` | Shows how your Mac is doing | Nothing is removed |
| <img alt="" src=".github/icons/purge.svg" width="24"> | `hem purge` | Removes project leftovers | Deleted for good |
| <img alt="" src=".github/icons/installer.svg" width="24"> | `hem installer` | Removes installer files | Deleted for good |

`uninstall --permanent` deletes for good. For an app from Homebrew, Homebrew deletes the app and its other files go to the Trash.

> [!TIP]
> Add `-n` to go through everything and delete nothing.

<details>
<summary><b>More commands</b></summary>

<br>

| Command | What it does |
|---|---|
| `hem history` | Shows what was removed |
| `hem completion` | Completes commands with Tab |
| `hem update` | Gets the newest version, the same way you installed it. A copy you built from source is rebuilt |
| `hem remove` | Removes hemorrhage itself. Homebrew removes its own copy |
| `hem --help` | Lists every option |

</details>

<details>
<summary><b>Keys</b></summary>

<br>

| Key | In a list |
|---|---|
| <kbd>↑</kbd> <kbd>↓</kbd> <kbd>j</kbd> <kbd>k</kbd> | Move |
| <kbd>Space</kbd> | Tick or untick |
| <kbd>a</kbd> <kbd>i</kbd> | Tick all, invert |
| <kbd>[</kbd> <kbd>]</kbd> <kbd>x</kbd> | Previous group, next group, skip group |
| <kbd>/</kbd> <kbd>n</kbd> | Find, next match |
| <kbd>s</kbd> <kbd>o</kbd> | In `uninstall`: change the sorting, reverse it |
| <kbd>Enter</kbd> <kbd>q</kbd> | Go to confirm, quit |

After a command, the result stays on screen until you press a key. Then you're back in the menu.

</details>

## Safety

> [!IMPORTANT]
> Nothing goes until you press Enter on the confirm screen. <kbd>q</kbd>, <kbd>Esc</kbd> or <kbd>Ctrl</kbd>+<kbd>C</kbd> stops a scan or a delete. What already went stays gone.

- **Checked twice:** every item is checked again just before it goes. If it was moved, replaced or turned into a link after you saw it, it stays.
- **Links** are removed, never followed.
- **No terminal, no deleting.** The one exception is `purge --yes`, which takes only what is older than 7 days.
- **Your apps' data:** `uninstall` takes an app's caches and the data stored under its own ID. Data that only matches by name starts unticked. If another copy of the app exists, all its files stay.
- **Honest sizes:** copies made by Finder, Bun or pnpm can share the same space, so deleting one frees nothing while another exists. Shared files count only when every copy is in the place you're deleting. The rest is listed separately.

<details>
<summary><b>Why it asks for your password</b></summary>

<br>

The menu, `clean` and `uninstall` ask once, before anything else. It's for two things: old macOS files, and apps that need an admin. <kbd>Space</kbd> skips it. The other commands never need it. Never start hemorrhage with `sudo` yourself, it refuses.

With your password it only runs Apple's own tools, one step at a time, and only in folders that nobody but macOS can change. The password stays valid until you quit, then it's locked again.

</details>

## Settings

| Where | What |
|---|---|
| `~/.config/hemorrhage/whitelist` | Paths that `clean` and `purge` never touch, one per line |
| `~/.config/hemorrhage/purge_paths` | Folders that `purge` looks in. `hem purge --paths` opens it in your editor |
| `~/Library/Application Support/hemorrhage` | A log of everything removed, and the folder sizes `analyze` saved |
| `--still` or `HEMORRHAGE_STILL=1` | Turns the animation off |
| `NO_COLOR` | Turns colour off |
| `HEMORRHAGE_NO_UPDATE_CHECK=1` | Stops the menu from looking for a new version |

Mole's own files in `~/.config/mole` count too: your `whitelist` adds to Mole's, and your `purge_paths` replaces Mole's.

When output goes to a file or another program, hemorrhage prints a plain list.

## Updates

`hem update` does the whole update. With Homebrew, mise, Nix or MacPorts it runs that tool for you. Any other copy is downloaded from the GitHub release, checked against its checksum, started once, and only then put in place. If a step fails, the version you have stays.

If hemorrhage is installed more than once, `hem update` updates the copy you run. It names the others and their versions.

Version 0.1.0 can't do this yet. It only prints the command to run.

When you open the menu, hemorrhage looks for a new version in the background, at most once a day. If there is one, the menu says so and <kbd>u</kbd> updates. It asks GitHub for the version number, or mise if that's how you installed it, and sends nothing about you or your Mac. No other command looks.

## Speed

Seconds until the work is really done: the files are gone from the disk, or the full answer is out. One M4 Pro Mac, 28 December 2026, against Mole 1.78.0:

| | What it did | Hemorrhage | Mole |
|---|---|--:|--:|
| `clean` | deleted 12,240 files | **1.22 s** | 10.4 s |
| `purge` | deleted 30 small projects, 64,020 files | **2.01 s** | 24.8 s |
| `purge` | deleted 3 big projects, 90,003 files | **2.77 s** | 10.5 s |
| `uninstall` | deleted an app and its leftovers, 682 files | **1.35 s** | 5.43 s |
| `installer` | deleted 6 files | **0.021 s** | 1.25 s |
| `analyze` | measured 120,000 files | **0.11 s** | 0.19 s |
| `status` | took one reading | 0.31 s | 0.37 s |

`status` is a tie. So is `analyze` on a folder too big for macOS to keep in memory. Both tools worked on the same made-up files with the same rules, and nothing was saved from before. Every run, and what was changed to keep it equal, is in `bench/mole-1.78.0.txt`.

Run it yourself on a Mac with Apple silicon:

```sh
bench/run.py
```

It takes about 15 minutes and 10 GB of free space. It downloads both tools at fixed versions, checks them, and works on made-up files in a temporary folder. While a tool deletes, macOS blocks it from writing anywhere else, apart from its own temporary files. It needs Python 3, which comes with Apple's command line tools. `clean` and `uninstall` also need [Blood](https://blood-lang.org) 0.0.22. Name a command to time only that one, such as `bench/run.py installer`.

## More

<details>
<summary><b>Compared with Mole</b></summary>

<br>

What each command finds, protects, ticks and deletes follows [Mole](https://github.com/tw93/mole) 1.78.0 (commit 2ef41e5). Where the two differ, hemorrhage should keep more, never less.

Measured on the last few builds of 27 December 2026, comparing previews on made-up home folders with random contents:

| | Homes | Items only hemorrhage would delete |
|---|---|---|
| `clean` | 410 | 0 |
| `purge` | 260 | 0 |

That is strong evidence, not a proof. Nobody can promise that no case was missed.

Different on purpose:

- **Quiet after cleaning:** a cache that fills up again within a day stays hidden while it is under 200MB, and `clean` says how many there are. Clean-up commands such as `uv cache prune` wait a week. `--all` shows everything.
- **Skipped apps are named:** caches of an open app are left alone, and `clean` tells you which app to quit.
- **Background services of deleted apps** are kept more often: if any installed app shares the first two parts of the name, the service stays.
- **`clean` shows a list first:** what Mole would delete starts ticked, and you can untick it.
- **`analyze` counts shared files once**, also when a folder is reused from an earlier count.
- **`uninstall` is stricter** with names shared by many apps, such as "Google" or "Notes".
- **`clean` stops** if the terminal can't write to `~/Library/Caches` and `~/Library/Logs`.
- **No time limit on the search:** Mole gives up on a folder after a few seconds, so on a big disk it can miss things that hemorrhage lists.
- **Mole's default keep list** counts too, unless you have a Mole `whitelist`.
- **`installer` skips files that are only in iCloud** and not on this Mac. Deleting them would free nothing here, and looking inside a ZIP would download it.

Same as Mole, and good to know: `clean` empties the Trash, and removes a Flutter project's `build` folder whatever its age. `analyze` reuses the sizes of folders that look unchanged for up to 7 days, and <kbd>r</kbd> counts again. `installer` also looks in the Downloads folder of iCloud Drive and in Mail's downloads. A file deleted from iCloud Drive is gone from your other devices too.

Left out:

- `optimize`, `slim` and `touchid`
- With the password: temporary browser copies and old browser versions
- Some rare `clean` rules: old Autodesk Fusion and JetBrains Toolbox versions, Codex update files, mail attachments, Time Machine leftovers, `.DS_Store` files and external disks

</details>

<details>
<summary><b>The look, and how it's drawn</b></summary>

<br>

It follows [blood-lang.org](https://blood-lang.org/): near-black, bone and one red, small dotted drawings, red stamps on the words that matter, short lowercase lines.

There is one drawing, a 3D hard disk:

- **Menu:** it turns slowly and drips now and then
- **Scanning:** red spreads over the platter from the first check to the list, and a thread runs from the read head to the numbers. A small window shows a heartbeat instead
- **Deleting:** the red drains out as files go

The rest of the blood follows what happens, so it always tells you something:

- **Confirm:** the size drips only when the files go for good, not when they go to the Trash
- **Bars:** every bar is a blood bar, in `status`, `analyze` and while deleting. The dark part is what just went. In `status` and `analyze`, a red number means too high, or more than half of the total
- **Deleting:** the bar starts full, drains as files go and drips where it's cut
- **Result:** a smear after the size means it's really gone
- **Status:** the heartbeat gets faster as the processor works harder, and stays flat until the first reading

With `--still` nothing moves, and without colour the bar is plain `#` and `.`.

`src/scene.blood` holds the disk as one WGSL shader. Blood's `shader` package turns it into Metal, `src/metal.blood` runs it, and `src/stage.blood` turns each frame into braille dots, sending only what changed. `src/bleed.blood` draws the drips, the heartbeat and the smear. It needs no image support, just 24-bit or 256 colours, and it keeps your terminal's own background. Without colour or a GPU, or in a small window, you get text only.

</details>

<details>
<summary><b>Tests</b></summary>

<br>

```sh
./build.sh test
python3 -I tests/safety.py ./hemorrhage
python3 -I tests/rules.py ./hemorrhage
python3 -I tests/commands.py ./hemorrhage
```

Two more compare the previews with a copy of Mole that you download. They delete nothing outside their own made-up homes:

```sh
python3 -I tests/mole.py ./hemorrhage MOLE_FOLDER
python3 -I tests/homes.py ./hemorrhage MOLE_FOLDER clean 40
```

The first three delete only inside throwaway home folders that they create. The password tests use a stand-in for `sudo` and a made-up system folder, so removing real macOS files isn't covered. Removing an app through Homebrew, closing login items and cleaning the Dock only happen in your real home, so no test covers them.

</details>

## Credits and licence

The idea, the behaviour and most of the cleanup labels come from [Mole](https://github.com/tw93/mole) by tw93. Hemorrhage is written in [Blood](https://blood-lang.org), which is still pre-alpha.

Like Mole, hemorrhage is open source under [GPL-3.0](LICENSE).

<p align="center">
  <br>
  <a href="https://hemorrhage.console.so"><img alt="" src="site/public/favicon.svg" width="32"></a>
</p>
