import ctypes
from PyQt6.QtCore import QObject, pyqtSignal
from pynput import keyboard, mouse

WM_MOUSEWHEEL = 0x020A


def normalize_key(key) -> str:
    """Convert a pynput key object into a lowercase string identifier."""
    if isinstance(key, keyboard.Key):
        return key.name.lower()
    if isinstance(key, keyboard.KeyCode):
        if key.char:
            return key.char.lower()
        if key.vk is not None:
            if 124 <= key.vk <= 135:
                return f"f{key.vk - 111}"
            return f"vk_{key.vk}"
    return str(key).lower()


class GlobalHooks(QObject):
    """Global keyboard & mouse-wheel listener emitting Qt signals."""

    activated = pyqtSignal()
    deactivated = pyqtSignal()
    scrolled = pyqtSignal(int)  # +1 = next, -1 = prev

    def __init__(self, activation_key: str = "f13"):
        super().__init__()
        self.activation_key = activation_key.lower()
        self._is_held = False
        self._kb_listener: keyboard.Listener | None = None
        self._mouse_listener: mouse.Listener | None = None

    def set_activation_key(self, key_name: str) -> None:
        self.activation_key = key_name.lower()
        self._is_held = False

    def start(self) -> None:
        self._kb_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release,
        )
        self._mouse_listener = mouse.Listener(
            win32_event_filter=self._win32_mouse_filter,
        )
        self._kb_listener.start()
        self._mouse_listener.start()

    def stop(self) -> None:
        if self._kb_listener:
            self._kb_listener.stop()
        if self._mouse_listener:
            self._mouse_listener.stop()

    def _on_key_press(self, key) -> None:
        if normalize_key(key) == self.activation_key and not self._is_held:
            self._is_held = True
            self.activated.emit()

    def _on_key_release(self, key) -> None:
        if normalize_key(key) == self.activation_key and self._is_held:
            self._is_held = False
            self.deactivated.emit()

    def _win32_mouse_filter(self, msg: int, data) -> bool:
        """Intercept and suppress mouse wheel events while the activation key is held."""
        if self._is_held and msg == WM_MOUSEWHEEL:
            delta = ctypes.c_short(data.mouseData >> 16).value
            if delta != 0:
                step = 1 if delta < 0 else -1
                self.scrolled.emit(step)
            if self._mouse_listener:
                self._mouse_listener.suppress_event()
            return False
        return True
