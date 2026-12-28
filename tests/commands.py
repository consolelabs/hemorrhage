import importlib.util, json, os, re, shutil, signal, stat, subprocess, sys, tempfile, time, zipfile

BIN = os.path.abspath(sys.argv[1])
source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "safety.py")).read().split("PROJECTS = {")[0]
sys.argv = [sys.argv[0], BIN, "99"]
exec(source)
LOGS = "Library/Application Support/hemorrhage"


def home_of():
    root = os.path.realpath(tempfile.mkdtemp(prefix="hemorrhage-test-"))
    home = f"{root}/home"
    for d in ("Library/Application Support", ".config", "Downloads", "Desktop", "bin"):
        os.makedirs(f"{home}/{d}")
    return root, home


def call(home, *args, env=None):
    return subprocess.run([BIN, *args], text=True, capture_output=True, timeout=50, stdin=subprocess.DEVNULL, env={"HOME": home, "PATH": "/usr/bin:/bin"} | (env or {}))


class With(Screen):
    def __init__(self, home, *args, env=None, **more):
        self.more = env or {}
        real = os.execve

        def execve(path, argv, e):
            real(path, argv, e | self.more)
        os.execve = execve
        try:
            super().__init__(home, *args, **more)
        finally:
            os.execve = real


def zipped(path, *names):
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            z.writestr(n, "x" * 50)


def installers():
    root, home = home_of()
    d = f"{home}/Downloads"
    keep = {"notes.txt", "photos.zip", "late.zip", "broken.zip", "folder.pkg", "deep/one/two.dmg", "link.dmg", "Surge-5.dmg"}
    want = {"App.DMG", "tool.pkg", "disk.iso", "xc.xip", "app.zip", ".hidden.dmg", "sub/in.mpkg"}
    for n in ("notes.txt", "broken.zip", "App.DMG", "tool.pkg", "disk.iso", "xc.xip", ".hidden.dmg", "sub/in.mpkg", "deep/one/two.dmg", "Surge-5.dmg"):
        put(f"{d}/{n}", 300_000)
    os.makedirs(f"{d}/folder.pkg/Contents")
    os.symlink(f"{d}/App.DMG", f"{d}/link.dmg")
    zipped(f"{d}/photos.zip", "a.jpg", "my.application.txt")
    zipped(f"{d}/app.zip", "readme", "Cool.app/Contents/Info.plist")
    zipped(f"{d}/late.zip", *[f"f{i}" for i in range(50)], "Cool.app/x")
    put(f"{home}/Library/Caches/Homebrew/downloads/{'a' * 64}--wget--1.0.dmg", 1000)
    cloud = f"{home}/Library/Mobile Documents/com~apple~CloudDocs"
    mail = f"{home}/Library/Containers/com.apple.mail/Data/Library/Mail Downloads"
    for n in ("Downloads/cloud.dmg", "Downloads/sub/cloud.pkg", "Downloads/Surge-5.dmg", "Downloads/notes.txt", "Downloads/a/b/deep.dmg", "Documents/mine.dmg", "other.dmg"):
        put(f"{cloud}/{n}", 1000)
    for n in ("AAAA/mail.dmg", "direct.pkg", "AAAA/letter.pdf", "AAAA/b/deep.dmg", "../other.dmg"):
        put(os.path.normpath(f"{mail}/{n}"), 1000)
    others = {f"~/Library/Mobile Documents/com~apple~CloudDocs/Downloads/{n}" for n in ("cloud.dmg", "sub/cloud.pkg")} | {f"~/Library/Containers/com.apple.mail/Data/Library/Mail Downloads/{n}" for n in ("AAAA/mail.dmg", "direct.pkg")}
    before = snapshot(root)
    r = call(home, "installer")
    seen = {l.split("  ")[-1].strip() for l in r.stdout.split("\n")[:-2]}
    seen = {s for s in seen if not s.startswith("/Users/Shared")}
    check("installer finds exactly the installers", seen == {f"~/Downloads/{w}" for w in want} | others | {f"~/Library/Caches/Homebrew/downloads/{'a' * 64}--wget--1.0.dmg"}, sorted(seen))
    check("installer without a terminal deletes nothing", r.returncode == 0 and snapshot(root) == before)
    s = Screen(home, "installer")
    s.until("path ")
    check("nothing starts ticked", "●" not in s.last() and "0 selected" in s.last(), s.last())
    check("the Homebrew hash is hidden", "wget--1.0.dmg" in s.last() and "aaaa--" not in s.last().split("path")[0])
    s.send("\r")
    check("enter with nothing ticked deletes nothing", s.finish() == 0 and snapshot(root) == before)
    s = Screen(home, "installer")
    s.until("path ")
    s.send("/tool.pkg\r")
    s.send(" \r")
    s.until("esc cancel")
    s.send("y")
    s.finish()
    check("only enter confirms", snapshot(root) == before)
    s = Screen(home, "installer", "--dry-run")
    s.until("path ")
    s.send("/tool.pkg\r")
    s.send(" \r")
    s.until("esc cancel")
    s.send("\r")
    check("installer dry run deletes nothing", s.finish() == 0 and snapshot(root) == before and "would go" in s.all)
    s = Screen(home, "installer")
    s.until("path ")
    s.send("/tool.pkg\r")
    s.send(" ")
    s.send("/App.DMG\r")
    s.send(" \r")
    s.until("esc cancel")
    with open(f"{d}/App.DMG", "ab") as f:
        f.write(b"new")
    s.send("\r")
    code = s.finish()
    gone = set(before) - set(snapshot(root))
    check("installer removes only the ticked file, not the changed one", code == 1 and gone == {"home/Downloads/tool.pkg"} and "changed since the scan" in s.all, (code, gone, s.last()[-400:]))
    h = json.loads(call(home, "history", "--json").stdout)
    check("history has the installer files", [x["path"] for x in h["deletions"] if x["status"] == "ok"] == [f"{d}/tool.pkg"] and h["sessions"][0]["actions"]["removed"] == 1, h)
    before = snapshot(root)
    s = Screen(home, "installer")
    s.until("path ")
    s.send("/cloud.dmg\r")
    s.send(" ")
    s.send("/mail.dmg\r")
    s.send(" \r")
    s.until("esc cancel")
    s.send("\r")
    code = s.finish()
    gone = {os.path.relpath(p, "home") for p in set(before) - set(snapshot(root)) if not p.startswith(f"home/{LOGS}")}
    check("installer removes ticked files from iCloud and Mail, nothing else there", code == 0 and gone == {os.path.relpath(f"{cloud}/Downloads/cloud.dmg", home), os.path.relpath(f"{mail}/AAAA/mail.dmg", home)}, (code, gone, s.last()[-400:]))
    shutil.rmtree(root)


def histories():
    root, home = home_of()
    r = call(home, "history")
    check("history with no logs is fine", r.returncode == 0 and r.stdout.count("nothing yet") == 2, r.stdout)
    logs = f"{home}/{LOGS}"
    os.makedirs(logs)
    open(f"{logs}/operations.log.old", "w").write("""
# ========== clean run=20260101000000-1-1 session started at 2026-01-01 00:00:00 ==========
[2026-01-01 00:00:01] [clean run=20260101000000-1-1] REMOVED /a (1.0MB)
[2026-01-01 00:00:01] [clean run=20260101000000-1-1] SKIPPED /b (protected)
junk line
# ========== clean run=20260101000000-1-1 session ended at 2026-01-01 00:00:02, 1 items, 1.0MB ==========
""")
    open(f"{logs}/operations.log", "w").write("""
# ========== purge run=20260102000000-1-1 session started at 2026-01-02 00:00:00 ==========
[2026-01-02 00:00:01] [purge run=20260102000000-1-1] FAILED /c (error)
[2026-01-03 00:00:01] [installer] REMOVED /d (1KB)
[2026-01-04 00:00:01] [installer] REMOVED /e (1KB)
""")
    open(f"{logs}/deletions.log", "w").write("2026-01-03T00:00:01+0700\tpermanent\t1\tok\t/d\nbad\n2026-01-04T00:00:01+0700\ttrash\tunknown\tok\t/e\n")
    h = json.loads(call(home, "history", "--json").stdout)
    check("history groups sessions, newest first", [s["command"] for s in h["sessions"]] == ["installer", "purge", "clean"], h["sessions"])
    check("history counts actions", h["sessions"][0]["actions"]["removed"] == 2 and h["sessions"][2]["actions"] == {"removed": 1, "trashed": 0, "skipped": 1, "failed": 0, "rebuilt": 0, "other": 0} and h["sessions"][2]["size"] == "1.0MB" and h["sessions"][2]["items"] == 1)
    check("an unfinished run has no end", h["sessions"][1]["ended_at"] == "")
    check("history lists deletions, newest first", [(x["path"], x["size_kb"]) for x in h["deletions"]] == [("/e", None), ("/d", 1)], h["deletions"])
    check("history obeys the limit", len(json.loads(call(home, "history", "--json", "--limit", "1").stdout)["sessions"]) == 1)
    check("history refuses a bad limit", all(call(home, "history", "--limit", x).returncode for x in ("0", "201", "x")))
    shutil.rmtree(root)


