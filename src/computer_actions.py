import ctypes
from ctypes import wintypes
import subprocess

class ComputerActions:

    def __init__(self):

        self.user32 = ctypes.WinDLL(
            "user32",
            use_last_error=True
        )

        self.user32.GetForegroundWindow.restype = wintypes.HWND

        self.user32.ShowWindow.argtypes = [
            wintypes.HWND,
            ctypes.c_int
        ]

        self.user32.IsZoomed.argtypes = [
            wintypes.HWND
        ]

        self.user32.IsZoomed.restype = ctypes.c_int

        self.user32.PostMessageW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM
        ]

        self.user32.GetClassNameW.argtypes = [
            wintypes.HWND,
            wintypes.LPWSTR,
            ctypes.c_int
        ]

    # --------------------------------------------------
    # Active window
    # --------------------------------------------------

    def get_active_window(self):

        hwnd = self.user32.GetForegroundWindow()

        if not hwnd:
            return None

        class_name = ctypes.create_unicode_buffer(256)

        self.user32.GetClassNameW(
            hwnd,
            class_name,
            256
        )

        # Don't manipulate the Windows desktop shell.

        if class_name.value in [
            "Progman",
            "WorkerW",
            "Shell_TrayWnd"
        ]:

            return None

        return hwnd

    # --------------------------------------------------
    # Keyboard shortcuts
    # --------------------------------------------------

    def press_hotkey(self, *keys):

        KEYEVENTF_KEYUP = 0x0002

        for key in keys:

            self.user32.keybd_event(
                key, 0, 0, 0
            )

        for key in reversed(keys):

            self.user32.keybd_event(
                key, 0, KEYEVENTF_KEYUP, 0
            )

    # --------------------------------------------------
    # Window actions
    # --------------------------------------------------

    def maximize_restore(self):

        hwnd = self.get_active_window()

        if not hwnd:
            return False

        if self.user32.IsZoomed(hwnd):

            self.user32.ShowWindow(hwnd, 9)

        else:

            self.user32.ShowWindow(hwnd, 3)

        return True

    def minimize(self):

        hwnd = self.get_active_window()

        if not hwnd:
            return False

        self.user32.ShowWindow(hwnd, 6)

        return True

    def close_window(self):

        hwnd = self.get_active_window()

        if not hwnd:
            return False

        WM_CLOSE = 0x0010

        return bool(
            self.user32.PostMessageW(
                hwnd,
                WM_CLOSE,
                0,
                0
            )
        )

    # --------------------------------------------------
    # General actions
    # --------------------------------------------------

    def task_view(self):

        VK_LWIN = 0x5B
        VK_TAB = 0x09

        self.press_hotkey(
            VK_LWIN,
            VK_TAB
        )

        return True

    def show_desktop(self):

        VK_LWIN = 0x5B
        VK_D = 0x44

        self.press_hotkey(
            VK_LWIN,
            VK_D
        )

        return True

    def toggle_mute(self):

        VK_VOLUME_MUTE = 0xAD

        self.press_hotkey(
            VK_VOLUME_MUTE
        )

        return True

    def open_explorer(self):

        subprocess.Popen(["explorer.exe"])

        return True

    def open_task_manager(self):

        subprocess.Popen(["taskmgr.exe"])

        return True

    # --------------------------------------------------
    # Action dispatcher
    # --------------------------------------------------

    def execute(self, action):

        actions = {

            "TASK_VIEW": self.task_view,

            "SHOW_DESKTOP": self.show_desktop,

            "MAXIMIZE_RESTORE": self.maximize_restore,

            "MINIMIZE": self.minimize,

            "CLOSE": self.close_window,

            "LOCK_SCREEN": self.lock_screen,

            "MUTE": self.toggle_mute,

            "EXPLORER": self.open_explorer,

            "TASK_MANAGER": self.open_task_manager
        }

        if action not in actions:

            return False

        try:

            return actions[action]()

        except Exception as error:

            print(
                f"Action failed: {error}"
            )

            return False

    # --------------------------------------------------
    # Lock screen
    # --------------------------------------------------

    def lock_screen(self):

        return bool(
            self.user32.LockWorkStation()
        )