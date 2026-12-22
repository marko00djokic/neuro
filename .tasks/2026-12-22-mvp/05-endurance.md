# Endurance run

30 minutes at 120x35 in a pseudo terminal, default settings, commit `3f4cebf`, on the user's machine, 2026-12-22. Tests and other commands ran next to it during the first minutes.

| After | Memory (RSS) | CPU of one core, average so far |
|---|---|---|
| 1 min | 54.1 MB | 19.0% |
| 5 min | 58.1 MB | 20.8% |
| 10 min | 58.6 MB | 21.1% |
| 20 min | 59.0 MB | 21.0% |
| 29 min | 59.4 MB | 20.9% |

- Limits are 150 MB and 25%. Single minutes reached 24.9%.
- After the first 5 minutes memory grew by 1.3 MB in 24 minutes, slowing down. That counts as flat here; a run of many hours has not been tested.
- It exited by itself with code 0 and without a traceback.
- The CPU used by the terminal emulator itself was not measured.
