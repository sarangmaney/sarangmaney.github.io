---
id: 022
order: 6
title: Count the prisoners before adding a floor
topic: Warden, a census for AI-built code
category: Inventions
projects: Taran
image: /img/research/warden-census.jpg
alt: Grid of 671 squares, one per file of the Tāraṇ codebase, coloured by whether each file works, runs by hand, is a test, or sits idle
summary: Code written with AI drifts between sessions. A read-only census of every file and function shows what is idle, copied, broken or promised but never built, before more is stacked on top.
status: Open source · version 1.0 on GitHub
---
Tāraṇ was built quickly, with AI writing much of the code. Each session added something. Few sessions checked what the earlier ones had left behind. A feature got rebuilt beside a forgotten copy. A function was written but never wired in. A plan item was agreed in chat and never coded. Each new feature was another floor on a building nobody had inspected.

![Grid of 671 squares, one per file of the Tāraṇ codebase, coloured by status](/img/research/warden-census.jpg "The Tāraṇ codebase on 11 December 2026. One square per file. A dot marks a file that has an exact copy elsewhere.")

### The method

Picture a newly appointed warden walking every cell of a jail. Every file is a cell. Every function or class in it is a prisoner. For each prisoner the warden notes what it does, when it arrived, and where it works: who calls it, and whether anything that really runs reaches it. That means a server route, a scheduled job, a command or a test.

Four kinds of trouble come out of the walk:

- **Idle prisoners**: code that nothing uses.
- **Twins**: copied files or functions, often with one copy fixed and the other not.
- **Cracks**: files that do not parse, imports of files that do not exist, failing tests.
- **Escaped prisoners**: features the plan promises that have no code at all.

Nothing is fixed during the census. Idle prisoners are then given jobs one at a time, each on approval. After every change a roll call shows exactly what moved. When the system is rebuilt, it is rebuilt with the prisoners it already has.

## What the first census found

On 11 December 2026 the Tāraṇ codebase held 671 files and 5,226 functions. 398 files were reached by something that runs on its own, and 48 were run by hand. Seven files sat idle, six were used only by tests, and 26 functions were never called by name anywhere. Forty files were exact copies of another file, in 20 pairs or groups.

The first version of the tool also reported five broken files. All five were false alarms. Two used newer Python syntax that the Mac's older Python could not read. Three pointed to files that exist but were skipped by the scan. The tool now runs under a newer Python when one is installed and checks the disk before calling anything missing. A census that cries wolf is as bad as no census.

### Limits

"Idle" means nothing calls the code by name. Code reached through plugins, string lookups or templates can look idle and still work. Nothing should be deleted on the census alone.

## Use it

Warden is free and open source under the MIT license: [github.com/sarangmaney/warden](https://github.com/sarangmaney/warden).

In Claude Code, type these two commands one after the other:

- `/plugin marketplace add sarangmaney/warden`
- `/plugin install warden@warden`

For ChatGPT, Gemini or any other assistant, the same method fits in one prompt: [PROMPT.md](https://github.com/sarangmaney/warden/blob/main/skills/warden/PROMPT.md).
