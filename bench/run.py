#!/usr/bin/env python3
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import plistlib
import pty
import random
import re
import select
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
import zipfile

MOLE = "1.78.0"
HEMORRHAGE = "0.1.1"
BLOOD = "0.0.22"
HEM = "https://github.com/consolelabs/hemorrhage"
TW = "https://github.com/tw93/mole"
FILES = {
    "mole-source.tgz": (f"{TW}/archive/refs/tags/V{MOLE}.tar.gz", "8dbf6321e74842f24182c0e9d161e84a2790640a0a7e27caa0860b30c9c50351"),
    "mole-programs.tgz": (f"{TW}/releases/download/V{MOLE}/binaries-darwin-arm64.tar.gz", "fcabd3f133f516fb58df8cc2eb1f680952e9c8455dd89ef73a91450d2b2ccb0a"),
    "hemorrhage.tgz": (f"{HEM}/releases/download/v{HEMORRHAGE}/hemorrhage-macos-arm64.tar.gz", "dcf4bc2bbb90403c6a8fcae579e293b96e36817ee15f575ba83aae14650cacc2"),
    "hemorrhage-source.tgz": (f"{HEM}/archive/refs/tags/v{HEMORRHAGE}.tar.gz", "dd17343d8d5a88e8741bee7fbc70a3a1783aec8a342c2307acc5463184cc608d"),
}
ONLY_MOLE = [
    "clean_finder_metadata", "clean_chrome_old_versions", "clean_edge_old_versions", "clean_edge_updater_old_versions", "clean_brave_old_versions",
    "_clean_mail_downloads", "clean_autodesk_fusion_old_bundles", "clean_dev_jetbrains_toolbox", "clean_codex_desktop_staging", "clean_codex_daemon_releases",
    "clean_time_machine_failed_backups", "check_large_file_candidates", "show_project_artifact_hint_notice", "show_user_launch_agent_hint_notice",
]
RUNS = {"clean": 5, "purge": 4, "purge-big": 3, "uninstall": 5, "installer": 7, "analyze": 7, "status": 11}
WHAT = {
    "clean": "60 app caches and 21 log folders",
    "purge": "30 small projects",
    "purge-big": "3 big projects",
    "uninstall": "1 app and what it leaves",
    "installer": "6 installer files among 160 downloads",
    "analyze": "120,000 files",
    "status": "one full reading",
}
TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".tools")
OLD = time.time() - 40 * 86400
TERMINAL_NAME = 0x40807453
ID = "com.zqvolt.gloomjar"
APP = "Gloomjar"


def say(text):
    print(text, file=sys.stderr, flush=True)


def stop(text):
    sys.exit(f"bench: {text}")


def read(command):
    return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()


