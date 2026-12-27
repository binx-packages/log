#!/usr/bin/env python3
"""The time of one line: this package beside zap, zerolog, logrus (Go),
env_logger and tracing (Rust).

    python3 bench/run.py                  builds the three programs and measures
    python3 bench/run.py <folder>         measures programs already built there,
                                          called binx, go and rust

Each library runs as it comes (a line is written before the program goes on)
and tuned (lines wait in memory and are written together). They take turns,
three rounds, and the best of each counts. Nanoseconds a line; with 8 workers,
the time of all the lines divided by how many there were.
"""

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = 60_000
ROUNDS = 3

# name, program, its library, as it comes, tuned
LIBRARIES = [
    ("**BinX log**", "binx", None, "wait", "queue"),
    ("Go zap", "go", "zap", "direct", "buffered"),
    ("Go zerolog", "go", "zerolog", "direct", "buffered"),
    ("Go logrus", "go", "logrus", "direct", None),
    ("Rust env_logger", "rust", "env_logger", "direct", "buffered"),
    ("Rust tracing", "rust", "tracing", "direct", "buffered"),
]
# title, case, workers
CASES = [
    ("no values", "plain", 1),
    ("5 values", "five", 1),
    ("no values, 8 workers", "plain", 8),
    ("5 values, 8 workers", "five", 8),
]
BELOW = [("below the level", "below", 1), ("the same, 8 workers", "below", 8)]


def build(folder):
    quiet = {"check": True, "stdout": subprocess.DEVNULL}
    subprocess.run(["binx", "build", "bench.bx", "-o", f"{folder}/binx"], cwd=f"{HERE}/binx", **quiet)
    subprocess.run(["go", "build", "-ldflags=-s -w", "-o", f"{folder}/go", "."], cwd=f"{HERE}/go", **quiet)
    env = {**os.environ, "CARGO_TARGET_DIR": f"{folder}/rust-target"}
    subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=f"{HERE}/rust", env=env, **quiet)
    built = [f for f in os.listdir(f"{folder}/rust-target/release") if os.access(f"{folder}/rust-target/release/{f}", os.X_OK)]
    name = next(f for f in built if os.path.isfile(f"{folder}/rust-target/release/{f}"))
    os.rename(f"{folder}/rust-target/release/{name}", f"{folder}/rust")


def one(folder, library, case, lines, workers, to_file, way):
    _, program, name, _, _ = library
    file = f"{folder}/out.log" if to_file else "-"
    args = [case, str(lines), str(workers), file]
    args = args + ["json", way] if name is None else [name, *args, way]
    with open(os.devnull, "w") as nowhere:
        out = subprocess.run([f"{folder}/{program}", *args], check=True, stdout=subprocess.PIPE, stderr=nowhere, text=True)
    if to_file:
        os.remove(file)
    return float(out.stdout)


def table(title, folder, cases, to_file, tuned):
    best = {}
    for _ in range(ROUNDS):
        for case in cases:
            for library in LIBRARIES:
                way = library[4] if tuned else library[3]
                if way is None:
                    continue
                lines = LINES * 10 if case[1] == "below" else LINES
                took = one(folder, library, case[1], lines, case[2], to_file, way)
                key = library[0], case[0]
                best[key] = min(took, best.get(key, took))
    print(f"\n{title}\n\n|  | " + " | ".join(c[0] for c in cases) + " |\n|---|" + "---:|" * len(cases))
    for library in LIBRARIES:
        row = [best.get((library[0], c[0])) for c in cases]
        if row[0] is not None:
            print(f"| {library[0]} | " + " | ".join(f"{n:,.0f}" for n in row) + " |")


def main():
    with tempfile.TemporaryDirectory(prefix="log-bench-") as folder:
        if len(sys.argv) > 1:
            for name in ["binx", "go", "rust"]:
                os.symlink(os.path.abspath(f"{sys.argv[1]}/{name}"), f"{folder}/{name}")
        else:
            build(folder)
        table("As it comes, to /dev/null", folder, CASES + BELOW, False, False)
        table("As it comes, to a file", folder, CASES, True, False)
        table("Tuned, to /dev/null", folder, CASES + BELOW, False, True)
        table("Tuned, to a file", folder, CASES, True, True)


main()
