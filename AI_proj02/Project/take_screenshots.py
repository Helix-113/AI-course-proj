#!/usr/bin/env python3
"""
take_screenshots.py  -  automatically load every layout in the Sudoku CSP GUI,
run the algorithms and save a screenshot + a text log of each run.

Usage (from any folder, after `pip install -r requirements.txt`):

    python take_screenshots.py                  # everything: 9 maps x (initial, FC, AC, MC)
    python take_screenshots.py --maps "Hard,Evil" --runs FC,MC
    python take_screenshots.py --show           # open a real window while it runs

Runs:
    initial  the loaded board before pressing Solve
    FC       Unary Checker + Forward Checking + MRV + Degree Heuristic + LCV
    AC       Unary Checker + Arc Consistency  + MRV + Degree Heuristic + LCV
    MC       Local Search (random / random, Random Walk 0.2, Max Steps 10000)
    custom   whatever you pass with --custom "Unary Checker,Forward Checking,MRV"

The script uses the real SudokuGUI class from main.py and saves the pygame
window surface (880x590), so the images look exactly like the program.
It does not click anything and does not change any project file.

Output (default: ./screenshots next to this script):
    Hard_initial.png  Hard_FC.png  Hard_AC.png  Hard_MC.png ...
    Hard_FC.txt ...   (everything the program printed in the terminal + status + time)
    summary.txt, results.csv
"""
import argparse
import contextlib
import csv
import io
import os
import random
import sys
import time
import traceback
from pathlib import Path

MAPS = ["Very Easy", "Easy", "Medium", "Hard", "Very Hard",
        "Extremely Hard", "Evil", "Peaceful", "Without Solution"]

CSP_RUNS = {
    "FC": ["Unary Checker", "Forward Checking", "MRV", "Degree Heuristic", "LCV"],
    "AC": ["Unary Checker", "Arc Consistency", "MRV", "Degree Heuristic", "LCV"],
}
ALL_RUNS = ["initial", "FC", "AC", "MC"]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", help="folder that contains main.py (default: found automatically)")
    p.add_argument("--out", help="output folder (default: screenshots/ next to this script)")
    p.add_argument("--maps", default=",".join(MAPS), help="comma separated layout names")
    p.add_argument("--runs", default=",".join(ALL_RUNS), help="comma separated: initial,FC,AC,MC,custom")
    p.add_argument("--custom", default="", help='checkbox labels for the "custom" run, comma separated')
    p.add_argument("--limit", type=float, default=60.0, help="time limit per run in seconds (default 60)")
    p.add_argument("--seed", type=int, default=0, help="random seed before each Min-Conflicts run (default 0)")
    p.add_argument("--walk", type=float, default=0.2, help="Random Walk probability for MC (default 0.2)")
    p.add_argument("--max-steps", type=int, default=10000, help="Max Steps for MC (default 10000)")
    p.add_argument("--show", action="store_true", help="open a real window instead of drawing off-screen")
    return p.parse_args()


def find_project(arg):
    here = Path(__file__).resolve().parent
    cands = []
    if arg:
        cands.append(Path(arg))
    cands += [here.parent / "Project", here / "Project", here, Path.cwd(), Path.cwd() / "Project"]
    for c in cands:
        if (c / "main.py").is_file() and (c / "sudoku.py").is_file():
            return c.resolve()
    sys.exit("Could not find the project folder (the one with main.py). Use --project PATH")


def safe(name):
    return name.replace(" ", "-")


