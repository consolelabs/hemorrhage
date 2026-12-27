import concurrent.futures, json, os, shutil, socket, sqlite3, subprocess, sys, tempfile, time

BIN = os.path.abspath(sys.argv[1])
DAY = 86400
NOW = time.time()
CASES, BUSY = {}, {}
TOOLS = tempfile.mkdtemp(prefix="hemorrhage-tool-")
SLEEPER = f"{TOOLS}/sleeper"
subprocess.run(["/usr/bin/cc", "-x", "c", "-", "-o", SLEEPER], input="#include <unistd.h>\nint main(void) { sleep(60); return 0; }\n", text=True, check=True)


def case(f):
    CASES[f.__name__] = f
    return f


def busy(f):
    BUSY[f.__name__] = f
    return f


class Home:
    def __init__(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="hemorrhage-rules-"))
        self.home = f"{self.root}/home"
        self.goes, self.stays, self.env, self.running, self.shut, self.fails = [], [], {}, [], [], False
        for d in ("Library/Application Support", "Library/Caches", ".config", "bin"):
            os.makedirs(f"{self.home}/{d}")

    def put(self, path, days=100.0, size=4096):
        p = f"{self.home}/{path}"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b"x" * size)
        os.utime(p, (NOW - days * DAY,) * 2)
        return p

    def age(self, path, days):
        os.utime(f"{self.home}/{path}", (NOW - days * DAY,) * 2, follow_symlinks=False)

    def link(self, to, path):
        p = f"{self.home}/{path}"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        os.symlink(to, p)

    def go(self, *paths, days=100.0):
        for p in paths:
            self.put(p, days)
            self.goes.append(p)

    def stay(self, *paths, days=100.0):
        for p in paths:
            self.put(p, days)
            self.stays.append(p)

    def program(self, name, *args, cwd=None):
        p = f"{self.home}/bin/{name}"
        if not os.path.exists(p):
            shutil.copy(SLEEPER, p)
        self.running.append(subprocess.Popen([p, *args], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

    def says(self, *words):
        self.running.append(subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)", *words], stdout=subprocess.DEVNULL))

    def listed(self):
        env = {"HOME": self.home, "PATH": f"{self.home}/tools:/usr/bin:/bin", "TMPDIR": f"{self.root}/tmp"} | self.env
        r = subprocess.run([BIN, "clean", "--json", "--all"], text=True, capture_output=True, timeout=50, stdin=subprocess.DEVNULL, env=env, cwd="/")
        if self.fails:
            return [] if r.returncode and "nothing was touched" in r.stderr + r.stdout else [self.home]
        return [p.rstrip("/") for i in json.loads(r.stdout)["items"] for p in i["paths"]]

    def close(self):
        for p in self.running:
            p.kill()
            p.wait()
        for p in self.shut:
            os.chmod(p, 0o755)
        shutil.rmtree(self.root)


@case
def ages(h):
    c = "Library/Application Support/CrashReporter"
    h.go(f"{c}/a.crash", days=31.1)
    h.stay(f"{c}/b.crash", days=30.5)
    a = ".local/share/cursor-agent"
    h.go(f"{a}/x.log", f"{a}/1/2/3/4/x.log", days=8.1)
    h.stay(f"{a}/y.log", days=7.5)
    h.stay(f"{a}/1/2/3/4/5/x.log", days=30)


@case
def ties(h):
    r = "Library/Developer/Xcode/iOS DeviceSupport"
    for n, d in (("new", 1), ("b", 5), ("c", 5), ("d", 5), ("old", 9)):
        h.put(f"{r}/{n}/x")
        h.age(f"{r}/{n}", d)
        (h.goes if n == "old" else h.stays).append(f"{r}/{n}/x")


@case
def device_count(h):
    h.env["MOLE_XCODE_DEVICE_SUPPORT_KEEP"] = "3"
    r = "Library/Developer/Xcode/iOS DeviceSupport"
    for n in range(1, 6):
        h.put(f"{r}/{n}/x")
        h.age(f"{r}/{n}", n)
        (h.goes if n > 3 else h.stays).append(f"{r}/{n}/x")


@case
def agents_stay_without_a_password(h):
    v = ".local/share/claude/versions"
    for i, n in enumerate(("2.0.4", "2.0.3", "2.0.2", "2.0.1")):
        h.stay(f"{v}/{n}", days=10 + i)
    h.link(f"{h.home}/{v}/2.0.4", ".local/bin/claude")


@case
def corepack(h):
    h.go(".cache/node/corepack/v1/pnpm/x", ".cache/node/corepack/lastKnownGood.json")


@case
def corepack_installed(h):
    h.go(".cache/node/corepack/v1/pnpm/x")
    h.stay(".cache/node/corepack/lastKnownGood.json")
    p = h.put("tools/corepack")
    os.chmod(p, 0o755)


@case
def moved_homes(h):
    h.env |= {"CARGO_HOME": f"{h.home}/.cargo2", "RUSTUP_HOME": f"{h.home}/.rustup2", "COREPACK_HOME": f"{h.home}/.corepack2", "MISE_CACHE_DIR": f"{h.home}/.mise2"}
    h.stay(".cargo/registry/cache/a/x", ".rustup/downloads/x", ".cache/node/corepack/v1/x", "Library/Caches/mise/x")


@case
def usual_homes(h):
    h.go(".cargo/registry/cache/a/x", ".rustup/downloads/x", "Library/Caches/mise/x", ".bun/install/cache/x", "Library/Application Support/pyinstaller/bincache00/x")


@case
def linked_items(h):
    h.go("Library/Caches/com.zqtest.a/x")
    h.put("elsewhere/x")
    h.link(f"{h.home}/elsewhere", "Library/Application Support/pyinstaller/bincache9")
    h.link("/nowhere/at/all", "Library/Caches/com.zqtest.dead")
    h.link("/Applications", "Library/Caches/com.zqtest.apps")
    h.link(f"{h.home}/elsewhere", ".local/share/NuGet/v3-cache")
    h.stays += ["elsewhere/x", "Library/Application Support/pyinstaller/bincache9", "Library/Caches/com.zqtest.dead", "Library/Caches/com.zqtest.apps", ".local/share/NuGet/v3-cache"]


def keep(h, *lines, tool="hemorrhage"):
    d = f"{h.home}/.config/{tool}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/whitelist", "w").write("".join(f"{x}\n" for x in lines))


def script(h, path, text):
    p = h.put(path)
    open(p, "w").write("#!/bin/sh\n" + text)
    os.chmod(p, 0o755)


@case
def keep_list_defaults_stay(h):
    keep(h, "~/Library/Caches/com.zqtest.mine")
    h.stay("Library/Caches/com.zqtest.mine/x", "Library/Caches/tlrc/x", ".gradle/caches/build-cache-1/x", ".gradle/daemon/8/x")
    h.go("Library/Caches/com.zqtest.other/x")


@case
def keep_list_replaced_by_mole(h):
    keep(h, "~/Library/Caches/com.zqtest.mine", tool="mole")
    h.stay("Library/Caches/com.zqtest.mine/x")
    h.go("Library/Caches/tlrc/x")


@case
def keep_list_dead_link(h):
    h.fails = True
    h.stay("Library/Caches/com.zqtest.a/x")
    h.link("/nowhere/at/all", ".config/mole")


@case
def keep_list_locked(h):
    h.fails = True
    h.stay("Library/Caches/com.zqtest.a/x")
    keep(h, "~/Library/Caches/com.zqtest.a", tool="mole")
    h.shut.append(f"{h.home}/.config/mole")
    os.chmod(f"{h.home}/.config/mole", 0)


@case
def keep_list_through_a_link(h):
    os.symlink(h.home, f"{h.root}/other")
    h.env["HOME"] = f"{h.root}/other"
    keep(h, f"{h.root}/other/Library/Caches/com.zqtest.a", tool="mole")
    h.stay("Library/Caches/com.zqtest.a/x")
    h.go("Library/Caches/com.zqtest.b/x")


@case
def keep_list_signs(h):
    keep(h, r"~/Library/Caches/My\ App*", "~/Library/Caches/[!A-Z]oo.x", "~/Library/Caches/v[[:digit:]]*")
    h.stay("Library/Caches/My App 1/x", "Library/Caches/foo.x/x", "Library/Caches/v2.z/x")
    h.go("Library/Caches/com.zqtest.b/x")


def project(h, path):
    h.put(f"{path}/package.json")
    h.put(f"{path}/.next/cache/a/x")
    return f"{path}/.next/cache/a/x"


def folders(h, tool, *lines):
    d = f"{h.home}/.config/{tool}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/purge_paths", "w").write("".join(f"{x}\n" for x in lines))


