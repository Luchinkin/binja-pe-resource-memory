# binja-pe-resource-memory

A one-megabyte Windows program that takes more than 40 GB of memory to open in Binary Ninja 6.0.10905. The program calls `ExitProcess(42)` and does nothing else. The megabyte is a resource section that it never uses.

Write-up: [Ten Thousand Tables](https://stackwalk.ing/blog/ten-thousand-tables).

## Cause

The PE loader walks the resource directory with a list of tables it still has to read ([`peview.cpp`](https://github.com/Vector35/binaryninja-api/blob/775c3b5eed8598217b20e1087afe7aa092a9b4b1/view/pe/peview.cpp#L2980-L2998)). Two things protect the walk: a set of tables already read, and a limit of 10,000 tables. Both are checked when a table is taken off the list. Nothing is checked when a table is put on it, so a table that many others link to is listed once for each link.

In `tables.exe` every 16 bytes of the section read both as a table header with 65,535 entries and as two entries. The first half of the section is 32,768 tables, and each one links to all 32,768.

## Files

| Path | Contents |
|---|---|
| `tiny.c` | The program. |
| `gen.py` | Adds the resource section to `tiny.exe` and writes `tables.exe`. |
| `count.py` | Repeats the loader's walk on a file and counts tables, list items and warnings. |
| `pyproject.toml`, `uv.lock` | The Python dependencies of the two scripts, pinned. |

## Build

From an x64 Native Tools Command Prompt, with `clang-cl` and [uv](https://docs.astral.sh/uv/) on `PATH`:

```bat
clang-cl /nologo /O2 /GS- tiny.c /link /NODEFAULTLIB /ENTRY:entry /SUBSYSTEM:CONSOLE kernel32.lib
uv run gen.py
```

The first line gives `tiny.exe`, 2,048 bytes. The second writes `tables.exe`, 1,050,624 bytes, which exits with `42`.

`gen.py` prints `Section not found for RVA 0x0`. The file is written correctly.

## Count

```text
> uv run count.py tables.exe
tables read                     10,000
items added to the list    327,680,000
items still on the list    327,670,001
warnings written           327,670,000
stopped by the limit               yes
```

One item on the loader's list is 104 bytes, so the list alone comes to 32 GB before the limit applies.

## Reproduce

Open `tables.exe` in Binary Ninja 6.0.10905 on Windows. The window stops responding and memory grows by about 100 MB every second.

Save other work first, and end `binaryninja.exe` from Task Manager.

## Smaller files

With `TABLES` in `gen.py` set to 64 or 256, the walk runs out of new tables and ends on its own.

| `TABLES` | Items added to the list | Time to open | Peak memory | Kept afterwards |
|---|---|---|---|---|
| 64 | 2,097,152 | 24 s | 5.2 GB | 2.9 GB |
| 256 | 8,388,608 | 117 s | 16.1 GB | 6.8 GB |
| 32,768 | 327,680,000 at the limit | ended at 4:34 | over 40 GB | not reached |

The 32,768 row is `tables.exe`. The test ended the process when it passed 40 GB, so the walk was never seen to reach the limit.
