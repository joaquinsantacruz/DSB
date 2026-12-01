# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Course material for UNLP Facultad de Informática, "Desarrollo de Software para Blockchain" (Cursada 2026). It is not a code project: there is no repo-wide build, lint, or test tooling; solution code lives inside each assignment folder. It is a git repo (branch `main`, remote `origin` = github.com/joaquinsantacruz/DSB). All source content is in Spanish.

- `Teorias/`: lecture slides (Bitcoin basics, Ethereum, Solidity/EVM, Web3, Brownie, Rust, Solana/Anchor, ERC-20/ERC-721, patterns, oracles, bridges).
- `PDFs/`: the original lecture PDFs that `Teorias/` was converted from, one per lecture with the same filename. Check them when a slide's diagram or code screenshot matters.
- `Ejercicios/EjN/`: one folder per graded assignment, holding its statement (`EjercitaciónN.md`) and its solution.
- `Videos/`: lecture transcripts plus `links.md`, which maps each video title (same as the transcript filename) to its YouTube URL. Clase 01 ("sin sonido") and the videos marked "no tiene subs" (Web3, Brownie P1, Rust P1/P2) have no transcript. The five `EVM (… Parte) | Taller Avanzado…` transcripts are an external EVM deep-dive workshop (Germán Küber), not course lectures.

The number prefixes in `Teorias/`, `Videos/`, and `links.md` do not agree with each other (`Teorias/03- Rust.md` vs `links.md` "03- Web3"), so match topics by name, not by number.

## Reading the files

Every file started as Markdown produced by markitdown from PDFs converted to HTML with pdf2htmlEX. The `Teorias/` files and the assignment statements (`Ejercicios/Ej1`–`Ej5`) have since been hand-cleaned: image placeholders removed, slide-wrapped lines joined into paragraphs, headings added, and code put in fenced blocks. Content that lived only in a diagram or screenshot is missing from the Markdown; for lectures, look it up in the matching file in `PDFs/` instead of guessing.

Each transcript in `Videos/` is a single line with no newlines, so line-based reads return the whole file at once. Search with context instead:

```bash
rg -o '.{0,300}storage.{0,300}' Videos/
```

Filenames contain spaces, accents, and `|`, so always quote paths.

## Assignments and how they connect

| # | Stack | Task |
|---|-------|------|
| 1 | Python + pybitcointools | Bitcoin Testnet wallet: generate addresses, restore from seed, send satoshis, check balances |
| 2 | Solidity | Seven independent contracts: contact book, counter, personal wallet, priority task list, voting, user registry + message wall, escrow with arbiter |
| 3 | Python + Web3.py | Scripts that read, write, and listen to events on **each of the seven Assignment 2 contracts** (same numbering) |
| 4 | Solidity + Brownie | Sealed-bid commit-reveal auction (ERC-721 lot optional). Delivery requires network-parametrized deploy scripts, a public testnet deploy verified on its explorer, Brownie tests with ≥80% coverage, and a README |
| 5 | Rust + Anchor (Solana) | Proposal voting system. State must live in **PDAs, not global collections**. TS tests optional |

Assignment 3 depends on the contracts deployed in Assignment 2, so the events Assignment 3 listens to must be emitted by the Assignment 2 contracts. Assignment 5 says it reuses "the previous activity's statement", but its spec (voting) matches Assignment 2's voting contract, not Assignment 4's auction; follow the spec it states. Read the full assignment text before writing any solution; the table above is only a summary.

## Solving an assignment

Follow `Ejercicios/Ej2` as the reference layout: one file per assignment point, docs in `docs/README.md` (plus `docs/FLOWS.md` for contract flows), terminal-first tooling with build outputs gitignored, and small scoped commits (`feat(ejN): ...`, `docs(ejN): ...`).

Every assignment that runs against a local node gets an interactive `EjN/tui.py` modeled on `Ejercicios/Ej2/tui.py`: a single stdlib-only Python file that shells out to the stack's CLI and runs with no arguments. It offers to start the local node in the background as an explicit option (never silently), deploys when the contracts are missing, and then shows user → contract → action menus. The predefined users Alice, Bob and Carol map to the node's test accounts, one terminal per user. The user menu also has an option to stop the node by exact PID. Document it in the assignment's README.