@case
def project_folders_only_shrink(h):
    folders(h, "mole", "~/work/site")
    folders(h, "hemorrhage", "~/work")
    h.goes.append(project(h, "work/site"))
    h.stays.append(project(h, "work/other"))


@case
def project_folders_of_our_own(h):
    folders(h, "hemorrhage", "~/Dropbox/app", "~/work/site")
    h.goes.append(project(h, "work/site"))
    h.stays += [project(h, "Dropbox/app"), project(h, "work/other")]


@case
def project_folders_unknown(h):
    h.link("/nowhere/at/all", ".config/mole/purge_paths")
    h.stays.append(project(h, "work/site"))


@case
def project_worktrees_behind_a_link(h):
    keep(h, "~/.claude/worktrees")
    folders(h, "mole", "~/.claude/worktrees", "~/work")
    h.stays.append(project(h, "dots/claude/worktrees/a"))
    h.goes.append(project(h, "work/b"))
    h.link(f"{h.home}/dots/claude", ".claude")


@case
def project_databases_and_models(h):
    project(h, "work/a")
    h.goes.append("work/a/.next/cache/a/x")
    h.stay("work/a/.next/cache/cache.sqlite", "work/a/.next/cache/com.apple.e5rt.e5bundlecache/x")


@case
def project_output_as_folder(h):
    folders(h, "mole", "~/work/a/.next")
    h.put("work/a/package.json")
    h.stay("work/a/.next/server/__pycache__/x.pyc")


