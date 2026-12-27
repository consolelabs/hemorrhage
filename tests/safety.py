import fcntl, json, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time

BIN = os.path.abspath(sys.argv[1])
PART = int(sys.argv[2]) if len(sys.argv) > 2 else None
failed = []


def put(path, size=4096):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(os.urandom(size))


def run(home, *args, answer=""):
    return subprocess.run([BIN, *args], input=answer, text=True, capture_output=True, timeout=50,
                          env={"HOME": home, "PATH": "/usr/bin:/bin"})


class Screen:
    def __init__(self, home, *args, rows=40, cols=120, still=True):
        env = {"HOME": home, "PATH": "/usr/bin:/bin", "TERM": "xterm-256color"}
        if still:
            env["HEMORRHAGE_STILL"] = "1"
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execve(BIN, [BIN, *args], env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.start = termios.tcgetattr(self.fd)
        self.all, self.code = "", None

    def read(self, wait=0.05):
        end = time.time() + max(wait, 0.05)
        try:
            while time.time() < end and select.select([self.fd], [], [], wait)[0]:
                data = os.read(self.fd, 65536)
                if not data:
                    break
                self.all += data.decode("utf8", "replace")
        except OSError:
            pass

    def until(self, text, limit=15):
        end = time.time() + limit
        while time.time() < end:
            self.read()
            if text in self.last():
                return True
        return False

    def last(self):
        frame = self.all.split("\x1b[?2026h")[-1]
        frame = re.sub(r"\x1b\[\d+;\d+H", "\r\n", frame)
        return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", frame)

    def send(self, keys):
        os.write(self.fd, keys.encode())
        self.read(0.12)

    def finish(self, limit=20):
        end = time.time() + limit
        left = False
        while time.time() < end:
            self.read(0.02)
            if not left and "enter menu" in self.all.split("\x1b[?1049h")[-1]:
                left = True
                os.write(self.fd, b"q")
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.read(0.02)
                self.code = os.waitstatus_to_exitcode(status)
                os.close(self.fd)
                return self.code
        os.kill(self.pid, signal.SIGKILL)
        os.waitpid(self.pid, 0)
        os.close(self.fd)
        return None


def clean(home, job, keys, confirm="\r", **more):
    s = Screen(home, job, **more)
    if not s.until("path "):
        s.finish(1)
        return s
    s.send(keys)
    if s.until("esc cancel", 3):
        s.send(confirm)
    s.finish()
    return s


def snapshot(root):
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [n for n in dirs if n != "hemorrhage"]
        for n in dirs + files:
            p = os.path.join(d, n)
            s = os.lstat(p)
            out[os.path.relpath(p, root)] = (s.st_ino, s.st_mode if os.path.isdir(p) and not os.path.islink(p) else (s.st_mode, s.st_size, s.st_mtime_ns))
    return out


def check(name, ok, detail=""):
    print(("ok    " if ok else "FAIL  ") + name + ("" if ok else "  " + str(detail)))
    if not ok:
        failed.append(name)


def make(home, outside):
    for d in ("Library/Application Support", ".config"):
        os.makedirs(f"{home}/{d}")
    put(f"{outside}/precious.txt")
    put(f"{outside}/deep/also.txt")
    put(f"{home}/code/app/package.json", 20)
    put(f"{home}/code/app/src/index.js")
    put(f"{home}/code/app/node_modules/a/index.js", 3_000_000)
    put(f"{home}/code/app/node_modules/a/node_modules/b/x.js", 1_000_000)
    put(f"{home}/code/app/package-lock.json", 20)
    put(f"{home}/code/app/node_modules/snow ☃ é/y.js")
    os.symlink(outside, f"{home}/code/app/node_modules/linked")
    os.symlink(f"{outside}/precious.txt", f"{home}/code/app/node_modules/linkfile")
    put(f"{home}/code/app/node_modules/.package-lock.json", 20)
    put(f"{home}/code/rusty/Cargo.toml", 20)
    put(f"{home}/code/rusty/target/debug/bin", 2_000_000)
    put(f"{home}/code/decoy/target/report.txt", 5_000_000)
    put(f"{home}/code/orphan/node_modules/keep.js", 5_000_000)
    put(f"{home}/code/viasym/package.json", 20)
    os.symlink(f"{outside}/deep", f"{home}/code/viasym/node_modules")
    put(f"{home}/Library/Caches/Google/c", 4_000_000)
    put(f"{home}/Library/Caches/com.apple.Safari/c", 6_000_000)
    os.symlink(outside, f"{home}/Library/Caches/Evil")
    put(f"{home}/Library/Logs/App/log.txt", 1_500_000)
    put(f"{home}/Library/Stuff/package.json", 20)
    put(f"{home}/Library/Stuff/node_modules/k.js", 5_000_000)
    put(f"{home}/Library/Caches/Player/c", 4_000_000)
    put(f"{home}/Library/Keychains/k")
    put(f"{home}/.npm/_cacache/blob", 7_000_000)


def installed(home):
    record = f"{home}/code/app/node_modules/.package-lock.json"
    later = time.time() + 2
    os.utime(record, (later, later))


def fresh():
    root = os.path.realpath(tempfile.mkdtemp(prefix="hemorrhage-test-"))
    home, outside = f"{root}/home", f"{root}/outside"
    make(home, outside)
    installed(home)
    return root, home, outside


def found(home, *args):
    r = run(home, "--json", *args)
    data = json.loads(r.stdout)
    return named(data, home)


def named(data, home):
    return {os.path.relpath(q, home): i for i in data["items"] for q in (i["paths"] or [i["path"]])}


def found_job(home, job):
    return named(json.loads(run(home, job, "--json").stdout), home)


def wide(text):
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def du(path):
    return int(subprocess.run(["du", "-skP", path], capture_output=True, text=True).stdout.split()[0]) * 1024


PROJECTS = {"code/app/node_modules", "code/rusty/target", "code/decoy/target"}
CACHES = {"Library/Caches/Player", "Library/Logs/App", ".npm/_cacache/blob"}
EXPECTED = PROJECTS | CACHES
GONE = EXPECTED - {"Library/Caches/Evil"}

if PART is None:
    count = int(re.search(r"^PARTS = (\d+)$", open(__file__).read(), re.M)[1])
    jobs = [subprocess.Popen([sys.executable, "-I", __file__, BIN, str(i)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(count)]
    bad = 0
    for job in jobs:
        text = job.communicate()[0]
        print(text, end="")
        bad += job.returncode != 0
    print(f"\n{bad} groups failed" if bad else "\nall passed")
    sys.exit(1 if bad else 0)

if PART == 0:
    root, home, outside = fresh()
    before = snapshot(root)
    items = found_job(home, "purge") | found_job(home, "clean")
    check("purge finds only projects", set(found_job(home, "purge")) == PROJECTS)
    check("clean finds only caches", set(found_job(home, "clean")) == CACHES)
    for rel, it in items.items():
        if rel.endswith("Evil"):
            continue
        check(f"size matches du: {rel}", it["bytes"] == du(f"{home}/{rel}"), (it["bytes"], du(f"{home}/{rel}")))
    run(home)
    run(home, "purge", "--dry-run")
    check("listing changes nothing", snapshot(root) == before)
    r = run(home, "purge", answer="a\r\ry\n")
    check("no terminal, no deleting", r.returncode == 1 and snapshot(root) == before)
    cancels = {"q in the list": ("q", ""), "esc in the list": ("\x1b", ""), "ctrl-c in the list": ("\x03", ""),
               "enter with nothing picked": ("\r", ""), "esc at confirm": ("a\r", "\x1b"), "q at confirm": ("a\r", "q"),
               "space at confirm": ("a\r", " "), "n at confirm": ("a\r", "n"), "ctrl-c at confirm": ("a\r", "\x03"),
               "arrow at confirm": ("a\r", "\x1b[A")}
    for name, (keys, confirm) in cancels.items():
        s = clean(home, "purge", keys, confirm)
        check(f"deletes nothing: {name}", s.code == 0 and "nothing was deleted" in s.all and snapshot(root) == before, (s.code, s.last()[-200:]))
    s = Screen(home, "purge")
    s.until("path ")
    s.send("a\r\r\r\r")
    s.read(0.4)
    check("typed-ahead enter can't confirm", snapshot(root) == before and "esc cancel" in s.last(), s.last()[-200:])
    s.send("\x1b")
    s.finish()
    s = clean(home, "purge", "a\r", "\r", rows=40)
    check("purge exits 0", s.code == 0 and "PURGE COMPLETE" in s.all, s.last()[-300:])
    check("purge deletes the projects only", not any(os.path.lexists(f"{home}/{p}") for p in PROJECTS))


    def rest(gone):
        return {k: v for k, v in before.items() if not any(k == f"home/{p}" or k.startswith(f"home/{p}/") for p in gone)}


    check("purge leaves everything else", snapshot(root) == rest(PROJECTS), set(rest(PROJECTS)) ^ set(snapshot(root)))
    s = clean(home, "clean", "a\r", "\r", still=False)
    check("clean with animation exits 0", s.code == 0 and "CLEAN COMPLETE" in s.all, s.last()[-300:])
    check("clean leaves everything else", snapshot(root) == rest(GONE), set(rest(GONE)) ^ set(snapshot(root)))
    shutil.rmtree(root)

if PART == 1:
    root, home, outside = fresh()
    before = snapshot(root)
    s = Screen(home, "purge", "--dry-run")
    s.until("path ")
    s.send("a\r")
    s.until("esc cancel")
    s.send("\r")
    s.finish()
    check("dry run deletes nothing", s.code == 0 and "would go" in s.all and snapshot(root) == before, s.last()[-300:])
    s = Screen(home, "purge")
    s.until("path ")
    s.send("/rusty\r")
    s.send(" \r")
    s.until("esc cancel")
    shown = s.last()
    s.send("y")
    s.finish()
    missing = set(before) - set(snapshot(root))
    check("find and pick deletes only that place", missing and all(m.startswith("home/code/rusty/target") for m in missing), (missing, shown))
    shutil.rmtree(root)

if PART == 2:
    root, home, outside = fresh()
    os.utime(f"{home}/code/app/node_modules", (0, 0))
    os.utime(f"{home}/code/rusty/target", (0, 0))
    for d, dirs, files in os.walk(f"{home}/code/rusty/target"):
        for n in dirs + files:
            os.utime(os.path.join(d, n), (0, 0))
    s = Screen(home, "purge")
    s.until("path ")
    view = s.last()
    s.send("q")
    s.finish()
    check("old places start ticked", re.search(r"● . ~/code/rusty", view), view)
    check("a place with a new file inside starts unticked", re.search(r"○ . ~/code/app", view), view)
    shutil.rmtree(root)

if PART == 3:
    root, home, outside = fresh()
    for rows, cols in ((40, 120), (24, 80), (13, 30), (6, 20)):
        s = Screen(home, "purge", rows=rows, cols=cols)
        s.until("q quit", 8)
        s.read(0.2)
        lines = s.last().split("\r\n")
        check(f"fits a {cols}x{rows} window", len(lines) <= rows and all(wide(x) <= cols for x in lines), [x for x in lines if wide(x) > cols] or len(lines))
        s.send("q")
        s.finish()
    s = Screen(home, rows=15, cols=44)
    s.until("q quit")
    check("menu fits a narrow window", all(wide(x) <= 44 for x in s.last().split("\r\n")), s.last())
    s.send("q")
    s.finish()
    s = Screen(home, still=False)
    s.until("purge")
    s.read(0.3)
    s.send("q")
    code = s.finish()
    check("menu quits and restores the screen", code == 0 and s.all.rstrip().endswith("\x1b[?1049l") and "\x1b[?25h" in s.all)
    s = Screen(home)
    s.until("purge")
    s.send("5")
    check("menu opens purge", s.until("PURGE"))
    s.send("q")
    check("leaving the list goes back to the menu", s.until("caches and logs", 3))
    s.send("v")
    check("results stay until a key is pressed", s.until("enter menu", 3) and s.all.rstrip().count("\x1b[?1049h") == 1)
    s.send("\r")
    check("a key goes back to the menu", s.until("caches and logs", 3) and s.all.count("\x1b[?1049h") == 2)
    s.send("q")
    check("quitting from the menu exits 0", s.finish() == 0)
    s = Screen(home, "purge")
    s.until("path ")
    s.send("a\r")
    s.until("esc cancel")
    s.send("\r")
    check("after deleting, the log stays up", s.until("enter menu") and "PURGE COMPLETE" in s.last(), s.last()[-200:])
    s.send(" ")
    check("then a key opens the menu", s.until("caches and logs", 3))
    s.send("q")
    s.finish()
    shutil.rmtree(root)

if PART == 4:
    root, home, outside = fresh()
    src = f"{home}/store/big"
    put(src, 2_000_000)
    nm = f"{home}/code/app/node_modules"
    subprocess.run(["cp", "-c", src, f"{nm}/clone-outside"], check=True)
    os.link(src, f"{nm}/link-outside")
    put(f"{nm}/one", 2_000_000)
    subprocess.run(["cp", "-c", f"{nm}/one", f"{nm}/two"], check=True)
    put(f"{nm}/three", 2_000_000)
    os.link(f"{nm}/three", f"{nm}/four")
    installed(home)
    it = found(home)["code/app/node_modules"]
    full = 2_002_944
    base = 3_002_368 + 1_003_520 + 4096 * 2
    check("clones and links inside count once", it["bytes"] == base + 2 * full, (it["bytes"], base + 2 * full))
    check("files shared with outside count as shared", it["shared_bytes"] == 2 * full, it["shared_bytes"])
    shutil.rmtree(root)

if PART == 5:
    root, home, outside = fresh()
    locked = f"{home}/code/app/node_modules/locked"
    put(f"{locked}/f")
    installed(home)
    os.chmod(locked, 0o500)
    s = clean(home, "purge", "a\r")
    check("a locked folder is reported", s.code == 1 and "not fully deleted" in s.all and "PURGE INCOMPLETE" in s.all, s.last()[-300:])
    check("the locked file survives", os.path.exists(f"{locked}/f"))
    os.chmod(locked, 0o700)
    shutil.rmtree(root)

CHANGES = ("swap for link", "swap for new folder", "marker removed", "parent becomes link")
if PART in (6, 7, 8, 9):
    for change in (CHANGES[PART - 6],):
        root, home, outside = fresh()
        s = Screen(home, "purge")
        s.until("path ")
        s.send("a\r")
        s.until("esc cancel")
        app = f"{home}/code/app"
        if change == "swap for link":
            os.rename(f"{app}/node_modules", f"{app}/old")
            os.symlink(outside, f"{app}/node_modules")
        elif change == "swap for new folder":
            os.rename(f"{app}/node_modules", f"{app}/old")
            put(f"{app}/node_modules/new.js")
        elif change == "marker removed":
            os.remove(f"{app}/package-lock.json")
        else:
            os.rename(app, f"{outside}/app")
            os.symlink(f"{outside}/app", app)
        before = {k: v for k, v in snapshot(root).items() if "app" in k or k.startswith("outside")}
        before = {k: v for k, v in before.items() if not k.startswith("home/Library")}
        s.send("\r")
        code = s.finish()
        now = snapshot(root)
        check(f"changed after listing, left alone: {change}", code == 1 and all(now.get(k) == v for k, v in before.items()),
              (code, [k for k in before if now.get(k) != before[k]]))
        shutil.rmtree(root)

if PART == 6:
    root, home, outside = fresh()
    check("a folder outside home is refused", run(home, outside).returncode == 2)
    check("a missing folder is refused", run(home, f"{home}/nope").returncode == 2)
    check("unknown options are refused", run(home, "--delete-everything").returncode == 2)
    only = found(home, f"{home}/code/rusty")
    check("naming a folder limits the search", set(only) == {"code/rusty/target"}, only.keys())
    shutil.rmtree(root)

PARTS = 10
sys.exit(1 if failed else 0)