def completions():
    root, home = home_of()
    for shell in ("zsh", "bash", "fish"):
        text = call(home, "completion", shell).stdout
        check(f"{shell} script names every command", all(c in text for c in ("clean", "uninstall", "analyze", "status", "purge", "installer", "history", "completion", "update", "remove")))
        if shutil.which(shell):
            check(f"{shell} accepts the script", subprocess.run([shell, "-n"], input=text, text=True, capture_output=True).returncode == 0)
    got = subprocess.run(["bash", "-c", f'eval "$({BIN} completion bash)"; COMP_WORDS=(hemorrhage un); COMP_CWORD=1; _hemorrhage; echo "${{COMPREPLY[@]}}"'], text=True, capture_output=True)
    check("bash completes a command", got.stdout.strip() == "uninstall", got)
    got = subprocess.run(["bash", "-c", f'eval "$({BIN} completion bash)"; complete -p hem'], text=True, capture_output=True)
    check("bash completes the short name too", "_hemorrhage hem" in got.stdout, got)
    shutil.copy(BIN, f"{home}/bin/hemorrhage")
    os.symlink("hemorrhage", f"{home}/bin/hem")
    path = {"PATH": f"{home}/bin:/usr/bin:/bin", "SHELL": "/bin/zsh"}
    os.makedirs(f"{home}/dots")
    open(f"{home}/dots/zshrc", "w").write("export A=1\nalias x=y")
    os.chmod(f"{home}/dots/zshrc", 0o600)
    os.symlink(f"{home}/dots/zshrc", f"{home}/.zshrc")
    before = snapshot(root)
    s = With(home, "completion", env=path)
    s.until("esc cancel")
    s.send("\x1b")
    check("completion can be cancelled", s.finish() == 0 and snapshot(root) == before)
    check("completion without a terminal changes nothing", call(home, "completion", env=path).returncode == 1 and snapshot(root) == before)
    check("completion dry run changes nothing", call(home, "completion", "--dry-run", env=path).returncode == 0 and snapshot(root) == before)
    s = With(home, "completion", env=path)
    s.until("esc cancel")
    s.send("\r")
    s.finish()
    text = open(f"{home}/.zshrc").read()
    check("completion adds its lines and keeps the rest", text.startswith("export A=1\nalias x=y\n") and text.count("hemorrhage shell completion") == 1, text)
    check("the link and the file mode stay", os.path.islink(f"{home}/.zshrc") and stat.S_IMODE(os.stat(f"{home}/dots/zshrc").st_mode) == 0o600)
    for _ in range(2):
        s = With(home, "completion", env=path)
        s.finish()
    check("running it again doesn't add more", open(f"{home}/.zshrc").read() == text, open(f"{home}/.zshrc").read())
    check("without hemorrhage on the PATH it stops", With(home, "completion", env={"SHELL": "/bin/zsh"}).finish() == 1)

    os.makedirs(f"{home}/.config/hemorrhage")
    open(f"{home}/.config/hemorrhage/whitelist", "w").write("x\n")
    os.makedirs(f"{home}/{LOGS}", exist_ok=True)
    open(f"{home}/{LOGS}/operations.log", "w").write("")
    open(f"{home}/bin/other", "w").write("keep")
    before = snapshot(root)
    tool = f"{home}/bin/hemorrhage"
    r = subprocess.run([tool, "remove"], text=True, capture_output=True, stdin=subprocess.DEVNULL, env={"HOME": home} | path)
    check("remove without a terminal changes nothing", r.returncode == 1 and snapshot(root) == before)
    r = subprocess.run([tool, "remove", "--dry-run"], text=True, capture_output=True, stdin=subprocess.DEVNULL, env={"HOME": home} | path)
    check("remove dry run changes nothing", r.returncode == 0 and snapshot(root) == before, r.stdout)
    here = BIN
    globals()["BIN"] = tool
    s = With(home, "remove", env=path)
    s.until("esc cancel")
    s.send("y")
    s.finish()
    check("only enter removes", snapshot(root) == before)
    s = With(home, "remove", env=path)
    s.until("esc cancel")
    s.send("\r")
    code = s.finish()
    globals()["BIN"] = here
    check("remove takes the program, the lines and the settings", code == 0 and not os.path.exists(tool) and not os.path.lexists(f"{home}/bin/hem") and open(f"{home}/.zshrc").read() == "export A=1\nalias x=y\n" and not os.path.exists(f"{home}/.config/hemorrhage"), (code, s.last()[-500:]))
    check("a throwaway home never reaches the real Homebrew", "/opt/" not in s.all and "/usr/local" not in s.all, s.all[-600:])
    check("settings go to the Trash, logs and other files stay", os.path.exists(f"{home}/.Trash/hemorrhage/whitelist") and os.path.exists(f"{home}/{LOGS}/operations.log") and os.path.exists(f"{home}/bin/other") and os.path.exists(here))
    shutil.rmtree(root)


FAKE_CURL = """#!/bin/sh
cd "HOME" || exit 1
for last; do :; done
out=
while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done
echo "$last" >> asked
[ -n "$out" ] && [ "$out" != /dev/null ] && dirname "$out" >> folders
[ -e offline ] && exit 6
case "$last" in
  */releases/latest) printf 'https://github.com/consolelabs/hemorrhage/releases/tag/v%s' "$(cat newest)" ;;
  *hemorrhage.rb) printf 'url "https://github.com/consolelabs/hemorrhage/releases/download/v%s/x.tar.gz"\\n' "$(cat newest)" ;;
  *) cp "release/${last##*/}" "$out" ;;
esac
"""


def program(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o755)


def offer(home, says="9.9.9", version="9.9.9"):
    shutil.rmtree(f"{home}/release", ignore_errors=True)
    program(f"{home}/release/hemorrhage", f"#!/bin/sh\necho hemorrhage {says}\n")
    name = "hemorrhage-macos-arm64.tar.gz"
    subprocess.run(["tar", "czf", name, "hemorrhage"], cwd=f"{home}/release", check=True)
    with open(f"{home}/release/{name}.sha256", "w") as f:
        subprocess.run(["shasum", "-a", "256", name], cwd=f"{home}/release", check=True, stdout=f)
    program(f"{home}/bin/curl", FAKE_CURL.replace("HOME", home))
    open(f"{home}/newest", "w").write(version)


def updates():
    root, home = home_of()

    def go(path):
        return subprocess.run([path, "update"], text=True, capture_output=True, stdin=subprocess.DEVNULL, env={"HOME": home, "PATH": "/usr/bin:/bin"})

    def version(path):
        return subprocess.run([path, "--version"], text=True, capture_output=True).stdout.strip()
    mine = version(BIN)
    tool = f"{home}/my tools/hemorrhage"
    os.makedirs(os.path.dirname(tool))
    shutil.copy(BIN, tool)
    os.symlink("hemorrhage", f"{home}/my tools/hem")
    offer(home)
    open(f"{home}/offline", "w").close()
    r = go(tool)
    check("update says so when it can't look", r.returncode == 1 and "are you online?" in r.stdout and f'| tar xz -C "{home}/my tools"' in r.stdout and version(tool) == mine, r.stdout)
    os.remove(f"{home}/offline")
    for n in (mine.split()[-1], "0.0.9", "0.1.0", "later", "9.9", "9.9.9-beta"):
        open(f"{home}/newest", "w").write(n)
        r = go(tool)
        check(f"update stays put when the newest is {n}", version(tool) == mine and r.returncode == (0 if n[0] == "0" else 1), r.stdout)
    offer(home)
    with open(f"{home}/release/hemorrhage-macos-arm64.tar.gz", "ab") as f:
        f.write(b"x")
    r = go(tool)
    check("a download that doesn't match its checksum is dropped", r.returncode == 1 and "checksum" in r.stdout and version(tool) == mine, r.stdout)
    offer(home, says="9.9.8")
    r = go(tool)
    check("a download of another version is dropped", r.returncode == 1 and "doesn't start" in r.stdout and version(tool) == mine, r.stdout)
    offer(home)
    r = go(f"{home}/my tools/hem")
    check("update replaces a downloaded copy", r.returncode == 0 and "hemorrhage 9.9.9 is ready" in r.stdout and version(tool) == "hemorrhage 9.9.9" and os.access(tool, os.X_OK), r.stdout)
    check("and keeps the short name", os.readlink(f"{home}/my tools/hem") == "hemorrhage" and sorted(os.listdir(f"{home}/my tools")) == ["hem", "hemorrhage"])
    used = set(open(f"{home}/folders").read().split("\n")) - {""}
    check("downloads never stay behind, not even failed ones", len(used) == 3 and not any(os.path.lexists(p) for p in used), used)
    check("and writes it down", f"updated to 9.9.9" in open(f"{home}/{LOGS}/operations.log").read())
    os.remove(tool)
    shutil.copy(BIN, tool)
    os.chmod(f"{home}/my tools", 0o555)
    program(f"{home}/bin/sudo", f'#!/bin/sh\nchmod 755 "{home}/my tools"\n"$@"\n')
    r = go(tool)
    check("a folder that needs a password goes through sudo", r.returncode == 0 and "needs your password" in r.stdout and version(tool) == "hemorrhage 9.9.9", r.stdout)
    brew = f"{home}/brew/Cellar/hemorrhage/0.1.0/bin/hemorrhage"
    os.makedirs(os.path.dirname(brew))
    shutil.copy(BIN, brew)
    program(f"{home}/brew/bin/brew", f'#!/bin/sh\necho "$@" >> "{home}/brewed"\n')
    os.symlink(brew, f"{home}/brew/bin/hemorrhage")
    r = go(f"{home}/brew/bin/hemorrhage")
    check("Homebrew updates its own copy", open(f"{home}/brewed").read() == "update\nupgrade hemorrhage\n", r.stdout)
    check("and one that changed nothing isn't called done", r.returncode == 1 and "isn't version 9.9.9" in r.stdout and "brew upgrade hemorrhage" in r.stdout, r.stdout)
    program(f"{home}/brew/bin/brew", f'#!/bin/sh\n[ "$1" = update ] && exit 1\nrm "{home}/brew/bin/hemorrhage"\ncp "{home}/release/hemorrhage" "{home}/brew/bin/hemorrhage"\n')
    r = go(f"{home}/brew/bin/hemorrhage")
    check("Homebrew's new version is checked", r.returncode == 0 and "hemorrhage 9.9.9 is ready" in r.stdout, r.stdout)
    folder = f"{home}/mise/installs/github-consolelabs-hemorrhage"
    os.makedirs(f"{folder}/0.1.0")
    shutil.copy(BIN, f"{folder}/0.1.0/hemorrhage")
    program(f"{home}/.local/bin/mise", f'#!/bin/sh\n[ "$1" = latest ] && exit 0\nexit 1\n')
    r = go(f"{folder}/0.1.0/hemorrhage")
    check("mise may hold a new version back", r.returncode == 0 and "a day after" in r.stdout, r.stdout)
    program(f"{home}/.local/bin/mise", f'#!/bin/sh\n[ "$1" = latest ] && echo 9.9.9 && exit 0\nmkdir "{folder}/9.9.9"\ncp "{home}/release/hemorrhage" "{folder}/9.9.9/"\n')
    r = go(f"{folder}/0.1.0/hemorrhage")
    check("mise updates its own copy", r.returncode == 0 and "hemorrhage 9.9.9 is ready" in r.stdout, r.stdout)
    src = f"{home}/src-tree"
    os.makedirs(f"{src}/src")
    open(f"{src}/package.blood", "w").write('Package {\n    name: "hemorrhage"\n}\n')
    open(f"{src}/src/main.blood", "w").write("")
    shutil.copy(BIN, f"{src}/hemorrhage")
    fake = f"{home}/bin/blood"
    env = {"HOME": home, "PATH": "/usr/bin:/bin", "BLOOD": fake}

    def go(*args):
        return subprocess.run([f"{src}/hemorrhage", "update", *args], text=True, capture_output=True, stdin=subprocess.DEVNULL, env=env)
    check("update does nothing when it is current", "already built" in go().stdout)
    open(fake, "w").write("#!/bin/sh\necho broken; exit 1\n")
    os.chmod(fake, 0o755)
    old = open(f"{src}/hemorrhage", "rb").read()
    r = go("--force")
    check("a failed build keeps the old program", r.returncode == 1 and open(f"{src}/hemorrhage", "rb").read() == old, r.stdout)
    open(fake, "w").write("#!/bin/sh\necho not a program > .hemorrhage-new\n")
    r = go("--force")
    check("a build that doesn't start keeps the old program", r.returncode == 1 and open(f"{src}/hemorrhage", "rb").read() == old and not os.path.exists(f"{src}/.hemorrhage-new"), r.stdout)
    open(fake, "w").write("#!/bin/sh\nprintf '#!/bin/sh\\necho hemorrhage 9.9.9\\n' > .hemorrhage-new; chmod 755 .hemorrhage-new\n")
    r = go("--force")
    check("a good build replaces the program", r.returncode == 0 and "9.9.9" in r.stdout and b"9.9.9" in open(f"{src}/hemorrhage", "rb").read(), r.stdout)
    shutil.rmtree(root)