@case
def unreadable_cursor_logs(h):
    a = ".local/share/cursor-agent"
    h.stay(f"{a}/x.log", f"{a}/1/x.log", f"{a}/2/x.log")
    h.shut.append(f"{h.home}/{a}/2")
    os.chmod(f"{h.home}/{a}/2", 0)


@case
def unreadable_app_cache(h):
    c = "Library/Containers/com.zqtest.a/Data/Library/Caches"
    h.stay(f"{c}/one/x", f"{c}/two/x", "Library/Group Containers/group.com.zqtest.b/Library/Caches/one/x", "Library/Group Containers/group.com.apple.coreservices.useractivityd/shared-pasteboard/a")
    h.shut.append(f"{h.home}/{c}/two")
    os.chmod(f"{h.home}/{c}/two", 0)


@case
def caches_stop_at_a_locked_folder(h):
    h.go("Library/Caches/com.zqtest.a/x")
    h.stay("Library/Caches/com.zqtest.b/x", "Library/Caches/com.zqtest.c/x")
    h.shut.append(f"{h.home}/Library/Caches/com.zqtest.b")
    os.chmod(f"{h.home}/Library/Caches/com.zqtest.b", 0)


@case
def updates_in_a_locked_folder(h):
    u = "Library/Caches/zqtest-updater"
    h.stay(f"{u}/installer.zip", f"{u}/pending/temp-a.zip")
    h.shut.append(f"{h.home}/{u}/pending")
    os.chmod(f"{h.home}/{u}/pending", 0)


@case
def deno_behind_a_link(h):
    h.stay("Library/Caches/shared.zqtest/deno/x")
    h.go("Library/Caches/com.zqtest.a/x")
    h.link(f"{h.home}/Library/Caches/shared.zqtest/deno", "Library/Caches/deno")


