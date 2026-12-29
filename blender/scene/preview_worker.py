"""One warm Blender of the preview pool (tools/pool.mjs starts it, never start it by hand).
Takes jobs from build/jobs_prev/, each in a factory-fresh file with fresh project modules, so it behaves like a cold start.
"""
import glob, io, json, os, runpy, sys, time, traceback
import bpy, numpy, mathutils, bmesh, math, random          # stay loaded between jobs
ROOT = os.environ.get("HOUSE_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))).replace("\\", "/"); JOBS = f"{ROOT}/build/jobs_prev"
A = sys.argv[sys.argv.index("--") + 1:]; ME, IDLE, MOST = A[0], float(A[1]), int(A[2])


class Tee(io.TextIOBase):
    def __init__(self, path): self.f = open(path, "w", encoding="utf-8", buffering=1)
    def write(self, s): self.f.write(s); return len(s)
    def flush(self):
        if not self.f.closed: self.f.flush()
    def writable(self): return True


def put(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f)
    os.replace(path + ".tmp", path)


def json_script(job):
    with open(job, encoding="utf-8") as f: return json.load(f)["script"].replace("\\", "/")


def cost(job):
    """Pictures a job will make (guessed from its arguments) minus what it has waited: short jobs first, nobody waits for ever."""
    try:
        with open(job, encoding="utf-8") as f: a = json.load(f)["args"]
    except (OSError, ValueError, KeyError): return 1e9
    waited = time.time() - int(os.path.basename(job).split("-")[0]) / 1000
    pics = 0 if "--check" in a else 8 if os.path.basename(json_script(job)) in ("assemble.py", "asm.py", "still.py", "bake.py") else max([1, sum(":" in x and not x.startswith("--") for x in a)] + [v.count(",") + 1 for k, v in zip(a, a[1:]) if k in ("--shots", "--view", "--cams")])
    return pics - waited / 90


def claim():
    for j in sorted(glob.glob(f"{JOBS}/*.job"), key=cost):
        run = j[:-4]
        try: os.replace(j, f"{run}.run{ME}"); break                # atomic: only one worker gets it
        except OSError: continue
    else: return None
    with open(f"{run}.run{ME}", encoding="utf-8") as f: return run, json.load(f)


def clean():
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for m in set(sys.modules) - START:
        f = (getattr(sys.modules[m], "__file__", None) or "").replace("\\", "/").lower()
        if f.startswith(ROOT.lower()): sys.modules.pop(m, None)
    sys.path[:] = PATH; os.chdir(ROOT)


START, PATH, last, n = set(sys.modules), list(sys.path), time.time(), 0
put(f"{JOBS}/w{ME}.ready", {"pid": os.getpid()})
while time.time() - last < IDLE and n < MOST:
    got = claim()
    if not got: time.sleep(0.3); continue
    run, d = got; t = time.time(); code = 0; real = sys.stdout, sys.stderr; tee = Tee(run + ".log"); sys.stdout = sys.stderr = tee
    try:
        clean(); script = d["script"]; sys.path.insert(0, os.path.dirname(script)); sys.argv = ["blender", "--", *d["args"]]
        runpy.run_path(script, run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
        if code and not isinstance(e.code, int): print(e.code)
    except BaseException: code = 1; traceback.print_exc()
    sys.stdout, sys.stderr = real; tee.f.close(); n += 1; last = time.time()
    put(run + ".done", {"code": code, "seconds": round(last - t, 1)})
    try: os.remove(f"{run}.run{ME}")
    except OSError: pass
