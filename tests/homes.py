import plistlib, random, re, subprocess, sys

HELP = """usage: python3 -I tests/homes.py ./hemorrhage MOLE_FOLDER KIND [HOMES] [SEED]
KIND is clean, clean-password, clean-busy or purge.
Makes up random home folders and compares both previews. Nothing is deleted."""
KINDS_OF_RUN = ["clean", "clean-password", "clean-busy", "purge"]
if len(sys.argv) < 4 or sys.argv[3] not in KINDS_OF_RUN:
    sys.exit(HELP)
KIND = sys.argv[3]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 40
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else random.randrange(10**6)
FOLDER = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
sys.argv = sys.argv[:3]
exec(open(f"{FOLDER}/mole.py").read().split("\nstart = time.time()")[0])
LIB = f"{os.path.dirname(MOLE)}/lib"
LOGS = tempfile.mkdtemp(prefix="hemorrhage-extras-")

SUDO = r"""#!/bin/bash
[ "$1" = "-n" ] || exit 1
shift
if [ "$1" = "/usr/bin/true" ]; then exit 0; fi
if [ "$1" = "/usr/bin/env" ]; then shift; [ "$1" = "LC_ALL=en_US.UTF-8" ] || exit 1; export LC_ALL=en_US.UTF-8; shift; fi
case "$1" in lsof|/usr/sbin/lsof) shift;; *) exit 1;; esac
if [ "$*" = "-F pu -p 1" ]; then printf 'p1\nu0\n'; exit 0; fi
if [ "$*" = "-nP -w -F pun" ]; then printf 'p1\nu0\n'; exec /usr/sbin/lsof "$@"; fi
exec /usr/sbin/lsof "$@"
"""
ROWS = []
for l in open(f"{os.path.dirname(os.path.abspath(FOLDER))}/src/targets.blood"):
    f = l.rstrip("\n").split("\t")
    if len(f) == 7 and f[2].startswith("~/"):
        ROWS.append(f)
GROUPS = {}
for f in ROWS:
    GROUPS.setdefault(f[1], []).append(f)
NAMES = ["one", "Two words", ".hidden", "3.2.1", "a", "x.log", "com.zq.app", "v1", "tmp1", "Cache", "x-1", "data.db", "a.sqlite", "node_modules", "UPPER", "k.lock", "12", "incomplete"]
CLEAN_DAYS = [0, 0.02, 0.5, 1.5, 3, 7.5, 8.5, 14, 29, 31.5, 45, 95, 200, 400]


def fill(r, pattern):
    out = []
    for seg in pattern[2:].split("/"):
        if seg == "**":
            out += [r.choice(NAMES) for _ in range(r.randint(0, 2))]
            continue
        while "[" in seg:
            seg = re.sub(r"\[[^\]]*\]", lambda _: str(r.randint(0, 9)), seg, count=1)
        seg = seg.replace("?", "a")
        while "*" in seg:
            seg = seg.replace("*", r.choice(NAMES) if seg == "*" else r.choice(["", "1", "zq", "2.0"]), 1)
        out.append(seg or "x")
    return "/".join(out)


IDS = set()
for d, _, names in os.walk(LIB):
    for n in names:
        if n.endswith(".sh"):
            text = open(f"{d}/{n}", errors="replace").read()
            IDS |= set(re.findall(r"[\"'\s/]((?:com|org|net|io|dev|app|group|ai|co|us|me|cn|ru|homebrew)\.[A-Za-z0-9_.*-]{3,60})", text))
            IDS |= set(re.findall(r"Application Support/([A-Z][A-Za-z0-9 ._-]{2,40})[/\"']", text))
            IDS |= set(re.findall(r"Library/Caches/([A-Za-z][A-Za-z0-9 ._-]{2,40})[/\"']", text))