@case
def corepack_moved_by_xdg(h):
    h.env["XDG_CACHE_HOME"] = f"{h.home}/.xdg"
    h.stay(".cache/node/corepack/v1/x")
    script(h, "tools/corepack", "exit 0\n")


@case
def bun_that_answers(h):
    h.go(".bun/install/cache/x")
    script(h, "tools/bun", 'case "$1" in --version) echo 1 ;; pm) echo "$HOME/.bun/install/cache" ;; esac\n')


@case
def bun_that_fails(h):
    h.stay(".bun/install/cache/x")
    script(h, "tools/bun", 'case "$1" in --version) echo 1 ;; *) exit 1 ;; esac\n')


@case
def app_support_marks(h):
    a = "Library/Application Support"
    h.go(f"{a}/zqtest one/Cache/x")
    h.put(f"{a}/zqtest one/GPUCache/x")
    h.stay(f"{a}/zqtest two/Cache/x", f"{a}/zqtest three/Cache/x")
    h.link("/nowhere/at/all", f"{a}/zqtest two/GPUCache")
    h.put(f"{a}/zqtest three/GPUCache/x")
    h.put(f"{a}/zqtest three/com.apple.e5rt.e5bundlecache/x")


@case
def emulator_folders(h):
    h.stay("Library/Logs/PCSX2.keep/x")
    keep(h, "~/Library/Logs/PCSX2.keep", "~/Library/Logs/PCSX2/keep", "~/Library/Caches/net.rpcs3.rpcs3/keep")
    h.stay("Library/Logs/PCSX2/a", "Library/Logs/PCSX2/keep", "Library/Caches/net.rpcs3.rpcs3/a", "Library/Caches/net.rpcs3.rpcs3/keep")


@case
def feishu_links(h):
    c = "Library/Containers/com.bytedance.macos.feishu/Data/Library/Caches"
    h.put("elsewhere/x")
    h.link(f"{h.home}/elsewhere", f"{c}/lnk")
    h.stays += [f"{c}/lnk", "elsewhere/x"]


@case
def trash_links(h):
    h.go(".Trash/plain/x")
    h.link("/nowhere/at/all", ".Trash/dead")
    h.goes.append(".Trash/dead")
    h.link(f"{h.home}/.Trash/loop", ".Trash/loop")
    h.link("/private/var/root/secret", ".Trash/boss")
    h.link("/System/Library", ".Trash/system")
    h.stays += [".Trash/loop", ".Trash/boss", ".Trash/system"]


@case
def desktop_versions_behind_a_link(h):
    r = "Library/Application Support/Claude"
    for i, n in enumerate(("2.0.3", "2.0.2", "2.0.1")):
        h.stay(f"{r}/claude-code-vm/{n}/x", days=10 + i)
    h.put("elsewhere/2.0.1/x")
    h.link(f"{h.home}/elsewhere", f"{r}/claude-code")
    open(f"{h.home}/{r}/claude-code-vm/.sdk-version", "w").write("2.0.3\n")


@case
def desktop_versions_locked(h):
    r = "Library/Application Support/Claude/claude-code"
    h.put(f"{r}/2.0.1/x")
    h.shut.append(f"{h.home}/{r}")
    os.chmod(f"{h.home}/{r}", 0)
    h.go(".npm/_cacache/x", ".bundle/cache/x")
    h.stay(".cache/prisma/x", ".composer/cache/x")


@case
def workspace_of_an_installed_app(h):
    h.stay("Library/Application Support/Claude/vm_bundles/a.bundle/x")
    h.put("Library/LaunchAgents/com.anthropic.claudefordesktop.plist")


@busy
def xcode_holds_the_mobile_caches(h):
    h.stay(".expo/expo-go/x", ".cache/swift-package-manager/x", "Library/Developer/Xcode/UserData/IB Support/x")
    h.go(".android/cache/x", ".android/build-cache/x")
    h.program("XCBBuildService")


@busy
def xcode_without_designs(h):
    h.go(".expo/expo-go/x", ".android/cache/x")
    h.program("XCBBuildService")