def app(home, name, ident, where="Applications", runs="Main", extra=None):
    import plistlib
    base = f"{home}/{where}/{name}.app"
    put(f"{base}/Contents/Resources/data.bin", 200_000)
    os.makedirs(f"{base}/Contents/MacOS", exist_ok=True)
    subprocess.run(["/usr/bin/cc", "-x", "c", "-", "-o", f"{base}/Contents/MacOS/{runs}"], input="int sleep(unsigned);int main(){sleep(600);return 0;}", text=True, check=True)
    info = {"CFBundleExecutable": runs, "CFBundleName": name} | ({"CFBundleIdentifier": ident} if ident else {}) | (extra or {})
    plistlib.dump(info, open(f"{base}/Contents/Info.plist", "wb"))
    return base


def there(home, *paths):
    return [p for p in paths if os.path.lexists(f"{home}/{p}")]


def uninstalls():
    import plistlib
    root, home = home_of()
    base = app(home, "Blobfish", "com.example.blobfish", runs="Blobfish")
    app(home, "Other Tool", "com.example.other")
    app(home, "Blobfish Extra", "com.example.blobfishextra")
    ext = f"{base}/Contents/PlugIns/Share.appex/Contents"
    os.makedirs(ext)
    plistlib.dump({"CFBundleIdentifier": "com.example.blobfish.share"}, open(f"{ext}/Info.plist", "wb"))
    L = "Library"
    auto = [f"{L}/Caches/com.example.blobfish", f"{L}/Caches/Blobfish", f"{L}/Logs/Blobfish", f"{L}/Caches/com.example.blobfish.ShipIt", f"{L}/Caches/blobfish-updater", f"{L}/Caches/com.example.blobfish.share"]
    own = [f"{L}/Application Support/com.example.blobfish", f"{L}/Containers/com.example.blobfish", f"{L}/Containers/com.example.blobfish.share", f"{L}/WebKit/com.example.blobfish", f"{L}/HTTPStorages/com.example.blobfish"]
    files = [f"{L}/Preferences/com.example.blobfish.plist", f"{L}/Preferences/com.example.blobfish.share.plist"]
    named = [f"{L}/Application Support/Blobfish", f"{L}/Group Containers/TEAM.com.example.blobfish", ".config/blobfish", ".local/share/Blobfish", f"{L}/Application Support/com.example.blobfish.beta"]
    others = [f"{L}/Caches/com.example.blobfishextra", f"{L}/Caches/com.example.other", f"{L}/Application Support/Blobfish Extra", f"{L}/Application Support/com.example.blobfishextra", f"{L}/Group Containers/TEAM.com.example.blobfishextra", ".config/other", ".config/claude", f"{L}/Caches/Google", "Documents/Blobfish"]
    for d in auto + own + named + others:
        put(f"{home}/{d}/a.bin", 5000)
    for f in files:
        put(f"{home}/{f}", 300)
    os.makedirs(f"{home}/{L}/LaunchAgents")
    plistlib.dump({"Label": "helper", "ProgramArguments": [f"{base}/Contents/MacOS/Blobfish"]}, open(f"{home}/{L}/LaunchAgents/blob.plist", "wb"))
    plistlib.dump({"Label": "x", "ProgramArguments": ["/bin/ls"]}, open(f"{home}/{L}/LaunchAgents/com.example.blobfish.fake.plist", "wb"))
    open(f"{home}/.zshrc", "w").write(f"alias b='{base}/Contents/MacOS/Blobfish'\n")
    before = snapshot(root)
    r = call(home, "uninstall", "--list")
    rows = json.loads(r.stdout)
    check("list shows the apps", sorted(x["name"] for x in rows) == ["Blobfish", "Blobfish Extra", "Other Tool"] and all(x["bundle_id"].startswith("com.example.") for x in rows), r.stdout)
    r = call(home, "uninstall", "Blobfish")
    check("no terminal, no uninstall", r.returncode == 1 and snapshot(root) == before, r.stderr)
    r = call(home, "uninstall", "--dry-run", "Blobfish")
    text = r.stdout.replace("~/", "")
    goes = text.split("YOUR DATA THAT STAYS")[0]
    check("dry run changes only the log", r.returncode == 0 and all(snapshot(root)[k] == v for k, v in before.items()), r.stdout)
    check("caches and own data go", all(p.lower() in goes.lower() for p in auto + own + files), goes)
    stays = text.split("YOUR DATA THAT STAYS")[1].split("○")[0]
    check("name matches start unticked", all(p.lower() in stays.lower() for p in named + [f"{L}/LaunchAgents/blob.plist"]), stays)
    check("other apps' files are never listed", not [p for p in others if p + "\n" in text] and "fake.plist" not in text, text)
    check("unknown names are refused", call(home, "uninstall", "--dry-run", "Nope").returncode == 1)
    r = call(home, "uninstall", "--dry-run", "--keep-data", "Blobfish")
    check("keep-data keeps all data", "YOUR DATA THAT GOES" not in r.stdout and "Caches/Blobfish" in r.stdout, r.stdout)
    r = call(home, "uninstall", "--dry-run", "--with-data", "Blobfish")
    stays = r.stdout.split("YOUR DATA THAT STAYS")[1].split("○")[0]
    check("with-data still holds back group containers", "Group Containers" in stays and ".config" not in stays, stays)
    s = Screen(home, "uninstall", "Blobfish")
    s.until("esc cancel")
    s.send("x")
    s.finish()
    check("any other key cancels", os.path.exists(base) and not there(home, ".Trash/Blobfish.app"))
    run = subprocess.Popen([f"{base}/Contents/MacOS/Blobfish"])
    s = Screen(home, "uninstall", "Blobfish")
    s.until("esc cancel")
    check("a running app is announced", "running, it will be quit" in s.last(), s.last())
    s.send("\r")
    code = s.finish(60)
    check("the app is in the Trash", code == 0 and not os.path.exists(base) and os.path.exists(f"{home}/.Trash/Blobfish.app/Contents/Info.plist"), code)
    check("it was quit first", run.poll() is not None)
    if run.poll() is None:
        run.kill()
    check("caches and own data are gone", there(home, *auto, *own, *files) == [], there(home, *auto, *own, *files))
    check("everything else stayed", len(there(home, *named, *others)) == len(named + others) and os.path.exists(f"{home}/Applications/Blobfish Extra.app") and os.path.exists(f"{home}/{L}/LaunchAgents/blob.plist"))
    log = open(f"{home}/{LOGS}/deletions.log").read()
    check("the log names every item", all(f"\ttrash\t" in l or "dry-run" in l for l in log.strip().split("\n")) and all(f"{home}/{p}".lower() in log.lower() for p in auto + own + files), log)
    shutil.rmtree(root)

    root, home = home_of()
    a = app(home, "Zeta", "com.example.zeta")
    b = app(home, "Zeta Beta", "com.example.zeta.beta")
    put(f"{home}/Library/Caches/com.example.zeta/x", 5000)
    put(f"{home}/Library/Application Support/Zeta/x", 5000)
    s = Screen(home, "uninstall", "--permanent", "--with-data", "Zeta")
    s.until("esc cancel")
    check("a second copy keeps the shared files", "its files stay" in s.last(), s.last())
    s.send("\r")
    s.finish(60)
    check("only the bundle went, for good", not os.path.exists(a) and os.path.exists(b) and not there(home, ".Trash/Zeta.app") and len(there(home, "Library/Caches/com.example.zeta/x", "Library/Application Support/Zeta/x")) == 2)
    shutil.rmtree(root)

    root, home = home_of()
    for n, i in (("Safari", "com.apple.Safari"), ("Music", "com.apple.Music"), ("Guard", "com.crowdstrike.falcon.App"), ("Google", "com.example.google"), ("Notes", "com.example.notes"), ("Codex", "com.openai.codex")):
        app(home, n, i)
    for p in ("Caches/Google", "Application Support/Google", "Caches/Notes", "Application Support/Codex", "Containers/com.example.notes", "Mail/com.example.notes"):
        put(f"{home}/Library/{p}/x", 5000)
    put(f"{home}/.codex/sessions/x", 5000)
    os.symlink(f"{home}/Applications/Notes.app", f"{home}/Desktop/Notes.app")
    names = {x["name"] for x in json.loads(call(home, "uninstall", "--list").stdout)}
    check("macOS apps are never listed", names == {"Guard", "Google", "Notes", "Codex"}, names)
    r = call(home, "uninstall", "--dry-run", "Guard")
    check("security agents need their own uninstaller", r.returncode == 1 and "official CrowdStrike" in r.stdout, r.stdout)
    r = call(home, "uninstall", "--dry-run", "--with-data", "Google")
    check("an app called Google can't take all of Google's files", "Caches/Google" not in r.stdout and "Support/Google" not in r.stdout, r.stdout)
    r = call(home, "uninstall", "--dry-run", "Notes")
    check("common names don't match by name", "Caches/Notes" not in r.stdout and "Containers/com.example.notes" in r.stdout and "Mail" not in r.stdout, r.stdout)
    r = call(home, "uninstall", "--dry-run", "--with-data", "Codex")
    check("Codex chats stay", "Support/Codex" not in r.stdout and ".codex" not in r.stdout, r.stdout)
    r = call(home, "uninstall", "--dry-run", "--", "o")
    check("part of a name can match several apps", "Google" in r.stdout and "Notes" in r.stdout and "Codex" in r.stdout, r.stdout)
    s = Screen(home, "uninstall")
    s.until("path ")
    check("nothing starts ticked in the picker", "●" not in s.last(), s.last())
    s.send("a")
    s.send("s")
    s.send("s")
    s.send("q")
    s.finish()
    check("leaving the picker removes nothing", len(os.listdir(f"{home}/Applications")) == 6)
    s = Screen(home, "uninstall", "Notes")
    s.until("esc cancel")
    s.send("d")
    s.until("path ")
    s.send(" \r")
    s.until("esc cancel")
    check("the data list changes the plan", "YOUR DATA THAT STAYS" in s.last() and "YOUR DATA THAT GOES" not in s.last(), s.last())
    s.send("\x1b")
    s.finish()
    shutil.rmtree(root)

    root, home = home_of()
    app(home, "Linked", "com.example.linked", where="work/build")
    os.makedirs(f"{home}/Applications")
    os.symlink(f"{home}/work/build/Linked.app", f"{home}/Applications/Linked.app")
    os.symlink(f"{home}/nowhere/Gone.app", f"{home}/Applications/Gone.app")
    put(f"{home}/Library/Caches/com.example.linked/x", 5000)
    names = [x["name"] for x in json.loads(call(home, "uninstall", "--list").stdout)]
    check("linked apps are listed, broken links aren't", names == ["Linked"], names)
    s = Screen(home, "uninstall", "Linked")
    s.until("esc cancel")
    s.send("\r")
    s.finish(60)
    check("only the link goes, the app and its files stay", not os.path.lexists(f"{home}/Applications/Linked.app") and len(there(home, "work/build/Linked.app/Contents/Info.plist", "Library/Caches/com.example.linked/x")) == 2, s.last())
    shutil.rmtree(root)