IDS = sorted(IDS)
INNER = ["Cache/x", "Caches/x", "Code Cache/js/x", "GPUCache/x", "logs/x.log", "Logs/x", "x.db", "a.sqlite", "a.sqlite-wal", "tmp/x", "Crashpad/completed/a.dmp", "Service Worker/CacheStorage/a/b/x", "Partitions/p/Cache/x", "User Data/Default/Cache/x", "Default/Cache/Cache_Data/x", "Preferences", "SingletonLock", "blob_storage/x", "com.apple.e5rt.e5bundlecache/x", "deep/er/file", "fsCachedData/x", "Cache.db", "CachedData/v/x", "component_crx_cache/x", "ShaderCache/x"]


def library(h, r):
    made = []
    for _ in range(r.randint(3, 14)):
        n = r.choice(IDS)
        while "*" in n:
            n = n.replace("*", r.choice(["zq", "", "a.b"]), 1)
        if r.random() < 0.15:
            n = r.choice([n.upper(), n.lower(), f"{n}.helper", f"group.{n}", n[:-1]])
        top = r.choice(["Library/Caches/{}", "Library/Caches/{}", "Library/Application Support/{}", "Library/Application Support/{}", "Library/Logs/{}", "Library/Containers/{}/Data/Library/Caches", "Library/Containers/{}/Data/tmp", "Library/Containers/{}/Data/Library/Logs", "Library/Group Containers/{}/Library/Caches", "Library/Group Containers/{}/Logs", "Library/HTTPStorages/{}", "Library/WebKit/{}", "Library/Saved Application State/{}.savedState", ".cache/{}", ".{}"]).format(n)
        for _ in range(r.randint(1, 5)):
            q = f"{top}/{r.choice(INNER)}"
            try:
                h.put(q, r.choice(CLEAN_DAYS))
                made.append(q)
            except OSError:
                pass
        if r.random() < 0.5 and os.path.isdir(f"{h.home}/{top}"):
            h.age(top, r.choice(CLEAN_DAYS))
    return made


def projects(h, r):
    made = []
    for _ in range(r.randint(1, 5)):
        top = r.choice(["dev", "Projects", "work", "code/deep", "GitHub", "src"]) + "/" + r.choice(NAMES)
        marks = ["package.json", "pyproject.toml", "pubspec.yaml", "Cargo.toml", "go.mod", "Makefile", "requirements.txt"]
        for m in r.sample(marks, r.randint(0, 3)):
            h.put(f"{top}/{m}")
        if r.random() < 0.4:
            sub = r.choice(["app", "lib", "web/site", "a/b/c"])
            h.put(f"{top}/{sub}/{r.choice(marks)}")
            top = r.choice([top, f"{top}/{sub}"])
        for _ in range(r.randint(1, 5)):
            k = r.choice([".next/cache/webpack/x", ".next/cache/x", "__pycache__/m.cpython-312.pyc", "__pycache__/m.txt", ".dart_tool/x", ".dart_tool/package_config.json", "build/x", "build/app/y", "node_modules/a/__pycache__/m.pyc", "deep/er/__pycache__/m.pyc", ".venv/lib/__pycache__/m.pyc", "target/x", ".next/server/x", "pkg/.next/cache/x"])
            h.put(f"{top}/{k}", r.choice(CLEAN_DAYS))
            made.append(f"{top}/{k}")
            if r.random() < 0.3:
                h.age(os.path.dirname(f"{top}/{k}"), r.choice(CLEAN_DAYS))
        if r.random() < 0.4:
            git = ["/usr/bin/git", "-c", "user.name=a", "-c", "user.email=a@b", "-C", f"{h.home}/{top}"]
            for w in (["init", "-q"], ["add", "-f", r.choice([".", "package.json"])], ["commit", "-qm", "x"]):
                subprocess.run(git + w, capture_output=True, env={"HOME": h.home, "PATH": "/usr/bin:/bin"})
    return made


def clean_home(h, r):
    if r.random() < 0.5:
        made = projects(h, r)
        if r.random() < 0.5:
            return change(h, r, made)
    if r.random() < 0.6:
        made = library(h, r)
        if made and r.random() < 0.6:
            return change(h, r, made)
    return change(h, r, build_places(h, r))


