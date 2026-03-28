"""
HIERARCHY_REVERSE.SYS — Cyberpunk Hierarchy Reverser
Reverses the parent-child order of a selected hierarchy without
changing any object's world-space position, rotation, or scale.

Usage:
    import sys
    sys.path.insert(0, "/path/to/hierarchy_reverser")
    import hierarchy_reverser
    hierarchy_reverser.show_app()

Or in Maya's Script Editor (Python):
    import hierarchy_reverser
    hierarchy_reverser.show_app()

Outside Maya: python hierarchy_reverser.py
"""

import sys
import math
import datetime

try:
    import maya.cmds as cmds
    IN_MAYA = True
except ImportError:
    IN_MAYA = False

if IN_MAYA:
    from maya.app.general.mayaMixin import MayaQWidgetDockableMixin

try:
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QTextEdit, QLabel, QFrame, QGraphicsDropShadowEffect,
        QScrollArea
    )
    from PySide6.QtCore import Qt, QTimer, Signal, QSize
    from PySide6.QtGui import QFont, QColor, QPainter, QTextCharFormat, QTextCursor
except ImportError:
    try:
        from PySide2.QtWidgets import (
            QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
            QPushButton, QTextEdit, QLabel, QFrame, QGraphicsDropShadowEffect,
            QScrollArea
        )
        from PySide2.QtCore import Qt, Signal
        from PySide2.QtGui import QFont, QColor, QPainter, QTextCharFormat, QTextCursor
    except ImportError:
        raise ImportError("PySide6 or PySide2 required")


# ─────────────────────────────────────────────
#  CONSTANTS — Cyberpunk Style System
# ─────────────────────────────────────────────
BG_VOID  = "#05060a"
BG_PANEL = "rgba(10, 12, 18, 0.82)"
CYAN     = "#00f3ff"
GREEN    = "#55ff55"
ORANGE   = "#f97316"
RED_WARN = "#ff4444"
PINK     = "#ff00ea"
GREY_DIM = "#1e2330"

FONT_SCIFI = "Segoe UI" if sys.platform == "win32" else "Helvetica Neue"
FONT_RETRO  = "Courier New" if sys.platform == "win32" else "Courier"


# ─────────────────────────────────────────────
#  SCANLINE HEADER
# ─────────────────────────────────────────────
class ScanlineHeader(QFrame):
    def __init__(self, title="HIERARCHY_REVERSE.SYS", version="V1.0"):
        super().__init__()
        self.setStyleSheet(
            f"background-color: rgba(0,0,0,0.65); "
            f"border-bottom: 1px solid rgba(0,243,255,0.22);"
        )
        self.setFixedHeight(52)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)

        title_lbl = QLabel(title)
        title_lbl.setFont(QFont(FONT_RETRO, 13, QFont.Bold))
        title_lbl.setStyleSheet(f"color: {CYAN}; background: transparent;")
        layout.addWidget(title_lbl)
        layout.addStretch()

        right = QWidget()
        right.setStyleSheet("background: transparent;")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 8, 0, 6)
        rl.setAlignment(Qt.AlignRight)

        ver = QLabel(version)
        ver.setFont(QFont(FONT_RETRO, 7))
        ver.setStyleSheet(f"color: rgba(0,243,255,0.55); background: transparent;")
        dots = QLabel("● ● ●")
        dots.setFont(QFont(FONT_RETRO, 6))
        dots.setStyleSheet(f"color: {CYAN}; letter-spacing: 2px; background: transparent;")
        rl.addWidget(ver)
        rl.addWidget(dots)
        layout.addWidget(right)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setOpacity(0.12)
        for y in range(0, self.height(), 3):
            painter.fillRect(0, y, self.width(), 2, QColor("#000000"))


