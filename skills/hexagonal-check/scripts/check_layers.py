#!/usr/bin/env python3
"""Dependency scanner for hexagonal (ports and adapters) projects.

Reads the imports of Java, Kotlin, TypeScript/JavaScript, Python and C# files, assigns every file to a layer and
reports each import that breaks the layer rules: a dependency pointing outward (or between two adapters) and the use
of a forbidden import (a framework inside the domain). Standard library only. Exit code 1 when there are violations.

    python check_layers.py <root>                          layers guessed from common folder/package names
    python check_layers.py <root> --config hexagonal.json  explicit layer mapping
    python check_layers.py <root> --write-config           write the guessed mapping to hexagonal.json and stop
    python check_layers.py <root> --show-unassigned        also list files that belong to no layer

Config (JSON):
    {"layers": [
       {"name": "domain", "match": ["domain"], "may_depend_on": [], "forbidden_imports": ["org.springframework"]},
       {"name": "application", "match": ["application", "usecase"], "may_depend_on": ["domain"]},
       {"name": "adapter:persistence", "match": ["adapter/persistence"], "may_depend_on": ["application", "domain"]},
       {"name": "bootstrap", "match": ["config"], "may_depend_on": ["*"]}],
     "exclude": ["generated"]}
"match" entries are path fragments compared against the file path relative to the root, as whole path segments
("adapter/persistence" matches ".../adapter/persistence/JpaAccounts.kt"); the first layer that matches wins, so list
the most specific first. "*" in may_depend_on allows everything.
"""
import argparse
import json
import os
import re
import sys

SOURCE_EXTENSIONS = {".java": "jvm", ".kt": "jvm", ".ts": "js", ".tsx": "js", ".js": "js", ".jsx": "js",
                     ".mjs": "js", ".cjs": "js", ".py": "py", ".cs": "cs"}
SKIPPED_DIRS = {".git", ".gradle", ".idea", ".vscode", "build", "out", "target", "node_modules", "dist", "bin", "obj",
                "__pycache__", ".venv", "venv", ".tox", ".mypy_cache", ".kotlin", "coverage", ".next"}

FRAMEWORKS = [
    # JVM
    "org.springframework", "jakarta.persistence", "javax.persistence", "jakarta.ws", "javax.ws", "jakarta.servlet",
    "javax.servlet", "jakarta.inject", "javax.inject", "org.hibernate", "com.fasterxml.jackson", "java.sql",
    "javax.sql", "org.jetbrains.exposed", "io.ktor", "io.micronaut", "io.quarkus", "okhttp3", "retrofit2",
    "android.", "androidx.", "com.google.gson", "software.amazon", "org.apache.kafka", "org.flywaydb",
    # JS / TS
    "express", "@nestjs", "fastify", "koa", "axios", "node-fetch", "pg", "mysql", "mysql2", "mongodb", "mongoose",
    "typeorm", "@prisma", "prisma", "sequelize", "react", "vue", "@angular", "next", "fs", "node:fs", "http",
    "node:http", "aws-sdk", "@aws-sdk",
    # Python
    "django", "flask", "fastapi", "sqlalchemy", "requests", "httpx", "boto3", "psycopg2", "pymongo", "celery",
    "pydantic",
    # .NET
    "Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore", "System.Data", "System.Net.Http", "Dapper",
    "Newtonsoft.Json",
]
APPLICATION_FORBIDDEN = [
    "jakarta.persistence", "javax.persistence", "java.sql", "javax.sql", "org.hibernate", "org.jetbrains.exposed",
    "org.springframework.web", "org.springframework.data", "org.springframework.jdbc", "io.ktor", "okhttp3",
    "retrofit2", "express", "@nestjs/common/http", "axios", "typeorm", "@prisma", "mongoose", "django", "flask",
    "fastapi", "sqlalchemy", "requests", "httpx", "Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore",
    "System.Data", "System.Net.Http", "Dapper",
]
# Common names, including Spanish ones and frequent misspellings seen in real projects («infraestructure»), and the
# DDD convention of an «interfaces» layer for the driving side.
GUESS = [
    ("domain", ["domain", "model", "core/domain", "dominio", "modelo"], [], FRAMEWORKS),
    ("application", ["application", "usecase", "usecases", "use_cases", "app/service", "port", "ports",
                     "aplicacion", "casosdeuso", "casos_de_uso", "puertos"], ["domain"], APPLICATION_FORBIDDEN),
    ("bootstrap", ["config", "configuration", "bootstrap", "main/di", "configuracion"], ["*"], []),
]
ADAPTER_ROOTS = ["adapter", "adapters", "infrastructure", "infra", "adaptadores", "infraestructura", "infraestructure",
                 "interfaces"]
