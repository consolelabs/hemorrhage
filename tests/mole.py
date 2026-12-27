import json, os, re, subprocess, sys, time

if len(sys.argv) < 3:
    sys.exit("usage: python3 tests/mole.py ./hemorrhage MOLE_FOLDER [rule names]\npreviews only: nothing is deleted, every home is made up")
MOLE = os.path.join(os.path.abspath(sys.argv[2]), "mole")
if not os.path.isfile(MOLE):
    sys.exit(f"no mole program in {sys.argv[2]}")
WANT = sys.argv[3:]
here = os.path.dirname(os.path.abspath(__file__))
source = open(f"{here}/rules.py").read().split("\ndef one(name):")[0].replace("sleep(60)", "sleep(900)")
exec(source)


def words_of(path):
    return open(path, errors="replace").read() if os.path.isfile(path) else ""


def moles_list(h):
    env = {"HOME": h.home, "PATH": f"{h.root}/first:{h.home}/tools:/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR": f"{h.root}/tmp", "TERM": "xterm-256color", "USER": os.environ.get("USER", ""), "LANG": "en_US.UTF-8"} | h.env
    os.makedirs(f"{h.root}/tmp", exist_ok=True)
    os.makedirs(f"{h.root}/first", exist_ok=True)
    with open(f"{h.root}/first/getconf", "w") as f:
        f.write('#!/bin/sh\ncase "$1" in DARWIN_USER_TEMP_DIR) echo "$TMPDIR/" ;; DARWIN_USER_CACHE_DIR) echo "$TMPDIR/../C/" ;; *) exec /usr/bin/getconf "$@" ;; esac\n')
    os.chmod(f"{h.root}/first/getconf", 0o755)
    r = subprocess.run(["/bin/bash", MOLE, "clean", "--dry-run", "--debug"], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", cwd="/", timeout=600)
    base = env["HOME"]
    listed = [re.sub(r"  # .*$", "", l) for l in words_of(f"{base}/.config/mole/clean-list.txt").split("\n") if l.startswith("/")]
    late = re.findall(r"budget exhausted, keep: (\S.*)", r.stdout + r.stderr + words_of(f"{base}/Library/Logs/mole/mole_debug_session.log"))
    return [os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p)) for p in listed], late, r.returncode


def files_in(paths, home):
    out = set()
    for p in paths:
        if not p.startswith(f"{home}/"):
            continue
        if os.path.isdir(p) and not os.path.islink(p):
            for d, folders, names in os.walk(p):
                out |= {f"{d}/{n}" for n in names} | {f"{d}/{n}" for n in folders if os.path.islink(f"{d}/{n}")}
        elif os.path.lexists(p):
            out.add(p)
    return out


OWN_COMMAND = {"bun_that_answers": ".bun/install/cache"}


def inside(path, tops):
    return any(path == t or path.startswith(f"{t}/") for t in tops)


def compare(name):
    h = Home()
    try:
        (CASES | BUSY)[name](h)
        if h.fails:
            return "skip", ["its settings can't be read, so hemorrhage stops"]
        time.sleep(0.3 if h.running else 0)
        before = files_in([f"{h.home}/{n}" for n in os.listdir(h.home)], h.home)
        theirs, late, code = moles_list(h)
        if any(p.poll() is not None for p in h.running) or not theirs and code:
            return "FAIL", ["the comparison did not run"]
        allowed = files_in(theirs, h.home)
        ours = files_in(h.listed(), h.home) & before
        run = f"{h.home}/{OWN_COMMAND[name]}" if name in OWN_COMMAND else ""
        more = sorted(p for p in ours - allowed if not inside(p, late + [run] * bool(run)))
        less = sorted(p for p in h.stays if inside(f"{h.home}/{p}", theirs))
        lines = [f"hemorrhage {len(ours)}, Mole {len(allowed)}"] + ([f"Mole empties {OWN_COMMAND[name]} with the tool's own command"] if run else [])
        lines += [f"only hemorrhage would delete {p[len(h.home) + 1:]}" for p in more] + [f"only Mole would delete {p}" for p in less]
        return "FAIL" if more else "ok", lines
    finally:
        h.close()


def show(name, got):
    print(f"{got[0]:6} {name}: " + "\n         ".join(got[1]), flush=True)
    return got[0] == "FAIL"


start = time.time()
quiet = [n for n in CASES if not WANT or n in WANT]
alone = [n for n in BUSY if not WANT or n in WANT]
bad = 0
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for name, got in zip(quiet, pool.map(compare, quiet)):
        if got[0] == "FAIL":
            alone.insert(0, name)
        else:
            show(name, got)
for name in alone:
    bad += show(name, compare(name))
shutil.rmtree(TOOLS)
print(f"{bad} rules delete more than Mole" if bad else "nothing here is deleted that Mole would keep", f"({time.time() - start:.0f} s)")
sys.exit(1 if bad else 0)