# ─────────────────────────────────────────────
#  LOG CONSOLE — Styled terminal output
# ─────────────────────────────────────────────
class LogConsole(QTextEdit):
    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setFont(QFont(FONT_RETRO, 9))
        self.setStyleSheet(f"""
            QTextEdit {{
                background-color: #030408;
                color: {CYAN};
                border: 1px solid rgba(0,243,255,0.15);
                border-radius: 3px;
                padding: 10px;
            }}
            QTextEdit QScrollBar:vertical {{
                border: none;
                background: rgba(0,243,255,0.04);
                width: 6px;
            }}
            QTextEdit QScrollBar::handle:vertical {{
                background: rgba(0,243,255,0.25);
                border-radius: 3px;
            }}
        """)
        self.zoom = 0

    def log(self, text, color=None, bold=False, timestamp=True):
        if color is None:
            color = CYAN
        now = datetime.datetime.now().strftime("%H:%M:%S")
        prefix = f"[{now}] " if timestamp else "       "

        fmt = QTextCharFormat()
        fmt.setFont(QFont(FONT_RETRO, 9))
        if bold:
            fmt.setFontWeight(QFont.Bold)

        # Colour
        c = QColor(color)
        fmt.setForeground(c)

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)

        if bold:
            cursor.insertText(prefix, fmt)
            fmt.setForeground(QColor(color))
            cursor.insertText(text + "\n", fmt)
        else:
            # Timestamp in dim
            ts_fmt = QTextCharFormat()
            ts_fmt.setFont(QFont(FONT_RETRO, 9))
            ts_fmt.setForeground(QColor(GREY_DIM))
            cursor.insertText(prefix, ts_fmt)

            cursor.insertText(text + "\n", fmt)

        # Auto-scroll
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())

    def log_ok(self, text):
        self.log(f"  ✔  {text}", color=GREEN, bold=True)

    def log_warn(self, text):
        self.log(f"  ⚠  {text}", color=ORANGE, bold=True)

    def log_err(self, text):
        self.log(f"  ✖  {text}", color=RED_WARN, bold=True)

    def log_info(self, text):
        self.log(f"  ▶  {text}", color=CYAN)

    def log_dim(self, text):
        self.log(f"      {text}", color=GREY_DIM, timestamp=False)


# ─────────────────────────────────────────────
#  NEON BUTTON
# ─────────────────────────────────────────────
def neon_button(label, color=CYAN, height=42):
    btn = QPushButton(f"[ {label.upper()} ]")
    btn.setFont(QFont(FONT_SCIFI, 10, QFont.Bold))
    btn.setFixedHeight(height)
    btn.setCursor(Qt.PointingHandCursor)
    r = int(color[1:3], 16)
    g = int(color[3:5], 16)
    b = int(color[5:7], 16)
    btn.setStyleSheet(
        f"QPushButton {{"
        f"  background-color: rgba({r},{g},{b},0.07);"
        f"  color: {color};"
        f"  border: 1px solid rgba({r},{g},{b},0.35);"
        f"  border-radius: 2px;"
        f"  padding: 4px 12px;"
        f"}}"
        f"QPushButton:hover {{"
        f"  background-color: rgba({r},{g},{b},0.18);"
        f"  border: 1px solid {color};"
        f"}}"
        f"QPushButton:pressed {{"
        f"  background-color: rgba({r},{g},{b},0.30);"
        f"}}"
    )
    glow = QGraphicsDropShadowEffect(btn)
    glow.setBlurRadius(10)
    glow.setOffset(0, 0)
    glow.setColor(QColor(color, 60))
    btn.setGraphicsEffect(glow)
    return btn


# ─────────────────────────────────────────────
#  HIERARCHY REVERSER — Core Algorithm
# ─────────────────────────────────────────────
def reverse_hierarchy(top_node, log=None):
    """
    Reverses the parent-child order of a hierarchy without changing
    world-space transforms of any object.
    """
    def _log(msg, fn=None):
        if log:
            fn(msg) if fn else log.log_info(msg)
        else:
            print(msg)

    _log("Starting hierarchy traversal...", log_info)
    hierarchy_long_names = []
    nodes_to_process = [top_node]

    # Manual top-down traversal — safe against unusual scene configs
    while nodes_to_process:
        current = nodes_to_process.pop(0)
        hierarchy_long_names.append(current)
        children = cmds.listRelatives(current, children=True, type='transform', fullPath=True) or []
        nodes_to_process.extend(children)

    if len(hierarchy_long_names) < 2:
        _log("Selected object has no children to reverse.", log_warn)
        return False

    _log(f"Found {len(hierarchy_long_names)} objects to reverse.", log_ok)

    # Store world matrices + short names
    _log("Storing world-space transforms...", log_info)
    world_matrices = {}
    short_names_in_order = []
    for long_name in hierarchy_long_names:
        world_matrices[long_name] = cmds.xform(
            long_name, query=True, matrix=True, worldSpace=True
        )
        short_names_in_order.append(long_name.split('|')[-1])
        _log_dim(f"  stored: {long_name.split('|')[-1]}")

    # Unparent all — iterate reversed so children detach before parents
    _log("Unparenting hierarchy...", log_info)
    for long_name in reversed(hierarchy_long_names):
        if cmds.objExists(long_name) and cmds.listRelatives(long_name, parent=True):
            cmds.parent(long_name, world=True)
            _log_dim(f"  detached: {long_name.split('|')[-1]}")

    # Re-parent in reversed order
    _log("Rebuilding hierarchy in reversed order...", log_info)
    reversed_names = list(reversed(short_names_in_order))
    for i in range(len(reversed_names) - 1):
        parent_node = reversed_names[i]
        child_node  = reversed_names[i + 1]
        if cmds.objExists(child_node) and cmds.objExists(parent_node):
            cmds.parent(child_node, parent_node)
            _log_dim(f"  {child_node} → {parent_node}")

    # Restore world transforms
    _log("Restoring world-space transforms...", log_info)
    for long_name, matrix in world_matrices.items():
        short = long_name.split('|')[-1]
        if cmds.objExists(short):
            cmds.xform(short, matrix=matrix, worldSpace=True)
            _log_dim(f"  restored: {short}")

    _log(f"Hierarchy reversed: root is now '{reversed_names[0]}'", log_ok)
    return True


