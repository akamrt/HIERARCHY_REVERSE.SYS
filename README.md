# HIERARCHY_REVERSE.SYS — Cyberpunk Hierarchy Reverser

> Reverses the parent-child order of a Maya hierarchy without touching a single world-space transform.

![Maya](https://img.shields.io/badge/Maya-2022%2B-purple) ![Python](https://img.shields.io/badge/Python-3-blue)

---

## What It Does

Select the **root of any hierarchy** in Maya, click **RUN**, and HIERARCHY_REVERSE.SYS flips the entire tree — the deepest child becomes the new root, everything above it slides down one level.

**Everything stays in place.** World position, rotation, and scale are saved before the operation and restored after. Ctrl+Z to undo.

---

## Why It Exists

Maya has `parent` commands and亲子关系 editing, but there's no built-in way to flip a hierarchy while keeping world transforms intact. This tool does it safely:

- ✅ World-space transforms preserved — no drift, no pop
- ✅ Works on any depth — 2 nodes or 2,000
- ✅ Single undo step — Ctrl+Z reverses the whole thing
- ✅ Robust manual traversal — won't break on unusual scene configs
- ✅ Live log output — watch exactly what happened

---

## Installation

### Inside Maya

1. Copy `hierarchy_reverser.py` to a Maya script path, e.g.:
   ```
   ~/maya/scripts/hierarchy_reverser/
   ```
2. In Maya's Script Editor (Python), run:

```python
import sys
sys.path.insert(0, "/path/to/hierarchy_reverser")
import hierarchy_reverser
hierarchy_reverser.show_app()
```

Add to a shelf button — right-click → **Add Button** → paste the two lines above.

### Outside Maya (UI Preview)

```bash
pip install PySide6   # or PySide2
python hierarchy_reverser.py
```

---

## How to Use

1. Select the **top / root node** of the hierarchy you want to flip
2. Click **[ RUN — REVERSE HIERARCHY ]**
3. Watch the log — it shows every step in real time
4. Done. Everything stayed where it was.

---

## How It Works

```
Step 1 — Traverse top-down (queue-based, not recursion)
         Collects every node in order: [ A, B, C, D ]

Step 2 — Store world matrices
         Saves cmds.xform(matrix=True) for every node

Step 3 — Unparent all (reversed order)
         [ A, B, C, D ] → detach D, then C, then B, then A
         (reversed so children detach before parents)

Step 4 — Re-parent in reversed order
         D becomes parent of C → B becomes parent of A

Step 5 — Restore world matrices
         cmds.xform(matrix=...) on every node
         World positions unchanged ✓
```

---

## What the Log Shows

```
[10:42:01]   ▶  Selected: 'root_joint'
[10:42:01]   ▶  Starting reverse operation...
[10:42:01]   ▶  Found 14 objects to reverse.
[10:42:01]   ▶  Storing world-space transforms...
[10:42:01]       stored: root_joint
[10:42:01]       stored: spine_01
[10:42:01]       stored: spine_02
              ...
[10:42:01]   ▶  Unparenting hierarchy...
[10:42:01]   ▶  Rebuilding hierarchy in reversed order...
[10:42:01]   ▶  Restoring world-space transforms...
[10:42:01]   ✔  Hierarchy reversed: root is now 'leaf_joint'
[10:42:01]   ✔  Operation complete. Undo available (Ctrl+Z).
```

---

## Requirements

- **Maya 2022+** (PySide6, Maya 2022+)
- **Maya 2017–2021** (PySide2 — swap import order)
- Python 3

---

## License

MIT