ADAPTER_SINGLE = ["web", "api", "rest", "controller", "controllers", "persistence", "repository", "db", "database",
                  "messaging", "ui", "cli", "persistencia"]

JVM_PACKAGE = re.compile(r"^\s*package\s+([\w.]+)", re.M)
JVM_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)(?:\.\*)?(?:\s+as\s+\w+)?\s*;?\s*$", re.M)
CS_NAMESPACE = re.compile(r"^\s*namespace\s+([\w.]+)", re.M)
CS_USING = re.compile(r"^\s*(?:global\s+)?using\s+(?:static\s+)?(?:\w+\s*=\s*)?([\w.]+)\s*;", re.M)
JS_IMPORT = re.compile(r"""(?:^|\s)(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|"""
                       r"""(?:^|\s)import\s*['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)|"""
                       r"""import\(\s*['"]([^'"]+)['"]\s*\)""", re.M)
PY_IMPORT = re.compile(r"^\s*(?:from\s+(\.*[\w.]*)\s+import\s+([\w*, ()]+)|import\s+([\w., ]+))", re.M)


def segments(path):
    return [s for s in path.replace("\\", "/").lower().split("/") if s]


def matches(rel_path, fragment):
    """True if the fragment's segments appear consecutively in the path's directory segments."""
    seg = segments(os.path.dirname(rel_path))
    frag = segments(fragment)
    return any(seg[i:i + len(frag)] == frag for i in range(len(seg) - len(frag) + 1))


def source_files(root, exclude):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS and not d.startswith(".")]
        rel_base = os.path.relpath(base, root)
        if any(matches(os.path.join(rel_base, "x"), e) for e in exclude):
            continue
        for name in files:
            ext = os.path.splitext(name)[1]
            if ext in SOURCE_EXTENSIONS and not name.endswith(".d.ts"):
                yield os.path.relpath(os.path.join(base, name), root).replace("\\", "/")


def guess_config(root):
    """Layers from common names; one layer per adapter subfolder so adapter-to-adapter calls are visible."""
    layers = []
    adapter_dirs = set()
    for rel in source_files(root, []):
        seg = segments(os.path.dirname(rel))
        for i, s in enumerate(seg):
            if s in ADAPTER_ROOTS and i + 1 < len(seg):
                adapter_dirs.add((s, seg[i + 1]))
    for name, frags, deps, forbidden in GUESS[:2]:
        layers.append({"name": name, "match": frags, "may_depend_on": deps, "forbidden_imports": forbidden})
    for root_name, sub in sorted(adapter_dirs):
        layers.append({"name": "adapter:%s" % sub, "match": ["%s/%s" % (root_name, sub)],
                       "may_depend_on": ["application", "domain"], "forbidden_imports": []})
    singles = [a for a in ADAPTER_SINGLE if not any(sub == a for _, sub in adapter_dirs)]
    layers.append({"name": "adapter", "match": ADAPTER_ROOTS + singles, "may_depend_on": ["application", "domain"],
                   "forbidden_imports": []})
    name, frags, deps, forbidden = GUESS[2]
    layers.append({"name": name, "match": frags, "may_depend_on": deps, "forbidden_imports": forbidden})
    # the most specific (longest) fragments first
    layers.sort(key=lambda l: -max(len(segments(f)) for f in l["match"]))
    return {"layers": layers, "exclude": ["test", "tests", "__tests__", "spec", "testfixtures"]}


def layer_of(rel, layers):
    best = None
    for layer in layers:
        for frag in layer["match"]:
            if matches(rel, frag):
                n = len(segments(frag))
                if best is None or n > best[0]:
                    best = (n, layer)
    return best[1] if best else None