def analyzes():
    root, home = home_of()
    put(f"{home}/Movies/a.mov", 3_000_000)
    put(f"{home}/Movies/b.mov", 1_500_000)
    put(f"{home}/Movies/in/c.mov", 1_200_000)
    put(f"{home}/Movies/n.txt", 10)
    put(f"{home}/Work/node_modules/x.js", 2_000_000)
    os.symlink(f"{home}/Movies", f"{home}/Work/link")
    before = snapshot(root)
    r = call(home, "analyze", f"{home}/Movies", "--json")
    d = json.loads(r.stdout)
    check("analyze lists by size", [e["name"] for e in d["entries"]] == ["a.mov", "b.mov", "in", "n.txt"] and d["total_files"] == 4 and d["scan_status"] == "complete", d)
    check("the total adds up", d["total_size"] == sum(e["size"] for e in d["entries"]))
    check("large files are ranked", [e["name"] for e in d["large_files"]] == ["a.mov", "b.mov", "c.mov"], d["large_files"])
    d = json.loads(call(home, "analyze", f"{home}/Work", "--json").stdout)
    check("leftovers are marked, links aren't followed", d["entries"][0].get("cleanable") and d["entries"][1]["name"] == "link \u2192", d)
    r = call(home, "analyze", f"{home}/Movies", f"{home}/nope", "--json")
    two = [json.loads(l) for l in r.stdout.strip().split("\n")]
    check("one bad folder doesn't stop the others", r.returncode == 1 and two[0]["total_files"] == 4 and "error" in two[1], r.stdout)
    check("analyze only reads", snapshot(root) == before)
    s = Screen(home, "analyze", f"{home}/Movies")
    s.until("path ")
    s.send("\x7f")
    s.until("esc cancel")
    s.send("y")
    s.until("path ")
    check("only enter moves things", snapshot(root) == before)
    s.send(" \x1b[B \x7f")
    s.until("esc cancel")
    s.send("\r")
    s.until("to the Trash")
    s.send("q")
    s.finish()
    check("ticked files are in the Trash", sorted(os.listdir(f"{home}/.Trash")) == ["a.mov", "b.mov"] and sorted(os.listdir(f"{home}/Movies")) == ["in", "n.txt"])
    s = Screen(home, "analyze", home)
    s.until("path ")
    s.send("/movies\r")
    time.sleep(0.3)
    s.send("\x7f")
    s.until("is protected")
    s.send("q")
    s.finish()
    check("standard folders are protected", os.path.exists(f"{home}/Movies/in/c.mov"))
    shutil.rmtree(root)


def saved_counts():
    root, home = home_of()
    work = f"{home}/Work"
    saved = f"{home}/{LOGS}/counts"

    def look(path=work):
        d = json.loads(call(home, "analyze", path, "--json").stdout)
        return {e["name"]: e["size"] for e in d["entries"]} | {"": d["total_size"], "files": d["total_files"]}

    def grow(path, size):
        with open(path, "ab") as f:
            f.write(os.urandom(size))

    put(f"{work}/a/deep/x.bin", 8_192_000)
    put(f"{work}/b/y.bin", 4_096_000)
    put(f"{work}/tiny/in/z.bin", 4096)
    put(f"{work}/top.bin", 4096)
    one = look()
    files = os.listdir(saved)
    check("a count is saved", len(files) == 1 and files[0].startswith("folder-"), files)
    check("a second look gives the same numbers", look() == one)
    grow(f"{work}/a/deep/x.bin", 4_096_000)
    grow(f"{work}/top.bin", 4096)
    two = look()
    check("an unchanged folder is reused, the open one is read again", two["a"] == one["a"] and two["top.bin"] == 8192 and two[""] == one[""] + 4096, (one, two))
    put(f"{work}/a/new.bin", 4096)
    put(f"{work}/fresh/f.bin", 4096)
    three = look()
    check("new files and folders are counted", three["a"] == one["a"] + 4096 and three["fresh"] == 4096 and three["files"] == one["files"] + 2, three)
    s = Screen(home, "analyze", work)
    s.until("path ")
    s.send("r")
    time.sleep(0.8)
    s.send("q")
    s.finish()
    four = look()
    check("r counts everything again", four["a"] == one["a"] + 4096 + 4_096_000, four)
    s = Screen(home, "analyze", work)
    s.until("path ")
    s.send("/tiny\r")
    time.sleep(0.3)
    s.send("\r")
    check("a small folder still opens", s.until("in/"), s.last())
    s.send("q")
    s.finish()
    s = Screen(home, "analyze", f"{work}/a")
    s.until("path ")
    s.send("/deep\r")
    time.sleep(0.3)
    s.send("\x7f")
    s.until("esc cancel")
    s.send("\r")
    s.until("to the Trash")
    s.send("q")
    s.finish()
    five = look()
    check("what went to the Trash is gone from the count", five["a"] == 4096 and not os.path.exists(f"{work}/a/deep"), five)
    grow(f"{work}/b/y.bin", 4_096_000)
    check("the old size is reused", look()["b"] == 4_096_000)
    for name in os.listdir(saved):
        with open(f"{saved}/{name}", "r+b") as f:
            raw = bytearray(f.read())
            for k in range(int.from_bytes(raw[8:12], "little")):
                at = 32 + k * 64 + 48
                raw[at:at + 4] = (int(time.time()) - 8 * 86400).to_bytes(4, "little")
            f.seek(0)
            f.write(raw)
    check("a count older than a week isn't used", look()["b"] == 8_192_000)
    for junk in (b"", b"junk", os.urandom(5000)):
        for name in os.listdir(saved):
            with open(f"{saved}/{name}", "wb") as f:
                f.write(junk)
        check("a damaged file is ignored", look() == look() and look()["b"] == 8_192_000)
    small = f"{home}/Small"
    put(f"{small}/a/b.txt", 10)
    before = sorted(os.listdir(saved))
    look(small)
    check("small folders aren't saved", sorted(os.listdir(saved)) == before)
    shutil.rmtree(root)


def saved_overview():
    root, home = home_of()

    def look():
        r = call(home, "analyze", "--json")
        return {e["name"]: e["size"] for e in json.loads(r.stdout)["entries"]}

    put(f"{home}/Library/Caches/com.example.big/x.bin", 20_480_000)
    put(f"{home}/Work/y.bin", 20_480_000)
    os.utime(f"{home}/Library/Caches/com.example.big/x.bin", (1, 1))
    one = look()
    put(f"{home}/Work/z.bin", 8_192_000)
    two = look()
    check("the overview opens with saved sizes", two["home"] == one["home"], (one, two))
    s = Screen(home, "analyze")
    s.until("path ")
    for _ in range(9):
        if re.search(r"➤[^\n]*\bhome\b", s.last()):
            break
        s.send("\x1b[B")
        time.sleep(0.2)
    s.send("\r")
    check("opening a changed folder reads it again", s.until("Work/") and "28.7MB" in s.last(), s.last())
    s.send("q")
    s.finish()
    r = call(home, "clean", "--dry-run")
    check("a preview keeps the saved sizes", r.returncode == 0 and look()["home"] == one["home"])
    s = Screen(home, "clean")
    s.until("enter")
    s.send("\r")
    s.until("esc cancel", 5)
    s.send("\r")
    s.finish()
    three = look()
    check("cleaning makes the next overview count again", not os.path.exists(f"{home}/Library/Caches/com.example.big/x.bin") and three["home"] == one["home"] + 8_192_000 and three["user library"] < one["user library"], (one, three, s.last()))
    r = call(home, "remove", "--dry-run")
    check("remove takes the saved counts too", "saved counts" in r.stdout, r.stdout)
    shutil.rmtree(root)