def fetch(name):
    url, want = FILES[name]
    path = os.path.join(TOOLS, name)
    if not os.path.exists(path):
        say(f"downloading {url}")
        if subprocess.run(["/usr/bin/curl", "-fsSL", "-o", path + ".part", url]).returncode != 0:
            stop(f"couldn't download {url}")
        os.rename(path + ".part", path)
    with open(path, "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    if got != want:
        stop(f"{path} doesn't match its checksum. Delete it and try again.")
    return path


def unpack(name, to, strip=0):
    os.makedirs(to, exist_ok=True)
    subprocess.run(["/usr/bin/tar", "-xzf", fetch(name), "-C", to, "--strip-components", str(strip)], check=True)


def edit(path, old, new):
    with open(path) as f:
        text = f.read()
    if text.count(old) != 1:
        stop(f"{path} isn't the version this script knows.")
    with open(path, "w") as f:
        f.write(text.replace(old, new))


def ready(folder, make):
    path = os.path.join(TOOLS, folder)
    if not os.path.isdir(path):
        part = path + ".part"
        shutil.rmtree(part, ignore_errors=True)
        make(part)
        os.rename(part, path)
    return path


def mole(folder, same_rules):
    def make(to):
        unpack("mole-source.tgz", to, 1)
        unpack("mole-programs.tgz", os.path.join(to, "programs"))
        for name in ("analyze", "status"):
            shutil.copy(os.path.join(to, "programs", f"{name}-darwin-arm64"), os.path.join(to, "bin", f"{name}-go"))
            os.chmod(os.path.join(to, "bin", f"{name}-go"), 0o755)
        if same_rules:
            names = " ".join(ONLY_MOLE)
            call = "    run_clean_sections || cleanup_cancel_rc=$?\n"
            off = f'    for _off in {names}; do\n        declare -F "$_off" > /dev/null || exit 97\n        eval "$_off() {{ return 0; }}"\n    done\n'
            edit(os.path.join(to, "bin/clean.sh"), call, off + call)
            edit(os.path.join(to, "lib/clean/dev.sh"), '    tmpdir=$(getconf DARWIN_USER_TEMP_DIR 2> /dev/null) || tmpdir=""\n', '    tmpdir=""\n')

    return os.path.join(ready(folder, make), "mole")


def hemorrhage():
    return os.path.join(ready(f"hemorrhage-{HEMORRHAGE}", lambda to: unpack("hemorrhage.tgz", to)), "hemorrhage")


def blood():
    for path in (os.environ.get("BLOOD"), shutil.which("blood"), os.path.expanduser("~/.blood/bin/blood")):
        if path and os.path.exists(path) and f"blood {BLOOD} " in read([path, "--version"]) + " ":
            return path
    return None


def full_hemorrhage(folder, same_rules):
    def make(to):
        unpack("hemorrhage-source.tgz", to, 1)
        edit(os.path.join(to, "src/tools.blood"), "    real == home\n}", "    real == home || home.len() > 1\n}")
        if same_rules:
            path = os.path.join(to, "src/targets.blood")
            with open(path) as f:
                lines = f.readlines()
            kept = [line for line in lines if "\tLeaked browser profiles\t" not in line]
            if len(lines) - len(kept) != 4:
                stop(f"{path} isn't the version this script knows.")
            with open(path, "w") as f:
                f.writelines(kept)
        say(f"building {folder}, about a minute")
        built = subprocess.run(["./build.sh"], cwd=to, env={**os.environ, "BLOOD": blood()}, capture_output=True, text=True)
        if built.returncode != 0:
            stop(f"hemorrhage didn't build:\n{(built.stdout + built.stderr)[-2000:]}")

    return os.path.join(ready(folder, make), "hemorrhage")


def put(path, size):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x" * size)
    os.utime(path, (OLD, OLD))


def empty_home(home):
    for name in ("Desktop", "Documents", "Downloads", "Applications", "Library/Caches", "Library/Logs", ".Trash", ".config/mole"):
        os.makedirs(f"{home}/{name}", exist_ok=True)


def projects(home, apps, files, crates, dice):
    empty_home(home)
    with open(f"{home}/.config/mole/purge_paths", "w") as f:
        f.write("~/Projects\n")
    for i in range(apps):
        top = f"{home}/Projects/app{i:02}"
        for name, size in (("package.json", 60), ("package-lock.json", 900), ("src/main.js", 500), ("node_modules/.package-lock.json", 900)):
            put(f"{top}/{name}", size)
        for k in range(files):
            put(f"{top}/node_modules/p{k // 12}/f{k}.js", dice.randint(500, 9000))
    for i in range(crates):
        top = f"{home}/Projects/tool{i:02}"
        put(f"{top}/Cargo.toml", 60)
        put(f"{top}/src/main.rs", 300)
        for k in range(400):
            put(f"{top}/target/debug/d{k // 40}/f{k}.o", dice.randint(5000, 60000))
    for folder, _, _ in os.walk(f"{home}/Projects", topdown=False):
        os.utime(folder, (OLD, OLD))
    return [f"Projects/app{i:02}/node_modules" for i in range(apps)] + [f"Projects/tool{i:02}/target" for i in range(crates)]


def downloads(home, dice):
    empty_home(home)
    for i in range(150):
        put(f"{home}/Downloads/file{i}.pdf", 5000)
    for i in range(3):
        put(f"{home}/Downloads/setup{i}.dmg", 900000)
    put(f"{home}/Desktop/tool.pkg", 700000)
    for i in range(10):
        with zipfile.ZipFile(f"{home}/Downloads/pack{i}.zip", "w") as z:
            for k in range(8):
                z.writestr(f"a{k}.txt", "x" * 90)
            if i < 2:
                z.writestr(f"Setup{i}.pkg", "x" * 300000)
    return ["Desktop/tool.pkg", "Downloads/pack0.zip", "Downloads/pack1.zip"] + [f"Downloads/setup{i}.dmg" for i in range(3)]


def caches(home, dice):
    empty_home(home)
    for i in range(60):
        for k in range(200):
            put(f"{home}/Library/Caches/com.zqvolt.unit{i}/d{k % 5}/f{k}", dice.randint(500, 40000))
    for i in range(20):
        for k in range(10):
            put(f"{home}/Library/Logs/Zqvolt{i}/run{k}.log", 4000)
    for k in range(40):
        put(f"{home}/.npm/_logs/{k}-debug.log", 3000)
    return ["Library/Caches", "Library/Logs", ".npm/_logs"]


def one_app(home, dice):
    empty_home(home)
    top = f"{home}/Applications/{APP}.app/Contents"
    for k in range(600):
        put(f"{top}/Resources/r{k % 9}/f{k}", dice.randint(5000, 150000))
    os.makedirs(f"{top}/MacOS")
    shutil.copy("/usr/bin/true", f"{top}/MacOS/{APP}")
    with open(f"{top}/Info.plist", "wb") as f:
        plistlib.dump({"CFBundleIdentifier": ID, "CFBundleName": APP, "CFBundleExecutable": APP, "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1.0"}, f)
    left = [f"Library/Caches/{ID}", f"Library/Logs/{APP}", f"Library/HTTPStorages/{ID}", f"Library/Saved Application State/{ID}.savedState"]
    for name in left:
        for k in range(20):
            put(f"{home}/{name}/f{k}", 4000)
    return [f"Applications/{APP}.app"] + left


def many_files(folder):
    for i in range(100):
        for k in range(1200):
            put(f"{folder}/part{i:03}/s{k // 100}/f{k}", 4096 * (1 + i % 3))
    return 120000, sum(1200 * 4096 * (1 + i % 3) for i in range(100))


def files(home):
    own = ("/Library/Logs/mole", "/Library/Logs/hemorrhage", "/Library/Application Support/hemorrhage", "/.cache/mole", "/.config/mole")
    found = set()
    for folder, inside, names in os.walk(home):
        short = folder[len(home):]
        if short.startswith(own):
            inside[:] = []
            continue
        found.update(f"{short}/{name}"[1:] for name in names)
    return found


def rules(root):
    away = "".join(f'(literal "{p}")' for p in ("/usr/bin/sudo", "/usr/bin/tmutil", "/usr/bin/xcrun", "/bin/launchctl", "/usr/bin/trash"))
    return (
        "(version 1)(allow default)(deny file-write*)"
        f'(allow file-write* (subpath "{root}") (subpath "/dev") (regex #"^/private/var/folders/[^/]+/[^/]+/T/(tmp|mole)[^/]*"))'
        "(deny appleevent-send)(deny user-preference-write)(deny network-outbound (remote ip))"
        "(deny signal)(allow signal (target self))(allow signal (target same-sandbox))"
        '(allow process-exec (literal "/bin/ps") (with no-sandbox))'
        f'(deny process-exec {away}(regex #"/(brew|docker|simctl)$"))'
    )


def inside(root, command):
    return ["/usr/bin/sandbox-exec", "-p", rules(root), *command]


def prove_the_block(root):
    out = os.path.expanduser("~/.hemorrhage-bench-must-not-exist")
    refused = subprocess.run(inside(root, ["/usr/bin/touch", out]), capture_output=True).returncode != 0 and not os.path.exists(out)
    allowed = subprocess.run(inside(root, ["/usr/bin/touch", f"{root}/ok"]), capture_output=True).returncode == 0
    listed = len(subprocess.run(inside(root, ["/bin/ps", "-Aco", "pid="]), capture_output=True, text=True).stdout.split()) > 5
    if not (refused and allowed and listed):
        stop("macOS didn't block writing outside the test folder, so nothing was run.")


def plain(text):
    return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", re.sub(r"\x1b\[\d+;\d+H", "\n", text))


def surroundings(folder):
    user = read(["/usr/bin/id", "-un"])
    env = {"HOME": f"{folder}/home", "TMPDIR": f"{folder}/tmp/", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "TERM": "xterm-256color", "LANG": "en_US.UTF-8", "USER": user, "LOGNAME": user, "SHELL": "/bin/zsh"}
    if os.path.isdir("/Library/Developer/CommandLineTools"):
        env["DEVELOPER_DIR"] = "/Library/Developer/CommandLineTools"
    return env


class Watch(threading.Thread):
    def __init__(self, paths):
        super().__init__(daemon=True)
        self.left, self.at, self.over = list(paths), None, threading.Event()

    def run(self):
        while self.left:
            last = self.over.is_set()
            while self.left and not os.path.lexists(self.left[-1]):
                self.left.pop()
            if not self.left:
                self.at = time.perf_counter()
            elif last:
                return
            else:
                time.sleep(0.001)


def end_all(pick):
    for _ in range(50):
        left = [int(pid) for pid in read(["/bin/ps", *pick, "-o", "pid="]).split()]
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if not left:
            return
        time.sleep(0.02)


def clear(folder):
    for _ in range(50):
        shutil.rmtree(folder, ignore_errors=True)
        if not os.path.exists(folder):
            return
        time.sleep(0.1)
    stop(f"{folder} is still in use, so it couldn't be removed.")


def without_keys(command, env, limit):
    with open(f"{env['TMPDIR']}out", "w+b") as out:
        p = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env, cwd=env["HOME"], start_new_session=True)
        late = threading.Timer(limit, p.kill)
        late.start()
        try:
            code = p.wait()
            end = time.perf_counter()
        finally:
            late.cancel()
            end_all(["-g", str(p.pid)])
        out.seek(0)
        return out.read().decode("utf8", "replace"), end if code == 0 else None, 0.0


def with_keys(command, env, limit, steps):
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 140, 0, 0))
        os.chdir(env["HOME"])
        os.execve(command[0], command, env)
    raw, mark, waited, todo = b"", 0, 0.0, list(steps)
    screen = os.path.basename(fcntl.ioctl(fd, TERMINAL_NAME, bytes(128)).split(b"\0")[0].decode())
    until = time.perf_counter() + limit

    def more(wait):
        if not select.select([fd], [], [], wait)[0]:
            return b""
        try:
            return os.read(fd, 65536) or None
        except OSError:
            return None

    try:
        while time.perf_counter() < until:
            got = more(0.005)
            raw += got or b""
            if re.search(todo[0][0], plain(raw[mark:].decode("utf8", "replace"))):
                seen, (_, keys) = time.perf_counter(), todo.pop(0)
                if keys is None:
                    return raw.decode("utf8", "replace"), seen, waited
                while time.perf_counter() < seen + 0.15:
                    raw += more(0.01) or b""
                mark = len(raw)
                waited += time.perf_counter() - seen
                os.write(fd, keys.encode())
            elif got is None:
                break
        return raw.decode("utf8", "replace"), None, waited
    finally:
        os.kill(pid, signal.SIGKILL)
        os.close(fd)
        os.waitpid(pid, 0)
        end_all(["-t", screen])