def line_of(text, match):
    """Line of the import itself (a pattern may start at the end of the previous line)."""
    starts = [match.start(i) for i in range(1, (match.lastindex or 0) + 1) if match.group(i) is not None]
    return text.count("\n", 0, min(starts) if starts else match.start()) + 1


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def resolve_js(rel, spec, known):
    if not spec.startswith("."):
        return None
    base = os.path.normpath(os.path.join(os.path.dirname(rel), spec)).replace("\\", "/")
    for cand in [base] + [base + e for e in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")] + \
            [base + "/index" + e for e in (".ts", ".tsx", ".js", ".jsx")]:
        if cand in known:
            return cand
    return None


def resolve_py(rel, module, py_modules):
    if module.startswith("."):
        dots = len(module) - len(module.lstrip("."))
        parts = segments(os.path.dirname(rel))
        parts = parts[:len(parts) - (dots - 1)] if dots > 1 else parts
        module = ".".join(parts + [m for m in module.lstrip(".").split(".") if m])
    probe = module
    while probe:
        if probe in py_modules:
            return py_modules[probe]
        probe = probe.rpartition(".")[0]
    return None


def scan(root, config, show_unassigned=False):
    layers = config["layers"]
    by_name = {l["name"]: l for l in layers}
    files = list(source_files(root, config.get("exclude", [])))
    known = set(files)
    texts = {rel: read(os.path.join(root, rel)) for rel in files}
    file_layer = {rel: layer_of(rel, layers) for rel in files}

    # packages / namespaces / python modules -> files
    package_files = {}
    py_modules = {}
    for rel, text in texts.items():
        kind = SOURCE_EXTENSIONS[os.path.splitext(rel)[1]]
        if kind in ("jvm", "cs"):
            m = (JVM_PACKAGE if kind == "jvm" else CS_NAMESPACE).search(text)
            if m:
                package_files.setdefault(m.group(1), []).append(rel)
        elif kind == "py":
            mod = rel[:-3].replace("/", ".")
            if mod.endswith(".__init__"):
                mod = mod[:-9]
            for i in range(len(mod.split("."))):
                py_modules.setdefault(".".join(mod.split(".")[i:]), rel)

    def target_layer_jvm(name):
        probe = name
        while probe:
            if probe in package_files:
                layer_names = {file_layer[f]["name"] for f in package_files[probe] if file_layer[f]}
                return by_name[sorted(layer_names)[0]] if len(layer_names) == 1 else None
            probe = probe.rpartition(".")[0]
        return None

    violations = []
    for rel, text in texts.items():
        src = file_layer[rel]
        if src is None:
            continue
        kind = SOURCE_EXTENSIONS[os.path.splitext(rel)[1]]
        imports = []  # (line, imported name, target layer or None)
        if kind == "jvm":
            for m in JVM_IMPORT.finditer(text):
                imports.append((line_of(text, m), m.group(1), target_layer_jvm(m.group(1))))
        elif kind == "cs":
            for m in CS_USING.finditer(text):
                imports.append((line_of(text, m), m.group(1), target_layer_jvm(m.group(1))))
        elif kind == "js":
            for m in JS_IMPORT.finditer(text):
                spec = next(g for g in m.groups() if g)
                target = resolve_js(rel, spec, known)
                imports.append((line_of(text, m), spec, file_layer.get(target) if target else None))
        else:
            for m in PY_IMPORT.finditer(text):
                names = [m.group(1)] if m.group(1) is not None else [n.strip().split(" as ")[0]
                                                                   for n in m.group(3).split(",")]
                for name in names:
                    target = resolve_py(rel, name, py_modules)
                    imports.append((line_of(text, m), name, file_layer.get(target) if target else None))
        allowed = set(src.get("may_depend_on", []))
        for line, name, target in imports:
            for prefix in src.get("forbidden_imports", []):
                if name == prefix or name.startswith(prefix + ".") or name.startswith(prefix + "/") or \
                        (prefix.endswith(".") and name.startswith(prefix)):
                    violations.append((rel, line, "forbidden", "%s imports %s (forbidden in %s)" % (
                        src["name"], name, src["name"])))
                    break
            if target and target["name"] != src["name"] and "*" not in allowed and target["name"] not in allowed:
                kind_v = "adapter-to-adapter" if src["name"].startswith("adapter") and \
                    target["name"].startswith("adapter") else "direction"
                violations.append((rel, line, kind_v, "%s depends on %s (%s)" % (src["name"], target["name"], name)))
    unassigned = sorted(r for r, l in file_layer.items() if l is None)
    counts = {}
    for l in file_layer.values():
        if l:
            counts[l["name"]] = counts.get(l["name"], 0) + 1
    return violations, unassigned, counts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root")
    p.add_argument("--config")
    p.add_argument("--write-config", action="store_true")
    p.add_argument("--show-unassigned", action="store_true")
    a = p.parse_args(argv)
    if a.config:
        with open(a.config, encoding="utf-8") as f:
            config = json.load(f)
    else:
        config = guess_config(a.root)
    if a.write_config:
        out = os.path.join(a.root, "hexagonal.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        print("wrote %s: review the layers before using it" % out)
        return 0
    violations, unassigned, counts = scan(a.root, config)
    print("layers: " + (", ".join("%s=%d files" % kv for kv in sorted(counts.items())) or "none found"))
    print("unassigned files: %d%s" % (len(unassigned), "" if a.show_unassigned or not unassigned
                                      else " (use --show-unassigned)"))
    if a.show_unassigned:
        for rel in unassigned:
            print("  " + rel)
    for rel, line, kind, message in sorted(violations, key=lambda v: (v[2] != "direction", v[0], v[1])):
        print("%s:%d: [%s] %s" % (rel, line, kind, message))
    print("%d violation(s)" % len(violations))
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
