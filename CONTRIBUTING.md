# Contributing to log

Thanks for helping! log is the everyday log of a BinX program: lines with a level and values, on the screen and in files.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the smallest program that shows it, `binx --version`, your system). Search the issues first; it may already be there. A security problem (a text that fakes a line, a secret that is shown, a crash or a hang) goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/log/security/advisories/new) form, never a public issue.

## Pull requests

Every change comes with a test, and `./test.sh` passes: it requires every line of the package to run. Format with `binx fmt`, and say what changed in the README. Every program in the README is run by a test, which compares its output with the one shown.

Where things are:

- `log.bx`: what programs call.
- `lines/levels.bx`: which lines are wanted.
- `lines/shape.bx`: what a line looks like, and what is hidden in it.
- `writing/files.bx`: new files and old files.
- `writing/writer.bx`: the process that writes, its queue, and how every process finds it. Its first comment explains the ticket. The comment above `Lane` explains the straight lane: how a process writes a line itself, and when it doesn't.

Two rules hold for every change:

- Without a queue, a line is written before the program goes on. `tests/programs_test.bx` ends programs in every way to check it.
- A line that isn't wanted costs next to nothing. Look at `binx bench` before and after, and at `python3 bench/run.py` (it needs Go and Rust).

After a change in `writing/writer.bx`, run `binx test --seeds 200 tests/writer_test.bx` and `binx test --seeds 200 tests/straight_test.bx` too: each tries 200 orders of the processes.

For anything bigger than a fix, open an issue first. One pull request per change.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