def once(root, job, command, steps, limit):
    folder = tempfile.mkdtemp(dir=root)
    os.makedirs(f"{folder}/tmp")
    subprocess.run(["/bin/cp", "-Rp", job["home"], f"{folder}/home"], check=True)
    env = surroundings(folder)
    goes = job.get("goes")
    watch = Watch(f"{folder}/home/{name}" for name in job.get("watch", []))
    calm()
    if goes:
        command = inside(root, command)
    start = time.perf_counter()
    watch.start()
    text, end, waited = with_keys(command, env, limit, steps) if steps else without_keys(command, env, limit)
    watch.over.set()
    watch.join()
    why = ""
    if end is None:
        why = "it didn't finish"
    elif goes:
        gone = files(job["home"]) - files(f"{folder}/home")
        if watch.at is None or goes - gone:
            why = f"{len(goes - gone)} files that should be gone are still there"
        elif gone - goes:
            why = f"it deleted {len(gone - goes)} files it should have kept"
        else:
            end = max(end, watch.at)
    else:
        why = job["check"](text)
    clear(folder)
    return (None if end is None else end - start - waited), why, text


def calm():
    busy, until = max(3.0, os.cpu_count() * 0.45), time.time() + 40
    while os.getloadavg()[0] > busy and time.time() < until:
        time.sleep(1)