def build_places(h, r):
    picked = r.sample(sorted(GROUPS), r.randint(4, 14))
    made = []
    for g in picked:
        for f in r.sample(GROUPS[g], min(len(GROUPS[g]), r.randint(1, 6))):
            for _ in range(r.randint(1, 4)):
                p = fill(r, f[2])
                try:
                    if f[3] == "f" or r.random() < 0.35:
                        h.put(p, r.choice(CLEAN_DAYS))
                        made.append(p)
                    else:
                        for _ in range(r.randint(1, 3)):
                            q = p + "/" + "/".join(r.choice(NAMES) for _ in range(r.randint(1, 2)))
                            h.put(q, r.choice(CLEAN_DAYS))
                            made.append(q)
                        h.age(p, r.choice(CLEAN_DAYS))
                except OSError:
                    pass
    for p in made:
        up = os.path.dirname(p)
        while up.count("/") > 1 and r.random() < 0.4:
            try:
                h.age(up, r.choice(CLEAN_DAYS))
            except OSError:
                pass
            up = os.path.dirname(up)
    return made


def change(h, r, made):
    if r.random() < 0.7:
        os.makedirs(f"{h.home}/Library/Containers/com.zq.none/Data", exist_ok=True)
    if r.random() < 0.35:
        for p in r.sample(made, min(2, len(made))):
            parts = p.split("/")
            to = "/".join(parts[:r.randint(min(3, len(parts)), len(parts))])
            full = f"{h.home}/{to}"
            if not os.path.lexists(full) or to.count("/") < 1:
                continue
            away = f"{h.home}/away{r.randint(0, 9999)}"
            os.rename(full, away)
            os.symlink(away, full)
    if r.random() < 0.35:
        for p in r.sample(made, min(2, len(made))):
            d = os.path.dirname(f"{h.home}/{p}")
            if os.path.isdir(d) and not os.path.islink(d) and d.count("/") > h.home.count("/") + 2:
                h.shut.append(d)
        for d in h.shut:
            os.chmod(d, r.choice([0, 0o444, 0o111, 0o555]))
    if r.random() < 0.35:
        lines = []
        for p in r.sample(made, min(3, len(made))):
            parts = p.split("/")
            x = "~/" + "/".join(parts[:r.randint(2, max(2, len(parts)))])
            if r.random() < 0.4:
                x = x[:-1] + "*"
            lines.append(x)
        keep(h, *lines, tool="mole")
    if r.random() < 0.2:
        h.env[r.choice(["XDG_CACHE_HOME", "CARGO_HOME", "COREPACK_HOME", "RUSTUP_HOME", "MISE_CACHE_DIR", "GRADLE_USER_HOME", "npm_config_cache", "PIP_CACHE_DIR", "UV_CACHE_DIR"])] = f"{h.home}/{r.choice(['.cache', '.cargo', 'moved', '.cache/uv'])}"
    return made


def close(h):
    for p in sorted(h.shut, key=len):
        os.chmod(p, 0o755)
    h.shut = []
    h.close()


def clean_one(seed):
    r = random.Random(seed)
    h = Home()
    try:
        clean_home(h, r)
        if KIND == "clean-password":
            os.makedirs(f"{h.home}/disk", exist_ok=True)
            open(f"{h.home}/disk/.hemorrhage-test", "w").close()
            with open(f"{h.home}/bin/sudo", "w") as f:
                f.write(SUDO)
            os.chmod(f"{h.home}/bin/sudo", 0o755)
            os.makedirs(f"{h.root}/first")
            os.symlink(f"{h.home}/bin/sudo", f"{h.root}/first/sudo")
        before = files_in([f"{h.home}/{n}" for n in os.listdir(h.home)], h.home)
        theirs, late, code = moles_list(h)
        ours = files_in(h.listed(), h.home) & before
        allowed = files_in(theirs, h.home)
        more = sorted(p[len(h.home) + 1:] for p in ours - allowed if not inside(p, late))
        if more:
            log = f"{LOGS}/{seed}.txt"
            open(log, "w").write("\n".join(["MORE"] + more + ["SHUT"] + h.shut + ["ENV", str(h.env), "KEEP", words_of(f"{h.home}/.config/mole/whitelist"), "LOG", words_of(f"{h.home}/Library/Logs/mole/mole_debug_session.log")]))
        return seed, len(ours), len(allowed), len(allowed - ours), more
    except Exception as e:
        return seed, -1, -1, -1, [f"broken: {type(e).__name__} {e}"[:200]]
    finally:
        close(h)