# ─────────────────────────────────────────────
#  MAIN WINDOW
# ─────────────────────────────────────────────
if IN_MAYA:
    class HierarchyReverseBase(MayaQWidgetDockableMixin, QMainWindow):
        pass
else:
    class HierarchyReverseBase(QMainWindow):
        pass


class HierarchyReverserWindow(HierarchyReverseBase):
    def __init__(self):
        super().__init__()
        self.setObjectName("HierarchyReverserDock")
        self.setWindowTitle("Hierarchy Reverser")
        self.resize(500, 600)
        self.setMinimumWidth(300)
        self.setStyleSheet(f"background-color: {BG_VOID};")

        self._build_ui()

    def _build_ui(self):
        cw = QWidget()
        self.setCentralWidget(cw)
        root = QVBoxLayout(cw)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # Header
        root.addWidget(ScanlineHeader("HIERARCHY_REVERSE.SYS", "V1.0_MAYA"))

        # Info panel
        info = QLabel(
            "Reverses a hierarchy so the bottom-most child becomes the root.\n"
            "No object moves in world space — transforms are preserved."
        )
        info.setFont(QFont(FONT_SCIFI, 8))
        info.setStyleSheet(f"color: rgba(0,243,255,0.5); background: transparent;")
        info.setWordWrap(True)
        root.addWidget(info)

        # Log
        self._log = LogConsole()
        self._log.setMinimumHeight(280)
        root.addWidget(self._log)

        # Buttons
        btn_run = neon_button("RUN — REVERSE HIERARCHY", GREEN, 48)
        btn_run.clicked.connect(self._do_reverse)
        root.addWidget(btn_run)

        btn_clear = neon_button("CLEAR LOG", CYAN, 32)
        btn_clear.clicked.connect(lambda: self._log.clear())
        root.addWidget(btn_clear)

        self._log.log_dim("Select the TOP node of the hierarchy in Maya, then click RUN.")

    def _do_reverse(self):
        if not IN_MAYA:
            self._log.log_err("This tool requires Maya. Run inside Maya.")
            return

        selection = cmds.ls(sl=True, long=True, type='transform') or []

        if not selection:
            self._log.log_err("Nothing selected. Select the top node of the hierarchy.")
            return

        if len(selection) > 1:
            self._log.log_err("Multiple items selected. Select only the top node.")
            return

        top_node = selection[0]
        self._log.log_info(f"Selected: '{top_node.split('|')[-1]}'")
        self._log.log_info("Starting reverse operation...")

        cmds.undoInfo(openChunk=True)
        try:
            success = reverse_hierarchy(top_node, self._log)
        except Exception as e:
            self._log.log_err(f"Error: {e}")
            success = False
        finally:
            cmds.undoInfo(closeChunk=True)

        if success:
            self._log.log_ok("Operation complete. Undo available (Ctrl+Z).")


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
_window_instance = None

def show_app():
    global _window_instance
    app = QApplication.instance()
    is_new = False
    if not app:
        app = QApplication(sys.argv)
        is_new = True

    if _window_instance:
        try:
            _window_instance.close()
            _window_instance.deleteLater()
        except Exception:
            pass

    if IN_MAYA and cmds.workspaceControl("HierarchyReverserDockWorkspaceControl", exists=True):
        cmds.deleteUI("HierarchyReverserDockWorkspaceControl")

    _window_instance = HierarchyReverserWindow()
    if IN_MAYA:
        _window_instance.show(dockable=True, floating=True)
    else:
        _window_instance.show()
        if is_new:
            sys.exit(app.exec_())


if __name__ == "__main__":
    show_app()