def statuses():
    root, home = home_of()
    r = call(home, "status", "--json")
    d = json.loads(r.stdout)
    check("status prints one snapshot", 0 <= d["health_score"] <= 100 and d["memory"]["total"] > 0 and d["disks"][0]["mount"] == "/" and len(d["network"]) > 0 and len(d["top_processes"]) > 0, r.stdout[:500])
    ram = int(subprocess.run(["/usr/sbin/sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
    check("memory matches macOS", d["memory"]["total"] == ram)
    p = subprocess.Popen([BIN, "status", "--watch", "--interval", "300ms"], stdout=subprocess.PIPE, text=True, env={"HOME": home, "PATH": "/usr/bin:/bin"})
    lines = [json.loads(p.stdout.readline()) for _ in range(3)]
    p.kill()
    check("watch prints a line per reading", len({l["collected_at"] for l in lines}) == 3, [l["collected_at"] for l in lines])
    check("bad options are refused", all(call(home, "status", *x).returncode == 2 for x in (["--interval", "soon"], ["--proc-cpu-threshold", "x"], ["--nope"])))
    s = Screen(home, "status")
    s.until("NETWORK")
    s.send("c")
    time.sleep(0.4)
    start = time.time()
    s.send("q")
    s.finish()
    check("q leaves at once", time.time() - start < 3, time.time() - start)
    check("the core setting is kept", "cpu_cores=4" in open(f"{home}/.config/hemorrhage/status_prefs").read())
    shutil.rmtree(root)


def menus():
    root, home = home_of()
    s = Screen(home)
    s.until("installer")
    check("the menu lists six commands", all(f"{i + 1}. {n}" in s.last() for i, n in enumerate(("clean", "uninstall", "analyze", "status", "purge", "installer"))), s.last())
    s.send("\x1b[A")
    s.until("\u27a4 6. installer", 3)
    check("up from the first goes to the last", "\u27a4 6. installer" in s.last(), s.last())
    s.send("6")
    s.until("enter menu")
    check("a number opens a command", "INSTALLER" in s.all)
    s.finish()
    s = Screen(home)
    s.until("installer")
    s.send("4")
    check("status opens from the menu", s.until("NETWORK"))
    s.send("q")
    check("and q goes back to it", s.until("how your Mac is doing", 5))
    s.send("q")
    s.finish()
    for rows, cols in ((8, 40), (5, 30), (13, 60), (24, 80)):
        s = Screen(home, rows=rows, cols=cols)
        s.until("q quit")
        lowest = max(int(n) for n in re.findall(r"\x1b\[(\d+);\d+H", s.all))
        check(f"the menu fits {cols}x{rows}", lowest <= rows and "clean" in s.last(), (lowest, s.last()))
        s.send("q")
        s.finish()
    put(f"{home}/bin/edit", 1)
    open(f"{home}/bin/edit", "w").write("#!/bin/sh\nread -r word\necho \"$word\" > \"$1\"\n")
    os.chmod(f"{home}/bin/edit", 0o755)
    s = With(home, "purge", "--paths", env={"EDITOR": f"{home}/bin/edit"})
    time.sleep(0.5)
    s.send("~/Desktop\r")
    s.until("PURGE FOLDERS")
    s.finish()
    check("purge --paths opens the editor and shows the result", "~/Desktop" in s.all and open(f"{home}/.config/hemorrhage/purge_paths").read() == "~/Desktop\n", s.all)
    shutil.rmtree(root)


OPEN_FILES = "/usr/bin/env LC_ALL=en_US.UTF-8 /usr/sbin/lsof -nP -F punDi"
SUDO = """#!/bin/bash
on="$HOME/.unlocked"
case "$1" in
-k) unlink "$on" 2>/dev/null; echo end >> "$HOME/sudo.log"; exit 0 ;;
-v) printf 'password: '; IFS= read -r word; [ "$word" = good ] || exit 1; : > "$on"; exit 0 ;;
-n) shift; [ -f "$on" ] || exit 1; [ "$1" = -v ] && { echo awake >> "$HOME/awake.log"; exit 0; } ;;
*) exit 1 ;;
esac
line="$*"; echo "${line//$'\\n'/ }" >> "$HOME/sudo.log"
case "$1" in
/bin/mv) up="$(dirname "$3")"; chmod u+w "$up"; "$@"; code=$?; chmod 555 "$up"; exit $code ;;
/usr/bin/find) if [ "$3" = -d ]; then args=("$@"); for i in "${!args[@]}"; do [ "${args[$i]}" = /usr/sbin/chown ] && args[$i]="$HOME/bin/chown"; done; exec "${args[@]}"; fi
if [ "$4" = -delete ]; then up="$(dirname "$3")"; was="$(stat -f %Lp "$up")"; chmod u+w "$up"; "$@"; code=$?; chmod "$was" "$up"; exit $code; fi ;;
esac
exec "$@"
"""


def locked_home():
    root, home = home_of()
    open(f"{home}/bin/sudo", "w").write(SUDO)
    os.chmod(f"{home}/bin/sudo", 0o755)
    os.makedirs(f"{home}/disk", exist_ok=True)
    open(f"{home}/disk/.hemorrhage-test", "w").close()
    return root, home


def macos_files():
    import plistlib
    root, home = locked_home()
    d = f"{home}/disk"
    L, V = f"{d}/Library", f"{d}/private/var"
    goes = [f"{L}/Caches/a/old.cache", f"{L}/Logs/DiagnosticReports/x.ips", f"{V}/log/sys.log", f"{V}/log/one/two/x.gz", f"{V}/db/diagnostics/Persist/1.tracev3", f"{V}/db/powerlog/Library/PerfPowerTelemetry/X/old.gz", f"{V}/log/open/shared.log", f"{L}/Developer/Xcode/DocumentationCache/DeveloperDocumentation1.index"]
    stays = [f"{L}/Caches/a/new.cache", f"{L}/Caches/a/old.txt", f"{L}/Logs/DiagnosticReports/in/x.ips", f"{V}/log/one/two/three/x.log", f"{V}/log/com.apple.thing.log", f"{V}/log/keep.log", f"{V}/log/new.log", f"{V}/db/diagnostics.db", f"{V}/db/other/x.log", f"{V}/db/powerlog/Library/PerfPowerTelemetry/X/Current.db", f"{L}/Developer/Xcode/DocumentationCache/DeveloperDocumentation2.index", f"{root}/outside.log"]
    old = time.time() - 20 * 86400
    for p in goes + stays:
        put(p, 20_000)
        if "new" not in p:
            os.utime(p, (old, old))
    os.utime(stays[10], (old + 86400, old + 86400))
    os.symlink(f"{root}/outside.log", f"{V}/log/link.log")
    os.chmod(f"{V}/log/open", 0o775)
    for name, program in (("com.gone.tool", "/Library/Gone/tool"), ("com.tailscale.x", "/Library/Gone/t"), ("com.example.app.helper", "/Library/Gone/h"), ("com.live.tool", "/Library/Live/tool"), ("com.brewed.tool", "/opt/homebrew/bin/nope")):
        os.makedirs(f"{L}/LaunchDaemons", exist_ok=True)
        plistlib.dump({"Label": name, "ProgramArguments": [program]}, open(f"{L}/LaunchDaemons/{name}.plist", "wb"))
    put(f"{L}/Live/tool", 10)
    for n in ("com.lost.helper", "com.apple.helper", "com.example.other", "com.lost.data.json"):
        put(f"{L}/PrivilegedHelperTools/{n}", 9000)
    app(home, "Example", "com.example.app")
    goes += [f"{L}/LaunchDaemons/com.gone.tool.plist", f"{L}/PrivilegedHelperTools/com.lost.helper"]
    stays += [f"{L}/LaunchDaemons/{n}.plist" for n in ("com.tailscale.x", "com.example.app.helper", "com.live.tool", "com.brewed.tool")] + [f"{L}/PrivilegedHelperTools/{n}" for n in ("com.apple.helper", "com.example.other", "com.lost.data.json")]
    os.makedirs(f"{home}/.config/hemorrhage")
    open(f"{home}/.config/hemorrhage/whitelist", "w").write("/private/var/log/keep.log\n")
    put(f"{home}/Library/Caches/Spotty/a", 50_000)
    put(f"{home}/.npm/_cacache/a", 50_000)
    before = snapshot(root)
    r = call(home, "clean", "--dry-run", "--all")
    check("without a password a plain list has no macOS files", "/private/var" not in r.stdout and "Orphaned" not in r.stdout, r.stdout)
    s = Screen(home, "clean")
    s.until("space skip")
    check("clean asks for the password first", "needs your password" in s.last(), s.last())
    s.send(" ")
    check("space skips the macOS part", s.until("path ") and "System" not in s.last(), s.last())
    s.send("q")
    s.finish()
    s = Screen(home, "clean")
    s.until("space skip")
    s.send("\x1b")
    s.finish()
    check("esc cancels", snapshot(root) == before)
    s = Screen(home, "clean")
    s.until("space skip")
    s.send("\r")
    s.until("password: ")
    s.send("bad\r")
    check("a wrong password goes on without the macOS part", s.until("path ") and "System" not in s.last(), s.last())
    s.send("q")
    s.finish()
    s = Screen(home, "clean")
    s.until("space skip")
    s.send("\r")
    s.until("password: ")
    s.send("good\r")
    s.until("path ")
    check("the macOS files are listed", all(x in s.last() for x in ("System logs", "System caches", "Orphaned service", "Power logs", "Old Xcode documentation")), s.last())
    check("looking changes nothing", all(os.path.lexists(p) for p in goes + stays))
    os.utime(f"{V}/log/sys.log")
    s.send("\r")
    s.until("esc cancel")
    s.send("\r")
    code = s.finish(60)
    left = [p for p in goes if os.path.lexists(p)]
    check("old macOS files are gone, one that changed stays", left == [f"{V}/log/sys.log"], (left, s.all[-3000:]))
    check("everything else stayed", [p for p in stays if not os.path.lexists(p)] == [], [p for p in stays if not os.path.lexists(p)])
    log = open(f"{home}/sudo.log").read()
    check("nothing in a shared folder is removed with the password", not [x for x in log.split("\n") if x.startswith("/bin/rm") and "shared.log" in x], log)
    check("only Apple's own tools ran with the password", {x.split(" ")[0] for x in log.strip().split("\n") if x != OPEN_FILES} <= {"/usr/sbin/lsof", "/usr/bin/true", "/usr/bin/find", "/usr/bin/stat", "/usr/bin/du", "/bin/rm", "/bin/test", "end"}, log)
    check("the password is forgotten at the end", not os.path.exists(f"{home}/.unlocked"))
    shutil.rmtree(root)

    root, home = locked_home()
    a = app(home, "Locked", "com.example.locked")
    b = app(home, "Second", "com.example.second")
    os.makedirs(f"{home}/disk/Library")
    put(f"{home}/disk/shared", 5000)
    os.link(f"{home}/disk/shared", f"{a}/Contents/shared")
    open(f"{home}/bin/chown", "w").write('#!/bin/sh\nfor x in "$@"; do echo "$x" >> "$HOME/chown.log"; done\n')
    os.chmod(f"{home}/bin/chown", 0o755)
    os.chmod(f"{home}/Applications", 0o555)
    s = Screen(home, "uninstall", "Locked")
    s.until("space skip")
    check("uninstall asks for the password first", "looking for apps" not in s.all)
    s.send(" ")
    s.until("Locked")
    s.until("esc cancel")
    s.send("\r")
    s.until("needs your password")
    s.send("\x1b")
    s.finish()
    check("uninstall asks, and esc removes nothing", os.path.exists(a))
    for name, more in (("Locked", ()), ("Second", ("--permanent",))):
        s = Screen(home, "uninstall", *more, name)
        s.until("space skip")
        s.send("\r")
        s.until("password: ")
        s.send("good\r")
        s.until(name)
        s.until("esc cancel")
        s.send("\r")
        s.finish(60)
        check(f"and it asked only once: {name}", s.all.count("password: ") == 1)
        check(f"an admin's app goes with the password: {name}", not os.path.exists(f"{home}/Applications/{name}.app") and os.path.exists(f"{home}/.Trash/{name}.app") == (not more), s.all[-1500:])
    owned = open(f"{home}/chown.log").read()
    check("a file that is also linked elsewhere never changes owner", "Locked.app/Contents/Info.plist" in owned and "Contents/shared" not in owned, owned)
    check("the moving folder is gone", not os.path.exists(f"{home}/disk/Library/HemorrhageStaging"))
    os.chmod(f"{home}/Applications", 0o755)
    shutil.rmtree(root)


def repeats():
    root, home = home_of()
    put(f"{home}/Library/Caches/Spotty/a", 300_000)
    put(f"{home}/.npm/_cacache/a", 400_000)
    put(f"{home}/Library/Logs/Thing/a.log", 200_000)
    put(f"{home}/Library/Caches/Locked/in/a", 300_000)
    os.chmod(f"{home}/Library/Caches/Locked", 0o555)
    put(f"{home}/bin/lib/corepack/dist/pnpm.js", 1)
    open(f"{home}/bin/lib/corepack/dist/pnpm.js", "w").write('#!/bin/sh\nmkdir -p "$HOME/.cache/node/corepack/v1/pnpm"; echo x > "$HOME/ran"\n')
    os.chmod(f"{home}/bin/lib/corepack/dist/pnpm.js", 0o755)
    os.symlink("lib/corepack/dist/pnpm.js", f"{home}/bin/pnpm")
    open(f"{home}/bin/uv", "w").write('#!/bin/sh\n[ "$1 $2" = "cache dir" ] && echo "$HOME/.cache/uv"; echo "$*" >> "$HOME/uv.log"; exit 0\n')
    os.chmod(f"{home}/bin/uv", 0o755)
    put(f"{home}/.cache/uv/a", 100_000)
    env = {"PATH": f"{home}/bin:/usr/bin:/bin"}
    before = snapshot(root)
    names = lambda *a: [(x["what"], x["path"], x["bytes"]) for x in json.loads(call(home, "clean", "--json", *a, env=env).stdout)["items"]]
    one, two = names(), names()
    now = snapshot(root)
    now.pop("home/uv.log", None)
    check("looking twice gives the same list", one == two and len(one) >= 3, (one, two))
    check("looking creates nothing, and never starts a Corepack download", now == before and not os.path.exists(f"{home}/ran"), set(now) ^ set(before))
    check("a folder you can't delete isn't offered", not [x for x in one if "Locked" in x[1]], one)
    s = With(home, "clean", env=env)
    s.until("path ")
    s.send("\r")
    s.until("esc cancel")
    s.send("\r")
    code = s.finish(40)
    check("cleaning everything reports complete", code == 0 and "CLEAN COMPLETE" in s.all, s.all[-1500:])
    check("then there is nothing left to clean", names() == [], names())
    s = With(home, "clean", env=env)
    s.finish(20)
    check("a second clean says so", "nothing to remove" in s.all, s.all[-900:])
    put(f"{home}/.npm/_cacache/b", 300_000)
    r = call(home, "clean", "--dry-run", env=env)
    check("a cache that an app rebuilt rests for a day, and it says so", names() == [] and "1 place filled up again" in r.stdout, r.stdout)
    check("--all shows it", [x[1] for x in names("--all") if "_cacache" in x[1]] != [], names("--all"))
    put(f"{home}/Library/Caches/Fresh/a", 300_000)
    check("new caches are offered at once", [x[1].split("/")[-1] for x in names()] == ["Fresh"], names())
    path = f"{home}/{LOGS}/cleaned"
    text = open(path).read().split("\n")
    open(path, "w").write("\n".join("\t".join([str(int(x.split("\t")[0]) - 90000)] + x.split("\t")[1:]) if x else x for x in text))
    left = [x[1] for x in names()]
    check("after a day it is offered again, helper programs wait a week", any("_cacache" in x for x in left) and not any(x.endswith(".cache/uv") for x in left), left)
    os.chmod(f"{home}/Library/Caches/Locked", 0o755)
    shutil.rmtree(root)


def late_starts():
    root, home = home_of()
    subprocess.run(["/usr/bin/cc", "-x", "c", "-", "-o", f"{home}/bin/com.zqtest.paint"], input="#include <unistd.h>\nint main(void) { sleep(40); return 0; }\n", text=True, check=True)
    for n in ("gopls", "com.zqtest.early"):
        shutil.copy(f"{home}/bin/com.zqtest.paint", f"{home}/bin/{n}")
    scripts = {
        "uv": 'case "$1 $2" in "cache dir") echo "$HOME/.cache/uv" ;; "cache prune") echo pruned >> "$HOME/said" ;; esac',
        "go": 'case "$1 $2" in "env GOMODCACHE") echo "$HOME/go/pkg/mod" ;; "env GOCACHE") echo "$HOME/gocache" ;; "clean -modcache") echo modules >> "$HOME/said" ;; "clean -cache") echo built >> "$HOME/said"; ("$HOME/bin/com.zqtest.paint" > /dev/null 2>&1 &); sleep 3 ;; esac',
    }
    for n, text in scripts.items():
        put(f"{home}/tools/{n}", 1)
        open(f"{home}/tools/{n}", "w").write(f"#!/bin/bash\n{text}\n")
        os.chmod(f"{home}/tools/{n}", 0o755)
    put(f"{home}/.cache/uv/a", 9_000_000)
    put(f"{home}/go/pkg/mod/a", 8_000_000)
    put(f"{home}/gocache/a", 7_000_000)
    for n in ("com.zqtest.paint", "com.zqtest.early", "com.zqtest.other"):
        put(f"{home}/Library/Caches/{n}/a", 300_000)
    s = With(home, "clean", env={"PATH": f"{home}/tools:/usr/bin:/bin"})
    s.until("space skip", 4)
    s.send(" ")
    check("the list is up", s.until("path ") and "Go module" in s.last(), s.last())
    apps = [subprocess.Popen([f"{home}/bin/{n}"]) for n in ("gopls", "com.zqtest.early")]
    time.sleep(0.3)
    s.send("\r")
    s.until("esc cancel")
    s.send("\r")
    s.finish(60)
    said = open(f"{home}/said").read().split() if os.path.exists(f"{home}/said") else []
    check("a command doesn't run when its program started after the list came up", "built" in said and "modules" not in said, (said, s.last()))
    check("a cache stays when its app started after the list came up", os.path.exists(f"{home}/Library/Caches/com.zqtest.early/a"))
    check("a cache stays when its app starts in the middle of the clean", os.path.exists(f"{home}/Library/Caches/com.zqtest.paint/a"), s.last())
    check("the others still go", not os.path.exists(f"{home}/Library/Caches/com.zqtest.other/a"), open(f"{home}/{LOGS}/operations.log").read())
    for a in apps:
        a.kill()
        a.wait()
    subprocess.run(["/usr/bin/pkill", "-f", f"{home}/bin/com.zqtest.paint"])
    shutil.rmtree(root)


def helpers_of(home):
    return subprocess.run(["/usr/bin/pgrep", "-f", f"{home}/bin/sudo"], capture_output=True, text=True).stdout.split()


def one_password():
    root, home = locked_home()
    d = f"{home}/disk"
    old = time.time() - 20 * 86400
    p = f"{d}/private/var/log/sys.log"
    put(p, 20_000)
    os.utime(p, (old, old))
    put(f"{home}/Library/Caches/Spotty/a", 50_000)
    before = snapshot(root)

    def unlock(*args):
        s = Screen(home, "clean", *args)
        s.until("space skip")
        first = "SCANNING" not in s.all
        s.send("\r")
        s.until("password: ")
        s.send("good\r")
        return s, first
    s, first = unlock("--dry-run")
    check("a preview asks for the password before it scans", first, s.last())
    check("and then lists the macOS files", s.until("path ") and "System" in s.last(), s.last())
    time.sleep(2.5)
    awake = open(f"{home}/awake.log").read().count("awake") if os.path.exists(f"{home}/awake.log") else 0
    check("the password stays valid while the list is open", awake >= 1, awake)
    check("one helper does that", len(helpers_of(home)) >= 1)
    s.send("q")
    s.finish()
    time.sleep(0.3)
    check("nothing is left running, and it is locked again", helpers_of(home) == [] and not os.path.exists(f"{home}/.unlocked"), helpers_of(home))
    check("a preview deletes nothing", os.path.exists(p) and os.path.exists(f"{home}/Library/Caches/Spotty/a"))
    s, _ = unlock()
    s.until("path ")
    os.kill(s.pid, signal.SIGKILL)
    s.finish(3)
    time.sleep(1.5)
    check("a crash leaves no helper behind", helpers_of(home) == [], helpers_of(home))
    os.unlink(f"{home}/.unlocked")
    s = Screen(home, "clean")
    s.until("space skip")
    s.send(" q")
    s.finish()
    check("q while it checks what is in use stops it", "nothing was deleted" in s.all and os.path.exists(p), s.last())
    shutil.rmtree(root)


def from_the_menu():
    root, home = locked_home()
    p = f"{home}/disk/private/var/log/sys.log"
    put(p, 20_000)
    old = time.time() - 20 * 86400
    os.utime(p, (old, old))
    put(f"{home}/Library/Caches/Spotty/a", 50_000)
    s = Screen(home)
    s.until("space skip")
    check("the first thing it does is ask for the password", "installer" not in s.all and "esc quit" in s.last(), s.last())
    s.send("\r")
    s.until("password: ")
    s.send("good\r")
    check("then the menu opens", s.until("6. installer"), s.last())
    for turn in ("first", "second"):
        s.send("1")
        check(f"clean has the macOS files, {turn} time", s.until("path ") and "System" in s.last(), s.last())
        s.send("q")
        s.until("6. installer")
    check("and never asked again", s.all.count("password: ") == 1 and s.all.count("space skip") <= 1, s.all.count("password: "))
    check("it stays unlocked while the menu is open", os.path.exists(f"{home}/.unlocked"))
    s.send("q")
    s.finish()
    time.sleep(0.3)
    check("quitting locks it and leaves nothing running", helpers_of(home) == [] and not os.path.exists(f"{home}/.unlocked"), helpers_of(home))
    s = Screen(home)
    s.until("space skip")
    s.send(" ")
    s.until("6. installer")
    s.send("1")
    check("after skipping, clean goes on without asking", s.until("path ") and "System" not in s.last() and "password: " not in s.all, s.last())
    s.send("q")
    s.until("6. installer")
    s.send("q")
    s.finish()
    s = Screen(home)
    s.until("space skip")
    s.send("\x1b")
    check("esc quits", s.finish(5) == 0 and "installer" not in s.all and os.path.exists(p))
    for job in ("status", "purge"):
        s = Screen(home, job)
        s.read(0.6)
        check(f"{job} doesn't ask, it never needs it", "space skip" not in s.all and "password" not in s.all, s.last())
        if job == "status":
            s.send("q")
        s.finish(5)
    shutil.rmtree(root)


def second_thoughts():
    root, home = home_of()
    for n in ("com.zqtest.one", "com.zqtest.two"):
        put(f"{home}/Library/Caches/{n}/a", 60_000)
    rules = f"{home}/.config/hemorrhage/whitelist"
    os.makedirs(os.path.dirname(rules))

    def to_the_question():
        s = Screen(home, "clean")
        s.until("path ")
        s.send("\r")
        s.until("esc cancel")
        return s
    s = to_the_question()
    os.symlink("/nowhere/at/all", rules)
    s.send("\r")
    code = s.finish(60)
    check("settings that can't be read any more stop the clean", code == 1 and "nothing was touched" in s.all and os.path.exists(f"{home}/Library/Caches/com.zqtest.one/a"), s.last())
    os.unlink(rules)
    s = to_the_question()
    open(rules, "w").write("~/Library/Caches/com.zqtest.one\n")
    s.send("\r")
    s.finish(60)
    check("a keep line added while the list is up counts", os.path.exists(f"{home}/Library/Caches/com.zqtest.one/a"), s.last())
    check("and the rest still goes", not os.path.exists(f"{home}/Library/Caches/com.zqtest.two/a"), s.last())
    put(f"{home}/Library/Caches/com.zqtest.two/b", 60_000)
    os.makedirs(f"{home}/Library/Logs")
    os.chmod(f"{home}/Library/Caches", 0o555)
    os.chmod(f"{home}/Library/Logs", 0o555)
    r = subprocess.run([BIN, "clean", "--dry-run", "--all"], text=True, capture_output=True, stdin=subprocess.DEVNULL, env={"HOME": home, "PATH": "/usr/bin:/bin"})
    check("a preview works in a window without access", r.returncode == 0, r.stdout + r.stderr)
    s = Screen(home, "clean")
    code = s.finish(60)
    check("a clean in a window without access stops", code == 1 and "isn't allowed" in s.all and os.path.exists(f"{home}/Library/Caches/com.zqtest.two/b"), s.last())
    os.chmod(f"{home}/Library/Caches", 0o755)
    os.chmod(f"{home}/Library/Logs", 0o755)
    shutil.rmtree(root)


def purged_folders():
    root, home = home_of()
    for n in ("one", "two"):
        put(f"{home}/Dropbox/{n}/package.json", 10)
    put(f"{home}/Dropbox/one/node_modules/a/x", 3_000_000)
    put(f"{home}/Dropbox/one/package-lock.json", 10)
    put(f"{home}/Dropbox/one/node_modules/.package-lock.json", 10)
    for p in ("node_modules/a/x", "node_modules/.package-lock.json", "package-lock.json", "node_modules/a", "node_modules", "package.json"):
        os.utime(f"{home}/Dropbox/one/{p}", (time.time() - 40 * 86400,) * 2)
    put(f"{home}/Library/Caches/com.zqtest.one/a", 60_000)
    agent = f"{home}/Library/LaunchAgents/com.zqtest.job.plist"
    put(agent, 10)

    def offered():
        return [i["path"] for i in json.loads(call(home, "purge", "--json", "--all", f"{home}/Dropbox").stdout)["items"]]
    check("purge offers the folder", offered() == [f"{home}/Dropbox/one/node_modules"], offered())
    check("other letter case still gives the folder's own name", [i["path"] for i in json.loads(call(home, "purge", "--json", "--all", f"{home}/DROPBOX").stdout)["items"]] == [f"{home}/Dropbox/one/node_modules"])
    talk = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)", f"{home}/Dropbox/日本日本日本日本/server.js"])
    time.sleep(0.3)
    check("odd letters in a running program don't stop it", offered() == [f"{home}/Dropbox/one/node_modules"], offered())
    talk.kill()
    talk.wait()
    held = open(f"{home}/Dropbox/one/node_modules/a/x")
    reader = subprocess.Popen(["/bin/sleep", "60"], stdin=held, cwd="/")
    time.sleep(0.3)
    check("an open file keeps the folder, whatever case it was given in", json.loads(call(home, "purge", "--json", "--all", f"{home}/DROPBOX").stdout)["items"] == [])
    reader.kill()
    reader.wait()
    held.close()
    os.chmod(agent, 0)
    check("a login item that can't be read keeps every project folder", offered() == [], offered())
    os.chmod(agent, 0o644)
    s = Screen(home, "purge", f"{home}/Dropbox")
    s.until("path ")
    s.send("\r")
    s.until("esc cancel")
    s.send("\r")
    s.until("enter menu")
    check("purge cleans the folder it was given", not os.path.exists(f"{home}/Dropbox/one/node_modules/a/x"), s.last())
    put(f"{home}/Dropbox/two/.next/cache/a/x", 3_000_000)
    s.send("\r")
    s.until("installer")
    s.send("1")
    check("clean after purge starts from its own folders", s.until("path ") and "User app cache" in s.last() and "Next.js" not in s.last(), s.last())
    s.send("q")
    time.sleep(0.3)
    s.send("q")
    s.finish()
    check("and leaves the purge folder alone", os.path.exists(f"{home}/Dropbox/two/.next/cache/a/x"))
    shutil.rmtree(root)


def stopping():
    root, home = locked_home()
    d = f"{home}/disk"
    text = open(f"{home}/bin/sudo").read().replace('case "$1" in\n/bin/mv)', 'case "$*" in */bin/rm*|*-delete*) sleep 1.5 ;; esac\ncase "$1" in\n/bin/mv)')
    assert "sleep 1.5" in text
    open(f"{home}/bin/sudo", "w").write(text)
    files = [f"{d}/Library/Caches/a/old.cache", f"{d}/Library/Logs/DiagnosticReports/x.ips", f"{d}/private/var/log/sys.log", f"{d}/private/var/db/diagnostics/Persist/1.tracev3"]
    old = time.time() - 20 * 86400
    for p in files:
        put(p, 20_000)
        os.utime(p, (old, old))
    s = Screen(home, "clean")
    s.until("space skip")
    s.send("\r")
    s.until("password: ")
    s.send("good\r")
    s.until("path ")
    s.send("\r")
    s.until("esc cancel")
    s.send("\r")
    s.until("removing macOS files")
    time.sleep(0.7)
    s.send("q")
    s.finish(60)
    left = [p for p in files if os.path.exists(p)]
    check("q stops the macOS part after the step it is on", len(left) >= 2, (left, s.last()))
    check("and says so", "stopped" in s.all, s.last())
    os.unlink(f"{d}/.hemorrhage-test")
    s = Screen(home, "clean")
    s.until("nothing", 8)
    check("a sudo that isn't Apple's is never asked for a password", "needs your password" not in s.all, s.last())
    s.finish()
    shutil.rmtree(root)


def several_copies():
    root, home = home_of()
    mine = call(home, "--version").stdout.split()[-1]
    curl, link, keg = f"{home}/.local/bin/hemorrhage", f"{home}/brew/bin/hemorrhage", f"{home}/brew/Cellar/hemorrhage"
    env = {"HOME": home, "PATH": f"{home}/brew/bin:{home}/other:{home}/brew/bin:/usr/bin:/bin"}

    def put(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy(BIN, path)

    def go(path, *args):
        return subprocess.run([path, *args], text=True, capture_output=True, stdin=subprocess.DEVNULL, env=env)

    def version(path):
        return subprocess.run([path, "--version"], text=True, capture_output=True).stdout.split()[-1]
    put(curl)
    offer(home, says=mine, version=mine)
    r = go(curl, "update")
    check("a single copy names no others", r.returncode == 0 and "another copy" not in r.stdout, r.stdout)
    put(f"{keg}/{mine}/bin/hemorrhage")
    program(f"{home}/brew/bin/brew", f'#!/bin/sh\necho "$HOMEBREW_NO_AUTOREMOVE $@" >> "{home}/brewed"\n')
    os.symlink(f"../Cellar/hemorrhage/{mine}/bin/hemorrhage", link)
    program(f"{home}/other/hemorrhage", f'#!/bin/sh\ntouch "{home}/ran"\necho hemorrhage 5.5.5\n')
    r = go(curl, "update")
    check("update names another copy once", r.returncode == 0 and r.stdout.count("another copy") == 1 and f"another copy is at ~/brew/bin/hemorrhage, version {mine}." in r.stdout and "only updates the copy you run" in r.stdout, r.stdout)
    check("but not a different program of that name", not os.path.exists(f"{home}/ran") and "5.5.5" not in r.stdout, r.stdout)
    r = go(link, "update")
    check("and the other copy names this one", r.stdout.count("another copy") == 1 and f"~/.local/bin/hemorrhage, version {mine}." in r.stdout, r.stdout)
    offer(home)
    r = go(curl, "update")
    check("a finished update names it too, and leaves it", r.returncode == 0 and "9.9.9 is ready" in r.stdout and "another copy is at ~/brew/bin/hemorrhage" in r.stdout and version(curl) == "9.9.9" and version(link) == mine, r.stdout)

    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../packaging/templates/install.sh")).read()
    for a, b in (("repo", "https://github.com/consolelabs/hemorrhage"), ("tarball", "hemorrhage-macos-arm64.tar.gz"), ("macos", "15")):
        text = text.replace("{{" + a + "}}", b)
    os.makedirs(f"{home}/fake")
    shutil.copy(f"{home}/bin/curl", f"{home}/fake/curl")

    def install(path):
        return subprocess.run(["/bin/sh"], input=text, text=True, capture_output=True, env={"HOME": home, "PATH": f"{path}:/usr/sbin:/usr/bin:/bin:/sbin"})
    r = install(f"{home}/fake:{home}/brew/bin:{home}/.local/bin")
    check("the install script names another copy", r.returncode == 0 and f"another copy is at {link}, version {mine}." in r.stdout and "brew uninstall hemorrhage" in r.stdout and version(curl) == "9.9.9", r.stdout + r.stderr)
    check("and says when that one starts instead", f"{link} comes first on your path" in r.stdout, r.stdout)
    r = install(f"{home}/fake:{home}/.local/bin:{home}/brew/bin")
    check("but not when the new one starts", r.returncode == 0 and "comes first" not in r.stdout and f"another copy is at {link}" in r.stdout, r.stdout + r.stderr)

    put(curl)
    r = go(curl, "remove", "--dry-run")
    check("remove lists Homebrew's copy once, and no link", r.stdout.count("brew/") == 1 and "~/brew/Cellar/hemorrhage  Homebrew's copy" in r.stdout and "~/.local/bin/hemorrhage" in r.stdout, r.stdout)
    check("a throwaway home never reaches the real Homebrew", "/opt/" not in r.stdout and "/usr/local" not in r.stdout, r.stdout)
    here = BIN

    def remove():
        put(curl)
        globals()["BIN"] = curl
        s = With(home, "remove", env=env)
        s.until("esc cancel")
        s.send("\r")
        code = s.finish()
        globals()["BIN"] = here
        return code, s.all
    code, said = remove()
    check("a copy Homebrew won't remove is reported", code == 1 and "still there. try brew uninstall --force hemorrhage" in said and os.path.exists(link), (code, said[-600:]))
    program(f"{home}/brew/bin/brew", f'#!/bin/sh\necho "$HOMEBREW_NO_AUTOREMOVE $@" >> "{home}/brewed"\nrm -r "{keg}" "{link}"\n')
    code, said = remove()
    check("remove lets Homebrew remove its copy", code == 0 and not os.path.lexists(link) and not os.path.exists(keg) and not os.path.exists(curl) and open(f"{home}/brewed").read() == "1 uninstall --force hemorrhage\n" * 2, (code, said[-600:]))
    shutil.rmtree(root)


def notices():
    root, home = home_of()
    tool = f"{home}/my tools/hemorrhage"
    os.makedirs(os.path.dirname(tool))
    shutil.copy(BIN, tool)
    offer(home)
    here = BIN
    globals()["BIN"] = tool
    kept = f"{home}/{LOGS}/newest"

    def asked():
        return len(open(f"{home}/asked").read().split()) if os.path.exists(f"{home}/asked") else 0

    def opened(env=None, **more):
        s = With(home, env=env, **more)
        s.until("6. installer")
        return s

    def close(s):
        s.send("q")
        s.finish()
    for args in (["clean", "--json"], ["status", "--json"], ["installer"], ["--version"]):
        call(home, *args)
    check("only the menu looks for a new version", asked() == 0)
    close(opened(env={"HEMORRHAGE_NO_UPDATE_CHECK": "1"}))
    check("and it can be turned off", asked() == 0 and not os.path.exists(f"{kept}.asked"))
    open(f"{home}/offline", "w").close()
    for _ in range(2):
        s = opened()
        check("without a connection the menu says nothing", "is out" not in s.last(), s.last())
        close(s)
    end = time.time() + 5
    while (asked() == 0 or os.path.exists(f"{kept}.new")) and time.time() < end:
        time.sleep(0.05)
    time.sleep(0.3)
    check("and it waits an hour before it looks again", asked() == 1 and not os.path.exists(kept) and not os.path.exists(f"{kept}.new"), asked())
    os.remove(f"{home}/offline")
    os.utime(f"{kept}.asked", (time.time() - 3700,) * 2)
    close(opened())
    end = time.time() + 5
    while not os.path.exists(kept) and time.time() < end:
        time.sleep(0.05)
    check("then it looks once more", asked() == 2 and "9.9.9" in open(kept).read(), asked())
    s = opened()
    check("the menu says a new version is out", s.until("9.9.9 is out. u update", 5), s.last())
    close(s)
    check("and doesn't look again that day", asked() == 2, asked())
    s = opened(env={"HEMORRHAGE_NO_UPDATE_CHECK": "1"})
    check("turned off, it doesn't say so either", "is out" not in s.last(), s.last())
    close(s)
    for bad in ("0.0.1", "https://github.com/consolelabs/hemorrhage/releases/tag/v9.9.9\x1b[31mred", "<html>", ""):
        open(kept, "w").write(bad)
        s = opened()
        check(f"an answer it can't use is ignored: {bad[-12:]!r}", "is out" not in s.last(), s.last())
        s.send("u")
        check("and u does nothing", s.until("6. installer", 2), s.last())
        close(s)
    open(kept, "w").write("https://github.com/consolelabs/hemorrhage/releases/tag/v9.9.9")
    for rows, cols in ((24, 80), (18, 60), (13, 60), (8, 40), (5, 30)):
        s = opened(rows=rows, cols=cols) if rows > 8 else With(home, rows=rows, cols=cols)
        s.read(0.5)
        check(f"the notice never pushes the menu out at {rows}x{cols}", "1. clean" in s.last(), s.last())
        close(s)
    s = opened()
    s.until("9.9.9 is out", 5)
    s.send("u")
    code = s.finish()
    now = subprocess.run([tool, "--version"], text=True, capture_output=True).stdout.strip()
    globals()["BIN"] = here
    check("u updates and closes the old version", code == 0 and now == "hemorrhage 9.9.9", (code, now, s.all[-600:]))
    shutil.rmtree(root)


def silence(s, keys, done, limit=40):
    os.write(s.fd, keys.encode())
    at, last, worst = len(s.all), time.time(), 0
    end = last + limit
    while time.time() < end and done not in re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", s.all[max(at, len(s.all) - 20000):]):
        if select.select([s.fd], [], [], 0.02)[0]:
            try:
                data = os.read(s.fd, 65536)
            except OSError:
                break
            if not data:
                break
            s.all += data.decode("utf8", "replace")
            worst = max(worst, time.time() - last)
            last = time.time()
    return round(max(worst, time.time() - last), 2)


def always_moving(width):
    git = subprocess.run(["/usr/bin/xcrun", "-f", "git"], capture_output=True, text=True, check=True).stdout.strip()
    root, home = home_of()
    scripts = {
        "go": 'case "$1 $2" in "env GOCACHE") sleep 1.5; echo "$HOME/gocache" ;; "clean -cache") sleep 1.5; echo built >> "$HOME/said" ;; esac',
        "git": f'sleep 1.5; exec "{git}" "$@"',
    }
    for n, text in scripts.items():
        put(f"{home}/tools/{n}", 1)
        open(f"{home}/tools/{n}", "w").write(f"#!/bin/bash\n{text}\n")
        os.chmod(f"{home}/tools/{n}", 0o755)
    env = {"PATH": f"{home}/tools:/usr/bin:/bin", "BLOOD_THREADS": width}
    put(f"{home}/gocache/a", 7_000_000)
    put(f"{home}/Library/Caches/com.zqtest.one/a", 300_000)
    for n, size in (("package.json", 10), ("package-lock.json", 10), ("node_modules/.package-lock.json", 10), ("node_modules/a/x", 3_000_000)):
        put(f"{home}/Work/shop/{n}", size)
    subprocess.run([git, "init", "-q", f"{home}/Work/shop"], check=True)
    for n in ("node_modules/a/x", "node_modules/.package-lock.json", "package-lock.json", "node_modules/a", "node_modules", "package.json"):
        os.utime(f"{home}/Work/shop/{n}", (time.time() - 40 * 86400,) * 2)
    for job, gone in (("clean", "Library/Caches/com.zqtest.one/a"), ("purge", "Work/shop/node_modules")):
        s = With(home, *([job] if job == "clean" else [job, f"{home}/Work"]), still=False, env=env)
        end = time.time() + 15
        while s.all.count("\x1b[?2026h") < 3 and time.time() < end:
            s.read()
        quiet = silence(s, "", "path ")
        check(f"{job} keeps moving while it scans, {width} workers", quiet < 0.7, quiet)
        s.send("\r")
        s.until("esc cancel")
        quiet = silence(s, "\r", "COMPLETE")
        check(f"{job} keeps moving from enter to the end, {width} workers", quiet < 0.7 and "REMOVING" in s.all, quiet)
        s.finish()
        check(f"and {job} is done", not os.path.exists(f"{home}/{gone}"), s.last())
    check("the slow tool ran", os.path.exists(f"{home}/said"))
    shutil.rmtree(root)


def moving_elsewhere():
    root, home = home_of()
    for i in range(300):
        os.makedirs(f"{home}/Many/{i}/in")
        for n in range(20):
            open(f"{home}/Many/{i}/in/{n}", "w").close()
    for width in ("8", "2"):
        shutil.rmtree(f"{home}/{LOGS}", ignore_errors=True)
        s = With(home, "analyze", f"{home}/Many", still=False, env={"BLOOD_THREADS": width})
        s.until("path ")
        check(f"analyze shows the scan, {width} workers", "SCANNING" in s.all, s.all[-300:])
        s.send("q")
        s.finish()
    app(home, "Stubborn", "com.zqtest.stubborn")
    runs = f"{home}/Applications/Stubborn.app/Contents/MacOS/stay"
    os.makedirs(os.path.dirname(runs), exist_ok=True)
    subprocess.run(["/usr/bin/cc", "-x", "c", "-", "-o", runs], input="#include <signal.h>\n#include <unistd.h>\nint main(void) { signal(SIGTERM, SIG_IGN); for (int i = 0; i < 40; i++) sleep(1); return 0; }\n", text=True, check=True)
    busy = subprocess.Popen([runs])
    s = With(home, "uninstall", "Stubborn", still=False)
    s.until("esc cancel")
    quiet = silence(s, "\r", "COMPLETE")
    check("uninstall keeps moving while an app won't quit", quiet < 0.7 and "removing Stubborn" in s.all, quiet)
    s.finish()
    check("and the app is gone", not os.path.exists(f"{home}/Applications/Stubborn.app") and busy.wait(5) != 0, s.last())
    shutil.rmtree(root)


GROUPS = [macos_files, repeats, menus, installers, histories, completions, updates, several_copies, notices, uninstalls, analyzes, saved_counts, saved_overview, statuses, late_starts, second_thoughts, purged_folders, stopping, one_password, from_the_menu, lambda: always_moving("8"), lambda: always_moving("2"), moving_elsewhere]
if len(sys.argv) > 2 and os.environ.get("GROUP"):
    GROUPS[int(os.environ["GROUP"])]()
    sys.exit(1 if failed else 0)


def begin(i):
    return subprocess.Popen([sys.executable, "-I", "-B", os.path.abspath(__file__), BIN], env=os.environ | {"GROUP": str(i)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def finish(job):
    print(job.communicate()[0], end="")
    return job.returncode != 0


bad = finish(begin(0))
bad += sum(finish(job) for job in [begin(i) for i in range(1, len(GROUPS))])
print(f"\n{bad} groups failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