DAYS = [0, 0.5, 3, 6.5, 7.5, 9, 30, 100, 400]
OLD = [7.5, 9, 30, 100, 400]
KINDS = ["node_modules", "target", "build", "dist", "venv", ".venv", ".pytest_cache", ".mypy_cache", ".tox", ".nox", ".ruff_cache", ".gradle", ".terragrunt-cache", "__pycache__", ".next", ".nuxt", ".output", "vendor", "bin", "obj", ".turbo", ".parcel-cache", ".dart_tool", ".zig-cache", "zig-out", ".angular", ".svelte-kit", ".astro", "coverage", "DerivedData", "Pods", ".cxx", ".expo", ".build", "out", "node_modules", "target", ".build", "bin", "vendor"]
MARKS = ["package.json", "Cargo.toml", "go.mod", "pyproject.toml", "requirements.txt", "pom.xml", "build.gradle", "Gemfile", "composer.json", "pubspec.yaml", "Package.swift", "Makefile", "build.zig", "app.csproj", "README"]
CARGO = b"Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by cargo.\n"
SWIFT = b"Signature: 8a477f597d28d172789f06886806bc55\n# This file is a cache directory tag created by Swift Package Manager.\n"


def write(h, p, body, days=100):
    q = h.put(p, days)
    open(q, "wb").write(body)
    os.utime(q, (NOW - days * DAY,) * 2)


def touch_all(h, p, r):
    for d, sub, _ in os.walk(f"{h.home}/{p}", topdown=False):
        t = NOW - r.choice(OLD if r.random() < 0.85 else DAYS) * DAY
        os.utime(d, (t, t))


def artifact(h, r, top):
    k = r.choice(KINDS)
    p = f"{top}/{k}"
    d = OLD if r.random() < 0.8 else DAYS
    if os.path.lexists(f"{h.home}/{p}"):
        return p
    for _ in range(r.randint(1, 3)):
        h.put(f"{p}/{r.choice(['x', 'a/x', 'lib/y', '.cache/z', 'b/c/d', 'Debug/x', 'Release/x', '.DS_Store'])}", r.choice(d))
    if k == "node_modules" and r.random() < 0.8:
        lock, rec = r.choice([("package-lock.json", ".package-lock.json"), ("npm-shrinkwrap.json", ".package-lock.json"), ("pnpm-lock.yaml", ".modules.yaml"), ("yarn.lock", ".yarn-integrity"), ("yarn.lock", ".modules.yaml")])
        h.put(f"{top}/package.json")
        h.put(f"{top}/{lock}")
        h.put(f"{p}/{rec}", r.choice([7.2, 7.4, 100]))
    if k in ("bin", "obj") and r.random() < 0.7:
        h.put(f"{top}/tool.{r.choice(['csproj', 'fsproj', 'vbproj', 'sln'])}")
    if k == "vendor" and r.random() < 0.6:
        h.put(f"{top}/{r.choice(['composer.json', 'go.mod', 'config/application.rb'])}")
    if k in (".build", "out", "target") and r.random() < 0.7:
        write(h, f"{p}/CACHEDIR.TAG", r.choice([CARGO, SWIFT, SWIFT, b"Signature: other\n"]))
        if r.random() < 0.6:
            for o in r.sample(["arm64-apple-macosx", "x86_64-apple-macosx", "index-build/arm64-apple-macosx", "index-build/checkouts/z", "checkouts/a", "repositories/b", "out", "debug/build"], 4):
                h.put(f"{p}/{o}/x", r.choice(d))
    x = r.random()
    if x < 0.06:
        h.put(f"{p}/deploy/me-keypair.json")
    elif x < 0.10:
        h.put(f"{p}/deep/.git/HEAD")
    elif x < 0.14:
        h.put(f"{p}/{r.choice(['Cargo.toml', 'go.mod', 'pom.xml', 'package.json'])}")
    elif x < 0.18:
        h.put(f"{p}/{r.choice(KINDS)}/n")
    elif x < 0.21:
        h.put(f"{p}/shut/n")
        h.shut.append(f"{h.home}/{p}/shut")
    elif x < 0.24:
        h.link("/usr/share", f"{p}/lnk")
    touch_all(h, p, r)
    if r.random() < 0.08:
        away = f"{h.home}/away{r.randint(0, 99999)}"
        os.rename(f"{h.home}/{p}", away)
        os.symlink(away, f"{h.home}/{p}")
    return p