@busy
def simulator_holds_the_mobile_caches(h):
    r = "Library/Developer/CoreSimulator/Profiles/Runtimes/a/Contents/Resources/RuntimeRoot/System/Library/Caches"
    h.stay(f"{r}/x", ".expo/expo-go/x", ".android/cache/x", ".android/build-cache/x", ".cache/swift-package-manager/x")
    h.program("XCTRunner")


@busy
def names_inside_one_word(h):
    h.stay(".cache/node/corepack/v1/x")
    h.says("sh -c yarn build && true")


@busy
def profile_inside_one_word(h):
    a = "Library/Application Support"
    h.put(f"{a}/zqtest held/GPUCache/x")
    h.stay(f"{a}/zqtest held/Cache/x")
    h.says(f"sh -c /x/y --user-data-dir={h.home}/{a}/zqtest held --z")


@case
def open_in_other_letters(h):
    h.stay("Downloads/a.crdownload", "Downloads/b.crdownload", "Library/Caches/com.zqtest.linked/x")
    h.keep = open(f"{h.home}/downloads/A.CRDOWNLOAD", "rb")
    os.link(f"{h.home}/Downloads/b.crdownload", f"{h.home}/second")
    h.keep2 = open(f"{h.home}/second", "rb")
    h.put("elsewhere/x.db")
    h.link(f"{h.home}/elsewhere/x.db", "Library/Caches/com.zqtest.linked/x.db")
    h.keep3 = open(f"{h.home}/elsewhere/x.db", "rb")


HANDOFF = "Library/Group Containers/group.com.apple.coreservices.useractivityd/shared-pasteboard/a"


@case
def groups_stop_at_a_locked_folder(h):
    h.put("Library/Containers/com.zqtest.none/Data/x")
    h.stay("Library/Group Containers/group.zqtest.a/Library/Caches/x/shut/y", HANDOFF)
    h.go("Library/Caches/com.zqtest.free/x")
    h.shut.append(f"{h.home}/Library/Group Containers/group.zqtest.a/Library/Caches/x/shut")
    os.chmod(h.shut[-1], 0)


@case
def handoff_goes(h):
    h.put("Library/Containers/com.zqtest.none/Data/x")
    h.go(HANDOFF)


@case
def handoff_without_app_folders(h):
    h.stay(HANDOFF)


@case
def hidden_locked_app_cache(h):
    h.stay("Library/Containers/com.zqtest.a/Data/Library/Caches/.x/shut/y", HANDOFF)
    h.shut.append(f"{h.home}/Library/Containers/com.zqtest.a/Data/Library/Caches/.x/shut")
    os.chmod(h.shut[-1], 0o444)


@case
def python_caches_stop_together(h):
    for n in ("a", "b"):
        h.put(f"dev/{n}/pyproject.toml")
        h.put(f"dev/{n}/m.py")
        h.stay(f"dev/{n}/__pycache__/m.cpython-312.pyc")
    h.stay("dev/a/__pycache__/x/y")
    h.shut.append(f"{h.home}/dev/a/__pycache__/x")
    os.chmod(h.shut[-1], 0)


@case
def python_caches_stop_outside_our_folders(h):
    python_caches_stop_together(h)
    folders(h, "mole", "~/dev")
    folders(h, "hemorrhage", "~/dev/b")


@case
def python_caches_go(h):
    for n in ("a", "b"):
        h.put(f"dev/{n}/pyproject.toml")
        h.put(f"dev/{n}/m.py")
        h.go(f"dev/{n}/__pycache__/m.cpython-312.pyc")


@case
def desktop_versions_cant_be_entered(h):
    a = "Library/Application Support/Claude/claude-code"
    h.stay(f"{a}/1.0.1/x", f"{a}/1.0.2/x", ".composer/cache/x")
    h.shut.append(f"{h.home}/{a}")
    os.chmod(h.shut[-1], 0o444)


@case
def gradle_stops_together(h):
    h.stay(".gradle/notifications/8/x", ".gradle/workers/x/x", ".gradle/daemon/x")
    keep(h, tool="mole")
    h.shut.append(f"{h.home}/.gradle/daemon")
    os.chmod(f"{h.home}/.gradle/daemon", 0)


