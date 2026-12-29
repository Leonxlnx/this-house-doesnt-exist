"""Keeps one Blender open and runs pipeline scripts in it, because a Blender start takes minutes on this machine.

start (long slot):  node tools/bl.mjs --long --timeout 7000 blender/scene/worker.py -- [--idle 25]
use:                node tools/job.mjs blender/scene/assemble.py -- --rooms f1_kitchen
stop a job:         node tools/job.mjs stop            (only bake.py listens, after the pass that is running: scenelib.asked_to_stop)
Jobs are files in build/jobs/. Every job starts with fresh Python modules, so edited scripts are picked up. Ends by itself after --idle minutes, or with  node tools/job.mjs quit
"""
import glob, io, json, os, runpy, sys, time, traceback
ROOT = os.environ.get("HOUSE_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))).replace("\\", "/"); JOBS = f"{ROOT}/build/jobs"

class Tee(io.TextIOBase):
    def __init__(self, path, other): self.f = open(path, "w", encoding="utf-8", buffering=1); self.other = other
    def write(self, s): self.f.write(s); self.other.write(s); return len(s)
    def flush(self):
        if not self.f.closed: self.f.flush()
        self.other.flush()
    def writable(self): return True

def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; idle = float(a[a.index("--idle") + 1]) * 60 if "--idle" in a else 1500; os.makedirs(JOBS, exist_ok=True); start = set(sys.modules); path0 = list(sys.path); last = time.time(); real = sys.stdout, sys.stderr
    for f in glob.glob(f"{JOBS}/*.running"): os.remove(f)          # of a worker that was ended in the middle of a job: "job.mjs stop" would aim at it
    print("worker ready", flush=True)
    while time.time() - last < idle:
        with open(f"{JOBS}/worker.alive", "w") as f: f.write(str(os.getpid()))
        todo = sorted(glob.glob(f"{JOBS}/*.job"))
        if not todo: time.sleep(0.5); continue
        j = todo[0]; run = j[:-4]
        try:
            with open(j, encoding="utf-8") as f: d = json.load(f)
            os.replace(j, run + ".running")
        except (OSError, ValueError): time.sleep(0.3); continue
        if os.path.basename(d["script"]) == "quit":
            os.replace(run + ".running", run + ".old")
            with open(run + ".done", "w") as f: json.dump({"code": 0, "seconds": 0}, f)
            break
        for m in set(sys.modules) - start:
            f = getattr(sys.modules[m], "__file__", None) or ""
            if ROOT.lower() in f.replace("\\", "/").lower() or not f: sys.modules.pop(m, None)
        sys.path[:] = path0; sys.argv = ["blender", "--", *d["args"]]; tee = Tee(run + ".log", real[0]); sys.stdout = sys.stderr = tee; code = 0; t = time.time(); os.environ["HOUSE_JOB"] = run
        try: runpy.run_path(d["script"], run_name="__main__")
        except SystemExit as e: code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1; print(e.code if code and not isinstance(e.code, int) else "", end="")
        except BaseException: code = 1; traceback.print_exc()
        sys.stdout, sys.stderr = real; tee.f.close(); os.replace(run + ".running", run + ".old")
        with open(run + ".done.tmp", "w") as f: json.dump({"code": code, "seconds": round(time.time() - t, 1)}, f)
        os.replace(run + ".done.tmp", run + ".done"); last = time.time()
    try: os.remove(f"{JOBS}/worker.alive")
    except OSError: pass
    print("worker: nothing to do, leaving")

main()