def purge_home(h, r):
    made, tops = [], []
    for _ in range(r.randint(2, 7)):
        root = r.choice(["dev", "Projects", "work", "GitHub", "www", "Downloads", "Documents", "code", "stuff", "Dropbox", ".hidden"])
        top = "/".join([root] + [r.choice(["app", "Two words", "lib", "x", "Site", "node_modules", "build", "deep"]) for _ in range(r.choice([0, 1, 1, 1, 2, 2, 3, 5]))])
        if os.path.lexists(f"{h.home}/{top}") and not os.path.isdir(f"{h.home}/{top}"):
            continue
        for m in r.sample(MARKS, r.randint(0, 3)):
            h.put(f"{top}/{m}", r.choice(DAYS))
        tops.append(top)
        for _ in range(r.randint(1, 5)):
            try:
                made.append(artifact(h, r, top))
            except OSError:
                pass
        if r.random() < 0.35:
            git = ["/usr/bin/git", "-c", "user.name=a", "-c", "user.email=a@b", "-C", f"{h.home}/{top}"]
            if r.random() < 0.7:
                write(h, f"{top}/.gitignore", ("\n".join(r.sample(sorted(set(KINDS)), 25)) + "\n").encode())
            for w in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"]):
                subprocess.run(git + w, capture_output=True, env={"HOME": h.home, "PATH": "/usr/bin:/bin"})
    if r.random() < 0.3 and made:
        lines = []
        for p in r.sample(made, min(2, len(made))):
            parts = p.split("/")
            lines.append("~/" + "/".join(parts[:r.randint(1, len(parts))]) + r.choice(["", "", "/x", "*", "/"]))
        keep(h, *lines, tool="mole")
    if r.random() < 0.4:
        folders(h, "mole", *["~/" + r.choice([t, t.split("/")[0]]) for t in r.sample(tops, min(len(tops), 2))])
    if r.random() < 0.3 and made:
        os.makedirs(f"{h.home}/Library/LaunchAgents", exist_ok=True)
        p = r.choice(made)
        up = os.path.dirname(p)
        job = r.choice([{"ProgramArguments": ["/bin/sh", f"{h.home}/{p}/bin/x"]}, {"Program": f"{h.home}/{up}/run.sh"}, {"ProgramArguments": [f"~/{up}/run.sh"]}, {"WorkingDirectory": f"{h.home}/{up}"}, {"EnvironmentVariables": {"PATH": f"/usr/bin:{h.home}/{p}/bin"}, "Program": "/bin/ls"}, {"ProgramArguments": ["/bin/sh", f"{h.home}//{up.upper()}/run.sh"]}])
        plistlib.dump(job, open(f"{h.home}/Library/LaunchAgents/zq.plist", "wb"))
    if r.random() < 0.3 and made:
        p = r.choice(made)
        up = os.path.dirname(p)
        where = f"{h.home}/{os.path.dirname(up)}" if os.path.dirname(up) else h.home
        name = os.path.basename(up)
        kind = r.randint(0, 6)
        run = lambda args, cwd: h.running.append(subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(900)", *args], cwd=cwd, stdout=subprocess.DEVNULL))
        if kind == 0:
            run([], f"{h.home}/{up}")
        elif kind == 1:
            run([name], where)
        elif kind == 2:
            run([f"--prefix={name}"], where)
        elif kind == 3:
            run([f"{h.home}/{up}/server.js"], "/")
        elif kind == 4:
            run([f"sync {h.home}/{p}\nsleep 5"], "/")
        elif kind == 5:
            run([f"./{name}/x.js"], where)
        else:
            f = open(next((f"{d}/{n[0]}" for d, _, n in os.walk(f"{h.home}/{p}") if n), "/dev/null"))
            h.held = f
            h.running.append(subprocess.Popen(["/bin/sleep", "900"], stdin=f, cwd="/"))
    for d in h.shut:
        os.chmod(d, 0)


def purge_one(seed):
    r = random.Random(seed)
    h = Home()
    try:
        purge_home(h, r)
        time.sleep(0.2 if h.running else 0)
        os.makedirs(f"{h.root}/tmp", exist_ok=True)
        env = {"HOME": h.home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR": f"{h.root}/tmp", "TERM": "xterm-256color", "USER": os.environ["USER"], "LANG": "en_US.UTF-8", "MO_DEBUG": "1"}
        m = subprocess.run(["/bin/bash", MOLE, "purge", "--dry-run", "--yes", "--include-empty"], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", cwd="/", timeout=400)
        theirs = set(re.findall(r"Would remove:\s+\* (/.*?), [\d.]+[KMGT]?B, ", m.stderr))
        g = subprocess.run([BIN, "purge", "--json", "--include-empty"], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, cwd="/", timeout=100)
        all_ours = json.loads(g.stdout)["items"] if g.stdout.strip() else []
        ours = {i["path"] for i in all_ours if time.time() - i["changed"] >= 7 * DAY}
        cut = lambda s: sorted(p[len(h.home) + 1:] for p in s)
        more, less = cut(ours - theirs), cut(theirs - ours)
        if more or less:
            log = f"{LOGS}/{seed}.txt"
            tree = subprocess.run(["/usr/bin/find", h.home, "-not", "-path", "*/.git/*", "-ls"], capture_output=True, text=True, errors="replace").stdout.replace(h.home, "~")
            ran = [p.args[4:] for p in h.running]
            open(log, "w").write("\n".join(["MORE"] + more + ["LESS"] + less + ["RUNNING", str(ran), "KEEP", words_of(f"{h.home}/.config/mole/whitelist"), "PATHS", words_of(f"{h.home}/.config/mole/purge_paths"), "TREE", tree, "MOLE", m.stdout[-3000:], m.stderr.replace(h.home, "~")]))
        return seed, len(ours), len(theirs), len(less), more
    except Exception as e:
        return seed, 0, 0, 0, [f"broken: {type(e).__name__} {e}"[:200]]
    finally:
        for p in h.shut:
            os.chmod(p, 0o755)
        h.shut = []
        h.close()

start = time.time()
one = purge_one if KIND == "purge" else clean_one
total, again, bad = [0, 0, 0], [], 0
extra = Home()
if KIND == "clean-busy":
    r = random.Random(SEED)
    for a in r.sample(sorted({a for f in ROWS for a in f[5].split(",") if a}), 25):
        if a[0] in "@#":
            extra.says(a[1:])
        elif "/" not in a:
            extra.program(a)
    time.sleep(0.5)
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    for seed, a, b, c, more in pool.map(one, range(SEED, SEED + N)):
        total = [total[0] + a, total[1] + b, total[2] + c]
        if more:
            again.append(seed)
for s in again:
    seed, a, b, c, more = one(s)
    if more:
        bad += 1
        print(f"{seed}: ours {a}, Mole {b}, only hemorrhage would delete " + "; ".join(more[:5]), flush=True)
stopped = sum(p.poll() is not None for p in extra.running)
extra.close()
shutil.rmtree(TOOLS)
what = "folders" if KIND == "purge" else "files"
if stopped:
    print(f"{stopped} stand-in programs stopped early, so this run doesn't count")
print(f"{KIND}: {N} homes from {SEED}, {bad} where hemorrhage would delete more, {what}: ours {total[0]}, Mole {total[1]}, only Mole {total[2]} ({time.time() - start:.0f} s)")
print(f"details: {LOGS}" if bad else "nothing here is deleted that Mole would keep")
if not bad:
    shutil.rmtree(LOGS)
sys.exit(1 if bad or stopped else 0)
