# Step 2 evidence: a stranger clones the repo and runs it

Date: 2026-12-30. Written from real output. Only this computer's folder names were shortened, to `C:\empty-folder` and `C:\new-machine`.

The person following the README was a fresh subagent that had never seen the project. It had only the GitHub link. The step was not merged yet, so it cloned the step branch, at commit 3595d9b. The number of tests has grown since.

## First pass: an empty folder on this computer

```
Clone test, 2026-12-30 19:04:26 +05:30
Machine: Microsoft Windows 11 Home Single Language 10.0.26300.0

C:\empty-folder> git --version
git version 2.51.0.windows.1
[exit code 0, 0.1 s]

C:\empty-folder> uv --version
uv 0.12.19 (bea138450 2026-09-24 x86_64-pc-windows-msvc)
[exit code 0, 0.1 s]

C:\empty-folder> dir /b /a
[exit code 0, 0.0 s]

C:\empty-folder> git clone --branch step/02-repo-setup https://github.com/VinayakMokashi/supportorbit.git
Cloning into 'supportorbit'...
[exit code 0, 1.5 s]

C:\empty-folder> cd supportorbit

C:\empty-folder\supportorbit> git log -1 --oneline
3595d9b Key scan: require a letter or digit at the start of an email address
[exit code 0, 0.1 s]

C:\empty-folder\supportorbit> uv sync
Using CPython 3.12.3 interpreter at: C:\Python312\python.exe
Creating virtual environment at: .venv
Resolved 13 packages in 2ms
   Building supportorbit @ file:///C:/empty-folder/supportorbit
      Built supportorbit @ file:///C:/empty-folder/supportorbit
Prepared 1 package in 82ms
Installed 13 packages in 356ms
 + annotated-types==0.9.0
 + colorama==0.4.6
 + iniconfig==2.3.1
 + packaging==26.4
 + pluggy==1.7.0
 + pydantic==2.14.4
 + pydantic-core==2.50.5
 + pygments==2.21.1
 + pytest==9.2.0
 + pyyaml==6.0.5
 + supportorbit==0.1.0 (from file:///C:/empty-folder/supportorbit)
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
[exit code 0, 0.6 s]

C:\empty-folder\supportorbit> uv run supportorbit --version
supportorbit 0.1.0
[exit code 0, 0.9 s]

C:\empty-folder\supportorbit> uv run pytest
..............................................                           [100%]
46 passed in 2.11s
[exit code 0, 4.4 s]

C:\empty-folder\supportorbit> git config core.hooksPath .githooks
[exit code 0, 0.1 s]

C:\empty-folder\supportorbit> uv run python scripts/scan_secrets.py
Key scan: clean.
[exit code 0, 0.6 s]

C:\empty-folder\supportorbit> git status --short
[exit code 0, 0.2 s]
```

## Second pass: as if on a new computer

Python and all cached downloads were hidden, so `uv` had to fetch everything itself.

```
Second pass, 2026-12-30 19:04:53 +05:30: the same README steps as if this were a new machine.
The installed Pythons and the uv cache are hidden with these settings, everything else is the same:
UV_CACHE_DIR=C:\new-machine\uv-cache (empty), UV_PYTHON_INSTALL_DIR=C:\new-machine\uv-python (empty), UV_PYTHON_PREFERENCE=only-managed

C:\new-machine> git clone --branch step/02-repo-setup https://github.com/VinayakMokashi/supportorbit.git
Cloning into 'supportorbit'...
[exit code 0, 1.4 s]

C:\new-machine> cd supportorbit

C:\new-machine\supportorbit> uv sync
Downloading cpython-3.12.14-windows-x86_64-none (download) (21.0MiB)
 Downloaded cpython-3.12.14-windows-x86_64-none (download)
Using CPython 3.12.14
Creating virtual environment at: .venv
Resolved 13 packages in 2ms
   Building supportorbit @ file:///C:/new-machine/supportorbit
      Built supportorbit @ file:///C:/new-machine/supportorbit
Downloading pygments (1.2MiB)
Downloading pydantic-core (2.2MiB)
 Downloaded pydantic-core
 Downloaded pygments
Prepared 13 packages in 935ms
Installed 13 packages in 365ms
 + annotated-types==0.9.0
 + colorama==0.4.6
 + iniconfig==2.3.1
 + packaging==26.4
 + pluggy==1.7.0
 + pydantic==2.14.4
 + pydantic-core==2.50.5
 + pygments==2.21.1
 + pytest==9.2.0
 + pyyaml==6.0.5
 + supportorbit==0.1.0 (from file:///C:/new-machine/supportorbit)
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
[exit code 0, 10.1 s]

C:\new-machine\supportorbit> uv run supportorbit --version
supportorbit 0.1.0
[exit code 0, 2.4 s]

C:\new-machine\supportorbit> uv run pytest
..............................................                           [100%]
46 passed in 1.82s
[exit code 0, 4.8 s]

C:\new-machine\supportorbit> uv run python --version
Python 3.12.14
[exit code 0, 0.2 s]

C:\new-machine\supportorbit> uv run python scripts/scan_secrets.py
Key scan: clean.
[exit code 0, 0.5 s]

C:\new-machine\supportorbit> git status --short
[exit code 0, 0.1 s]
```

## The key scan blocks a push

Run in a throwaway clone that pushes to a local folder. The key in step 2 is fake.

```
1. Push with nothing wrong:
   Key scan: clean.
   exit code 0
2. Push after committing a fake key:
   history, commit 117c9a1: Anthropic key
   leak.txt:1: Anthropic key
   Key scan: 2 problem(s) found.
   error: failed to push some refs to '../remote.git'
   exit code 1
3. Push after deleting the file again (the key is still in the history):
   history, commit 117c9a1: Anthropic key
   Key scan: 1 problem(s) found.
   error: failed to push some refs to '../remote.git'
   exit code 1
Branches that reached the remote:
   refs/heads/clean
```
