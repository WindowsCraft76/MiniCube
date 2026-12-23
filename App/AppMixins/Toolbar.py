import contextlib
from Platform import IS_WINDOWS


class ToolbarMixin:

    def _find_toolbar_index_by_label(self, label):
        try:
            end = self.toolbar.index("end")
            if end is None:
                return None
            for i in range(end + 1):
                try:
                    lbl = self.toolbar.entrycget(i, "label")
                    if lbl == label:
                        return i
                except Exception:
                    continue
        except Exception:
            return None
        return None

    def _set_notification(self, key, label, command):
        self._notifications = {key: (label, command)}
        self._render_notifications()

    def _clear_notification(self, key):
        if key in self._notifications:
            self._notifications = {}
            self._render_notifications()

    def _render_notifications(self):
        with contextlib.suppress(Exception):
            end = self.toolbar.index("end")
            for i in range(end, self._notif_anchor_index - 1, -1):
                self.toolbar.delete(i)
            for label, command in self._notifications.values():
                self.toolbar.add_command(label=label, command=command)
        self._redraw_menubar()

    def _redraw_menubar(self):
        if not IS_WINDOWS:
            return
        with contextlib.suppress(Exception):
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            user32.GetAncestor.restype = wintypes.HWND
            user32.GetMenu.argtypes = [wintypes.HWND]
            user32.GetMenu.restype = wintypes.HMENU
            user32.DrawMenuBar.argtypes = [wintypes.HWND]

            candidates = []
            with contextlib.suppress(Exception):
                frame = self.root.wm_frame()
                if frame:
                    candidates.append(int(frame, 16))
            with contextlib.suppress(Exception):
                candidates.append(user32.GetAncestor(self.root.winfo_id(), 2))

            hwnd = next((h for h in candidates if h and user32.GetMenu(h)), candidates[0] if candidates else 0)
            if hwnd:
                user32.DrawMenuBar(hwnd)