class Shooter:
    def __init__(self, gui, project, out, args):
        self.gui = gui
        self.pygame = gui.pygame
        self.project = project
        self.out = out
        self.args = args
        self.app = gui.SudokuGUI()
        # same start state as SudokuGUI.main()
        self.app.board = gui.Board()
        self.app.has_loaded_puzzle = False
        self.app.update_control_states()
        self.set_instant_speed()

    # ---------- helpers that drive the widgets ----------
    def set_instant_speed(self):
        s = self.app.speed_slider
        try:
            s.set_current_value(100)
        except Exception:
            pass
        try:
            ok = int(s.get_current_value()) >= self.gui.INSTANT_SPEED
        except Exception:
            ok = False
        if not ok:  # fall back: the app only reads this one method
            s.get_current_value = lambda *a, **k: 100

    def set_checked(self, cb, label, on):
        """Tick / untick one list box ("checkbox") like a click would."""
        cb.__dict__.pop("get_single_selection", None)  # drop an earlier fallback
        cb.set_item_list([label])                      # unticked (the app does this itself)
        self.app.manager.update(0.02)                  # let the widget build its item button
        if on:
            try:  # try a real click on the item first so it is drawn as selected
                btn = cb.item_list[0]["button_element"]
                ev = self.pygame.event.Event(
                    self.gui.pygame_gui.UI_BUTTON_PRESSED,
                    {"ui_element": btn, "ui_object_id": getattr(btn, "most_specific_combined_id", "")},
                )
                cb.process_event(ev)
            except Exception:
                pass
        got = cb.get_single_selection()
        if (got is not None) != on:
            # the app only asks "get_single_selection() is not None", so make that true/false
            cb.get_single_selection = lambda *a, **k: (label if on else None)

    def apply_options(self, names, local_search=False):
        app = self.app
        for cb, label in app.csp_checkbox_items:
            self.set_checked(cb, label, (label in names) and not local_search)
        self.set_checked(app.local_search_checkbox, "Local Search", local_search)
        if local_search:
            app.rw_entry.set_text(str(self.args.walk))
            app.max_steps_entry.set_text(str(self.args.max_steps))
        app.update_control_states()
        self.settle()

    def settle(self, n=6):
        for _ in range(n):
            self.app.manager.update(0.05)
        self.app.refresh()

    def close_dialogs(self):
        d = self.app.failure_dialog
        if d is not None:
            try:
                d.kill()
            except Exception:
                pass
        self.app.failure_dialog = None
        self.app.pending_restore = None
        self.app.manager.update(0.05)

    def load_map(self, name):
        self.close_dialogs()
        path = self.project / "layouts" / f"{name}.sudoku"
        if not path.is_file():
            raise FileNotFoundError(path)
        self.app.process_loaded_file(str(path))
        self.apply_options([], False)

    def shot(self, filename):
        self.settle()
        self.pygame.image.save(self.app.screen, str(self.out / filename))

    # ---------- one run ----------
    def run(self, name, run_name):
        app = self.app
        stem = f"{safe(name)}_{run_name}"
        record = {"map": name, "run": run_name, "status": "", "seconds": "", "terminal": "", "file": stem + ".png"}

        self.load_map(name)

        if run_name == "initial":
            self.shot(stem + ".png")
            record["status"] = app.status_text
            return record

        if run_name == "MC":
            self.apply_options([], local_search=True)
            options = (f"Local Search, var={app._get_dropdown_value(app.var_sel_dropdown)}, "
                       f"tie={app._get_dropdown_value(app.tie_break_dropdown)}, "
                       f"random_walk={self.args.walk}, max_steps={self.args.max_steps}, seed={self.args.seed}")
        else:
            names = CSP_RUNS[run_name] if run_name in CSP_RUNS else [s.strip() for s in self.args.custom.split(",") if s.strip()]
            self.apply_options(names)
            options = " + ".join(names) if names else "(no options)"
        record["options"] = options

        # time limit: the GUI itself has none, so stop the run from the outside
        flag = {"timeout": False}
        t0 = time.perf_counter()
        orig_stop = app.get_stop_event

        def stop_with_limit():
            if time.perf_counter() - t0 > self.args.limit:
                flag["timeout"] = True
                app.stop_requested = True
            return orig_stop()

        app.get_stop_event = stop_with_limit
        buf = io.StringIO()
        if run_name == "MC":
            random.seed(self.args.seed)
        try:
            with contextlib.redirect_stdout(buf):
                app.solve_clicked(0.016)
        finally:
            app.__dict__.pop("get_stop_event", None)
        record["seconds"] = f"{time.perf_counter() - t0:.2f}"
        record["terminal"] = buf.getvalue().strip()

        if flag["timeout"]:
            record["status"] = f"TIMEOUT after {self.args.limit:g} s (no screenshot)"
            record["file"] = ""
        else:
            record["status"] = app.status_text
            self.shot(stem + ".png")
        self.close_dialogs()
        return record


def write_log(out, rec):
    if not rec.get("run") or rec["run"] == "initial":
        return
    lines = [f"map     : {rec['map']}", f"run     : {rec['run']}", f"options : {rec.get('options', '')}",
             f"status  : {rec['status']}", f"seconds : {rec['seconds']}", "", "--- terminal output ---",
             rec["terminal"] or "(nothing printed)"]
    (out / f"{safe(rec['map'])}_{rec['run']}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    args = parse_args()
    project = find_project(args.project)
    out = Path(args.out) if args.out else Path(__file__).resolve().parent / "screenshots"
    out.mkdir(parents=True, exist_ok=True)

    if not args.show:  # draw off-screen: no window, nothing can be clicked by accident
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.chdir(project)  # main.py uses relative paths (layouts/, theme.json)
    sys.path.insert(0, str(project))
    import main as gui  # noqa: E402  (main.py only starts the GUI under __main__)

    maps = [m.strip() for m in args.maps.split(",") if m.strip()]
    runs = [r.strip() for r in args.runs.split(",") if r.strip()]
    for r in runs:
        if r not in ALL_RUNS + ["custom"]:
            sys.exit(f"unknown run '{r}' (use: initial, FC, AC, MC, custom)")

    shooter = Shooter(gui, project, out, args)
    records = []
    total = len(maps) * len(runs)
    i = 0
    try:
        for name in maps:
            for run_name in runs:
                i += 1
                try:
                    rec = shooter.run(name, run_name)
                except Exception as exc:
                    traceback.print_exc()
                    rec = {"map": name, "run": run_name, "status": f"SCRIPT ERROR: {exc!r}",
                           "seconds": "", "terminal": "", "file": ""}
                records.append(rec)
                write_log(out, rec)
                first = rec["terminal"].splitlines()[0] if rec.get("terminal") else ""
                print(f"[{i}/{total}] {name:17s} {run_name:8s} {rec['status']:<22s} {rec['seconds']:>6s}s  {first}", flush=True)
    except KeyboardInterrupt:
        print("stopped by user, writing summary of what was done")
    finally:
        with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["map", "run", "status", "seconds", "image", "terminal_output"])
            for r in records:
                w.writerow([r["map"], r["run"], r["status"], r["seconds"], r.get("file", ""),
                            " | ".join(r["terminal"].splitlines())])
        with open(out / "summary.txt", "w", encoding="utf-8") as f:
            for r in records:
                f.write(f"{r['map']} / {r['run']}: {r['status']}  ({r['seconds']} s)\n")
                if r.get("options"):
                    f.write(f"    options: {r['options']}\n")
                for line in r["terminal"].splitlines():
                    f.write(f"    {line}\n")
        gui.pygame.quit()
    print(f"\nDone. Images and text logs are in: {out}")


if __name__ == "__main__":
    main()
