#!/usr/bin/env python3
"""Coordination between agent sessions that share one machine: claims on shared resources, a task board and notes.

Standard library only; works on Windows, macOS and Linux. State lives in one folder (default ~/.claude/coordination,
or $CLAUDE_COORD_DIR, or --dir) so every session on the machine sees the same claims, board and notes.

    coord.py claim RESOURCE --by NAME [--minutes 30] [--note TEXT]   exit 0 granted · 2 held by another session
    coord.py renew RESOURCE --by NAME [--minutes 30]
    coord.py release RESOURCE --by NAME
    coord.py wait RESOURCE --by NAME [--timeout 600] [--minutes 30]  claim as soon as it is free (exit 2 on timeout)
    coord.py status                                                   active claims, open tasks, recent notes
    coord.py task add TEXT --by NAME | task take ID --by NAME | task done ID --by NAME [--note TEXT] | task list
    coord.py note TEXT --by NAME [--kind handoff|announce|info]
    coord.py notes [--since MINUTES] [--kind KIND]

A claim expires on its own (default 30 minutes) so a session that dies never blocks the others for long; a live
session renews it. Resource names are free text: «repo:shop/src/billing», «service:payments-worker restart»,
«file:/srv/app/state.json», «db:migrations».
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import sys
import time

GRANTED, HELD = 0, 2
LOCK_STALE_SECONDS = 10
DEFAULT_MINUTES = 30


def coord_dir(explicit=None):
    path = explicit or os.environ.get("CLAUDE_COORD_DIR") or os.path.join(os.path.expanduser("~"), ".claude",
                                                                          "coordination")
    os.makedirs(path, exist_ok=True)
    return path


@contextlib.contextmanager
def locked(folder, timeout=30.0):
    """Exclusive lock for a read-modify-write of the state (an O_EXCL lock file; a stale one is broken)."""
    lock = os.path.join(folder, "state.lock")
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > LOCK_STALE_SECONDS:
                    os.remove(lock)
                    continue
            except OSError:
                continue
            if time.monotonic() > deadline:
                raise TimeoutError("coordination state is locked: %s" % lock)
            time.sleep(0.02)
    try:
        yield
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def _load(folder):
    try:
        with open(os.path.join(folder, "state.json"), encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    state.setdefault("claims", {})
    state.setdefault("tasks", [])
    return state


def _save(folder, state):
    path = os.path.join(folder, "state.json")
    tmp = path + ".%d.tmp" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _now(clock=None):
    return (clock or time.time)()


def _active(claims, now):
    return {r: c for r, c in claims.items() if c["until"] > now}


def _when(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def _append_note(folder, by, text, kind, now):
    with open(os.path.join(folder, "notes.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": now, "by": by, "kind": kind, "text": text}, ensure_ascii=False) + "\n")


# --- operations (importable, used by the tests) ------------------------------------------------------------------

def claim(folder, resource, by, minutes=DEFAULT_MINUTES, note="", clock=None):
    """(True, claim) if `by` holds the resource now (new or renewed); (False, holder's claim) otherwise."""
    with locked(folder):
        now = _now(clock)
        state = _load(folder)
        state["claims"] = _active(state["claims"], now)
        held = state["claims"].get(resource)
        if held and held["by"] != by:
            return False, held
        state["claims"][resource] = {"by": by, "since": held["since"] if held else now, "until": now + minutes * 60,
                                     "note": note or (held or {}).get("note", "")}
        _save(folder, state)
        return True, state["claims"][resource]


def release(folder, resource, by, clock=None):
    with locked(folder):
        state = _load(folder)
        held = state["claims"].get(resource)
        if not held or held["by"] != by:
            return False
        del state["claims"][resource]
        _save(folder, state)
        return True


def wait_and_claim(folder, resource, by, timeout=600, minutes=DEFAULT_MINUTES, note="", poll=2.0, clock=None,
                   sleep=time.sleep):
    deadline = _now(clock) + timeout
    while True:
        ok, held = claim(folder, resource, by, minutes, note, clock)
        if ok or _now(clock) >= deadline:
            return ok, held
        sleep(poll)


def add_task(folder, text, by, clock=None):
    with locked(folder):
        state = _load(folder)
        task = {"id": max([t["id"] for t in state["tasks"]] or [0]) + 1, "text": text, "added_by": by,
                "owner": None, "status": "open", "t": _now(clock)}
        state["tasks"].append(task)
        _save(folder, state)
        return task


def take_task(folder, task_id, by, clock=None):
    """(True, task) if `by` now owns it; (False, task or None) if someone else does or it does not exist."""
    with locked(folder):
        state = _load(folder)
        task = next((t for t in state["tasks"] if t["id"] == task_id), None)
        if task is None or task["status"] == "done" or (task["owner"] and task["owner"] != by):
            return False, task
        task.update(owner=by, status="taken", taken=_now(clock))
        _save(folder, state)
        return True, task


def finish_task(folder, task_id, by, note="", clock=None):
    with locked(folder):
        state = _load(folder)
        task = next((t for t in state["tasks"] if t["id"] == task_id), None)
        if task is None or task["owner"] not in (None, by):
            return False, task
        task.update(owner=by, status="done", done=_now(clock), result=note)
        _save(folder, state)
    if note:
        _append_note(folder, by, "task %d done: %s" % (task_id, note), "handoff", _now(clock))
    return True, task


def add_note(folder, text, by, kind="info", clock=None):
    _append_note(folder, by, text, kind, _now(clock))


def read_notes(folder, since_minutes=None, kind=None, clock=None):
    path = os.path.join(folder, "notes.jsonl")
    if not os.path.exists(path):
        return []
    limit = _now(clock) - since_minutes * 60 if since_minutes else 0
    notes = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                n = json.loads(line)
            except ValueError:
                continue
            if n["t"] >= limit and (kind is None or n["kind"] == kind):
                notes.append(n)
    return notes


def status(folder, clock=None):
    now = _now(clock)
    with locked(folder):
        state = _load(folder)
    claims = _active(state["claims"], now)
    tasks = [t for t in state["tasks"] if t["status"] != "done"]
    return claims, tasks, read_notes(folder, since_minutes=24 * 60, clock=clock)[-10:]


# --- command line ------------------------------------------------------------------------------------------------

def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # Windows consoles default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--dir")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("claim", "renew", "release", "wait"):
        s = sub.add_parser(name)
        s.add_argument("resource")
        s.add_argument("--by", required=True)
        s.add_argument("--minutes", type=float, default=DEFAULT_MINUTES)
        s.add_argument("--note", default="")
        s.add_argument("--timeout", type=float, default=600)
    s = sub.add_parser("task")
    s.add_argument("action", choices=["add", "take", "done", "list"])
    s.add_argument("arg", nargs="?")
    s.add_argument("--by")
    s.add_argument("--note", default="")
    s = sub.add_parser("note")
    s.add_argument("text")
    s.add_argument("--by", required=True)
    s.add_argument("--kind", default="info", choices=["info", "handoff", "announce"])
    s = sub.add_parser("notes")
    s.add_argument("--since", type=float)
    s.add_argument("--kind")
    sub.add_parser("status")
    a = p.parse_args(argv)
    folder = coord_dir(a.dir)

    if a.cmd in ("claim", "renew"):
        ok, c = claim(folder, a.resource, a.by, a.minutes, a.note)
        if ok:
            print("granted: %s to %s until %s" % (a.resource, a.by, _when(c["until"])))
            return GRANTED
        print("held: %s by %s until %s%s" % (a.resource, c["by"], _when(c["until"]),
                                             (" (%s)" % c["note"]) if c.get("note") else ""))
        return HELD
    if a.cmd == "wait":
        ok, c = wait_and_claim(folder, a.resource, a.by, a.timeout, a.minutes, a.note)
        print(("granted: %s to %s until %s" if ok else "timeout: %s still held by %s until %s") % (
            a.resource, a.by if ok else c["by"], _when(c["until"])))
        return GRANTED if ok else HELD
    if a.cmd == "release":
        ok = release(folder, a.resource, a.by)
        print("released" if ok else "not held by %s" % a.by)
        return 0 if ok else 1
    if a.cmd == "task":
        if a.action == "list":
            _, tasks, _ = status(folder)
            for t in tasks:
                print("#%d [%s%s] %s" % (t["id"], t["status"], (" " + t["owner"]) if t["owner"] else "", t["text"]))
            return 0
        if not a.by or not a.arg:
            p.error("task %s needs a value and --by" % a.action)
        if a.action == "add":
            print("task #%d added" % add_task(folder, a.arg, a.by)["id"])
            return 0
        ok, t = (take_task if a.action == "take" else
                 lambda f, i, b: finish_task(f, i, b, a.note))(folder, int(a.arg), a.by)
        if ok:
            print("task #%d %s by %s" % (t["id"], "taken" if a.action == "take" else "done", a.by))
            return 0
        print("task #%s not available%s" % (a.arg, (" (owner: %s)" % t["owner"]) if t and t.get("owner") else ""))
        return HELD
    if a.cmd == "note":
        add_note(folder, a.text, a.by, a.kind)
        print("noted")
        return 0
    if a.cmd == "notes":
        for n in read_notes(folder, a.since, a.kind):
            print("%s %s [%s] %s" % (_when(n["t"]), n["by"], n["kind"], n["text"]))
        return 0
    claims, tasks, notes = status(folder)
    print("claims:" if claims else "claims: none")
    for r, c in sorted(claims.items()):
        print("  %s — %s until %s%s" % (r, c["by"], _when(c["until"]), (" (%s)" % c["note"]) if c.get("note") else ""))
    print("open tasks:" if tasks else "open tasks: none")
    for t in tasks:
        print("  #%d [%s%s] %s" % (t["id"], t["status"], (" " + t["owner"]) if t["owner"] else "", t["text"]))
    print("recent notes:" if notes else "recent notes: none")
    for n in notes:
        print("  %s %s [%s] %s" % (_when(n["t"]), n["by"], n["kind"], n["text"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