@case
def gradle_goes(h):
    h.go(".gradle/notifications/8/x", ".gradle/workers/x/x")


@case
def app_support_model_cache(h):
    a = "Library/Application Support/zqtest four"
    h.put(f"{a}/GPUCache/x")
    h.stay(f"{a}/Cache/com.apple.e5rt.e5bundlecache/x", f"{a}/Cache/other/x")


@case
def project_lists_dont_dig_deeper(h):
    folders(h, "mole", "~/work")
    folders(h, "hemorrhage", "~/work/a/dist/site", "~/work/b")
    h.stays += [project(h, "work/a/dist/site"), project(h, "work/a"), project(h, "work/bc")]
    h.goes.append(project(h, "work/b"))


@case
def project_folder_that_cant_be_read(h):
    h.goes.append(project(h, "work/a"))
    h.put("site/dist/priv/x")
    p = project(h, "site/zz")
    h.shut.append(f"{h.home}/site/dist/priv")
    os.chmod(f"{h.home}/site/dist/priv", 0)
    first = subprocess.run(["/usr/bin/find", f"{h.home}/site", "-maxdepth", "5", "-name", "package.json", "-print", "-quit"], capture_output=True)
    (h.stays if first.returncode else h.goes).append(p)


@case
def chat_stores_stop_together(h):
    a = "Library/Application Support"
    for n in ("one", "two"):
        h.stay(f"{a}/Notion/Partitions/{n}/Service Worker/CacheStorage/s/c/x")
    h.stay(f"{a}/LarkShell/aha/users/1/profile_explorer/Service Worker/CacheStorage/s/c/x", f"{a}/LarkInternational/iron/users/1/profile_main/Service Worker/CacheStorage/s/c/x")
    h.go(f"{a}/obsidian/Service Worker/CacheStorage/s/c/x")
    for p in (f"{h.home}/{a}/Notion/Partitions/two/Service Worker/CacheStorage", f"{h.home}/{a}/LarkInternational/iron/users/1/profile_main/Service Worker/CacheStorage/s"):
        h.shut.append(p)
        os.chmod(p, 0)


@case
def chat_stores_go(h):
    a = "Library/Application Support"
    h.go(f"{a}/Notion/Partitions/one/Service Worker/CacheStorage/s/c/x", f"{a}/LarkShell/aha/users/1/profile_explorer/Service Worker/CacheStorage/s/c/x")


@case
def video_editor(h):
    h.go("Movies/JianyingPro/User Data/Cache/recognize/x")


@busy
def bun_runs(h):
    h.stay(".bun/install/cache/x")
    h.program("bun")


@busy
def pyinstaller_runs(h):
    h.stay("Library/Application Support/pyinstaller/bincache00/x")
    h.says("-m", "PyInstaller")


@busy
def language_server_runs(h):
    h.stay("Library/Caches/typescript/5/x", ".cache/typescript/5/x")
    h.says("/x/bin/typescript-language-server", "--stdio")


@busy
def owner_runs(h):
    h.stay("Library/Caches/com.zqtest.paint/x", "Library/Caches/com.vendor.updater/x")
    h.go("Library/Caches/com.zqtest.idle/x")
    h.says("/Applications/Paint.app/com.zqtest.paint")
    h.program("vendor_updater")


@case
def codex_staging(h):
    r = ".codex/.tmp/marketplaces/.staging"
    h.stay(f"{r}/marketplace-add-a/x")
    h.age(f"{r}/marketplace-add-a", 40)
    h.stay("Library/Application Support/Codex/Crashpad/pending/x.dmp", days=40)


@case
def codex_runtimes(h):
    r = ".cache/codex-runtimes"
    alive = subprocess.run(["/bin/ps", "-axo", "comm=,args="], capture_output=True, text=True).stdout
    if any(w in alive for w in ("codex", "Codex", "ChatGPT")):
        h.stay(f"{r}/tmp-a/x")
    else:
        h.go(f"{r}/tmp-a/x")
    h.stay(f"{r}/tmp-node/dependencies/node/x")
    h.put("runtime.json")
    h.link(f"{h.home}/runtime.json", f"{r}/tmp-node/runtime.json")