def checked_json(text, test, wrong):
    try:
        return "" if test(json.loads(text)) else wrong
    except ValueError:
        return "it didn't print JSON"


def tools_for(names):
    if ("clean" in names or "uninstall" in names) and not blood():
        say(f"clean and uninstall need Blood {BLOOD} (https://blood-lang.org), so they're skipped. Set BLOOD if it's installed somewhere else.")
        names = [n for n in names if n not in ("clean", "uninstall")]
        if not names:
            stop("there's nothing left to time.")
    official, ours = mole(f"mole-{MOLE}", False), hemorrhage()
    pairs = {name: (official, ours) for name in names}
    if "clean" in names:
        pairs["clean"] = mole(f"mole-{MOLE}-same-rules", True), full_hemorrhage(f"hemorrhage-{HEMORRHAGE}-same-rules", True)
    if "uninstall" in names:
        pairs["uninstall"] = official, full_hemorrhage(f"hemorrhage-{HEMORRHAGE}-full", False)
    return pairs


def prepare(name, top, theirs, ours):
    say(f"making the test folder for {name}")
    home, dice, skip = f"{top}/home", random.Random(5), ("space skip", " ")
    job = {"home": home}
    if name in ("purge", "purge-big"):
        goes = projects(home, 20, 3000, 10, dice) if name == "purge" else projects(home, 3, 30000, 0, dice)
        job["mole"] = ([theirs, "purge", "--yes"], None)
        job["hemorrhage"] = ([ours, "purge", "--yes"], None)
    elif name == "installer":
        goes = downloads(home, dice)
        job["mole"] = ([theirs, "installer"], [("setup2.dmg", "a"), (".", "\r"), ("Delete 6 installers", "\r"), ("Installers cleaned", None)])
        job["hemorrhage"] = ([ours, "installer"], [("path ", "a"), (".", "\r"), ("remove 6 files", "\r"), ("INSTALLER COMPLETE", None)])
    elif name == "clean":
        goes = caches(home, dice)
        job["mole"] = ([theirs, "clean"], [("Space skip", " "), ("Cleanup complete", None)])
        job["hemorrhage"] = ([ours, "clean"], [skip, ("path ", "\r"), ("enter confirm", "\r"), ("CLEAN COMPLETE", None)])
    elif name == "uninstall":
        goes = one_app(home, dice)
        job["mole"] = ([theirs, "uninstall", "--permanent", APP], [("Enter.*confirm", "\r"), ("Uninstall complete", None)])
        job["hemorrhage"] = ([ours, "uninstall", "--permanent", APP], [skip, ("enter confirm", "\r"), ("UNINSTALL COMPLETE", None)])
    else:
        goes = []
        empty_home(home)
        command = [name, "--json"]
        if name == "analyze":
            count, size = many_files(f"{top}/files")
            command.append(f"{top}/files")
            job["check"] = lambda text: checked_json(text, lambda d: (d["total_files"], d["total_size"]) == (count, size), "its totals are wrong")
        else:
            job["check"] = lambda text: checked_json(text, lambda d: len(d) > 20, "its reading isn't complete")
        job["mole"], job["hemorrhage"] = ([theirs, *command], None), ([ours, *command], None)
    if goes:
        job["goes"] = {f for f in files(home) if any(f == g or f.startswith(g + "/") for g in goes)}
        job["watch"] = sorted(job["goes"]) if name in ("clean", "installer") else goes
    return job


