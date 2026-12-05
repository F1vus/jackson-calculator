# Jackson Network Calculator
## About project
The main objective of the project is to develop an application that enables the determination of the characteristics of a Jackson open-queueing network

---
## API - how to use(for optimization project)

```python
system = JacksonSystem(n, gamma, mu, P, m_start)
result = system.solve([3, 2, 2])   # chanel configuration
result.stable, result.total_length, result.total_time
```

---

You need Python 3 with Tkinter. Keep `gui_tk.py` and `jackson.py` in the same folder.

Open a terminal in that folder.

## Run

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy
python gui_tk.py
```

**Windows**

```bat
py -m venv .venv
.venv\Scripts\activate
pip install numpy
python gui_tk.py
```

## Build an app (optional)

Python does not need compiling to run. Do this only if you want an app you can double-click.

First do the steps in **Run**, close the program, then:

```bash
pip install pyinstaller
```

**macOS**

```bash
pyinstaller --windowed --name JacksonNetwork gui_tk.py
```

Result: `dist/JacksonNetwork.app`

**Windows**

```bat
pyinstaller --onefile --windowed --name JacksonNetwork gui_tk.py
```

Result: `dist\JacksonNetwork.exe`

Build on the system you want to use: a Mac builds only the Mac app, Windows builds only the `.exe`.

## Problems

- `No module named '_tkinter'`: install Python from python.org. With Homebrew, run `brew install python-tk`. On Ubuntu, run `sudo apt install python3-tk`.
- `No module named 'numpy'`: activate `.venv` and run `pip install numpy`.