@case
def codex_runtimes_kept(h):
    h.stay(".cache/codex-runtimes/tmp-a/x", ".cache/codex-runtimes/tmp-b/x")
    os.makedirs(f"{h.home}/.config/hemorrhage")
    open(f"{h.home}/.config/hemorrhage/whitelist", "w").write("~/.cache/codex-runtimes/tmp-b\n")


@case
def test_clones_kept(h):
    h.stay("Library/Developer/XCTestDevices/A/x", "Library/Developer/XCTestDevices/B/x")
    os.makedirs(f"{h.home}/.config/hemorrhage")
    open(f"{h.home}/.config/hemorrhage/whitelist", "w").write("~/Library/Developer/XCTestDevices/B\n")


@case
def mcp_profiles(h):
    r = "Library/Caches/ms-playwright-mcp"
    h.go(f"{r}/mcp-chrome-a/Default/Cache/x")
    h.stay(f"{r}/mcp-chrome-b/Default/Cache/x")
    h.put("elsewhere/x")
    h.link(f"{h.home}/elsewhere", f"{r}/mcp-chrome-b/Default/GPUCache")


@case
def desktop_versions(h):
    r = "Library/Application Support/Claude"
    for n in ("latest", "2.0.1", "2.0.2", "2.0.3"):
        h.stay(f"{r}/claude-code/{n}/x", f"{r}/claude-code-vm/{n}/x")
    open(f"{h.home}/{r}/claude-code-vm/.sdk-version", "w").write("latest\n")


@case
def unreadable(h):
    r = "Library/Application Support/CrashReporter"
    h.stay(f"{r}/a.crash", f"{r}/sub/b.crash")
    h.shut.append(f"{h.home}/{r}/sub")
    os.chmod(f"{h.home}/{r}/sub", 0)
    h.goes.append("Library/Caches/com.zqtest.fine/x")
    h.put("Library/Caches/com.zqtest.fine/x")


@case
def sockets_and_databases(h):
    h.go("Library/Caches/com.zqtest.plain/x")
    h.stay("Library/Caches/com.zqtest.sock/x", "Library/Caches/com.zqtest.data/x")
    s = socket.socket(socket.AF_UNIX)
    here = os.open(".", os.O_RDONLY)
    short = tempfile.mkdtemp(prefix="hs-", dir="/private/tmp")
    os.symlink(f"{h.home}/Library/Caches/com.zqtest.sock", f"{short}/d")
    s.bind(f"{short}/d/s")
    os.unlink(f"{short}/d")
    os.rmdir(short)
    os.close(here)
    h.keep = s
    d = sqlite3.connect(f"{h.home}/Library/Caches/com.zqtest.data/Cache.DB")
    d.execute("create table a (b)")
    d.commit()
    h.keep2 = d


def one(name):
    h = Home()
    try:
        (CASES | BUSY)[name](h)
        time.sleep(0.3 if h.running else 0)
        if any(p.poll() is not None for p in h.running):
            return name, ["a test program did not run"]
        got = h.listed()
        has = lambda p: any(f"{h.home}/{p}" == g or f"{h.home}/{p}".startswith(g + "/") for g in got)
        bad = [f"stayed: {p}" for p in h.goes if not has(p)] + [f"would go: {p}" for p in h.stays if has(p)]
        return name, bad
    finally:
        h.close()


with concurrent.futures.ThreadPoolExecutor(6) as pool:
    results = list(pool.map(one, CASES)) + list(pool.map(one, BUSY))
shutil.rmtree(TOOLS)
for name, bad in results:
    print("FAIL  " if bad else "ok    ", name.replace("_", " "), *bad, sep="  " if bad else "")
print(f"{sum(not b for _, b in results)} of {len(results)} rules pass")
sys.exit(any(b for _, b in results))