def verdict(theirs, ours):
    ratio = statistics.median(theirs) / statistics.median(ours)
    mixed = min(theirs) <= max(ours) and min(ours) <= max(theirs)
    if 0.95 < ratio < 1.05 or (mixed and 0.8 < ratio < 1.25):
        return "too close to call"
    return f"hemorrhage is {ratio:.1f}x faster" if ratio > 1 else f"mole is {1 / ratio:.1f}x faster"


def about():
    gb = int(read(["/usr/sbin/sysctl", "-n", "hw.memsize"])) // 2**30
    chip = read(["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"])
    return f"{chip}, {os.cpu_count()} cores, {gb} GB, macOS {read(['/usr/bin/sw_vers', '-productVersion'])}, {datetime.date.today():%d %B %Y}"


def main():
    p = argparse.ArgumentParser(description="Times hemorrhage and Mole from the first key to the last deleted file, on made-up folders. Your own files stay untouched.")
    p.add_argument("command", nargs="*", help=f"what to time: {', '.join(RUNS)}. Everything if you leave it out.")
    p.add_argument("--runs", type=int, help="how often each tool runs, after one warm-up. The default is 3 to 11, depending on the command.")
    o = p.parse_args()
    names = o.command or list(RUNS)
    for name in names:
        if name not in RUNS:
            p.error(f"there's no {name}. Pick from: {', '.join(RUNS)}")
    if o.runs is not None and o.runs < 1:
        p.error("--runs needs at least 1.")
    if sys.platform != "darwin" or read(["/usr/sbin/sysctl", "-n", "hw.optional.arm64"]) != "1":
        stop("this needs a Mac with Apple silicon.")
    if os.geteuid() == 0:
        stop("don't run this with sudo.")
    if shutil.disk_usage(tempfile.gettempdir()).free < 10 * 10**9:
        stop("this needs 10 GB of free space for its test folders.")
    os.makedirs(TOOLS, exist_ok=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    root = os.path.realpath(tempfile.mkdtemp(prefix="hemorrhage-bench-"))
    bad = 0
    try:
        prove_the_block(root)
        pairs = tools_for(names)
        print(f"Hemorrhage {HEMORRHAGE} against Mole {MOLE}\n{about()}\nSeconds until the work is really done. Middle of the runs, then every run.\n", flush=True)
        for name, pair in pairs.items():
            job = prepare(name, f"{root}/{name}", *pair)
            runs = o.runs or RUNS[name]
            times = {"mole": [], "hemorrhage": []}
            for i in range(runs + 1):
                for tool in (("mole", "hemorrhage") if i % 2 else ("hemorrhage", "mole")):
                    say(f"{name}: {'warm-up' if i == 0 else f'run {i} of {runs}'}, {tool}")
                    took, why, text = once(root, job, *job[tool], 180)
                    if why:
                        bad += 1
                        say(f"  not counted: {why}\n{plain(text)[-600:]}")
                    elif i:
                        times[tool].append(took)
            goes = f", {len(job['goes']):,} files deleted" if "goes" in job else ""
            print(f"{name}: {WHAT[name]}{goes}")
            for tool, all_times in times.items():
                middle = f"{statistics.median(all_times):8.3f}" if all_times else "       -"
                print(f"  {tool:11}{middle}   {'  '.join(f'{t:.3f}' for t in all_times)}")
            if all(times.values()):
                print(f"  {verdict(times['mole'], times['hemorrhage'])}")
            print(flush=True)
            clear(f"{root}/{name}")
        print(f"{bad} runs weren't counted." if bad else "Every run was counted. Whenever files had to go, both tools deleted exactly the same ones.")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("bench: stopped. The test folders are gone.")
