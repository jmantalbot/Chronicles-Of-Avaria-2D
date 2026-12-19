import ctypes
from ctypes import wintypes
from OpenGL.GL import *

gdi32 = ctypes.windll.gdi32
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
LRESULT = ctypes.c_longlong 
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM)
user32.DefWindowProcW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
WS_POPUP = WS_POPUP = 0x80000000
SM_CXSCREEN = 0
SM_CYSCREEN = 1
width = user32.GetSystemMetrics(SM_CXSCREEN)
height = user32.GetSystemMetrics(SM_CYSCREEN)


def py_window_proc(hwnd, msg, wparam, lparam):
    if msg == 0x0002: ## Quit 
        user32.PostQuitMessage(0)
        return 0
    if msg == 0x0100:
        if wparam == 0x1B:
            user32.DestroyWindow(hwnd)
            return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

class WNDCLASSEX(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint), ("style", ctypes.c_uint),
        ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HANDLE),
        ("hIcon", wintypes.HANDLE), ("hCursor", wintypes.HANDLE),
        ("hBrush", wintypes.HANDLE), ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HANDLE)
    ]

def create_window():
    hinst = kernel32.GetModuleHandleW(None)
    class_name = "MetroidVaniaWindow"
    
    wnd_proc_ptr = WNDPROC(py_window_proc)
    
    wc = WNDCLASSEX()
    wc.cbSize = ctypes.sizeof(WNDCLASSEX)
    wc.lpfnWndProc = wnd_proc_ptr
    wc.hInstance = hinst
    wc.lpszClassName = class_name
    wc.hCursor = user32.LoadCursorW(None, 32512)
    wc.hBrush = gdi32.CreateSolidBrush(0x000000)  ## TO REMOVE: This is so that we know the window is there.

    user32.RegisterClassExW(ctypes.byref(wc))

    hwnd = user32.CreateWindowExW(
        0, class_name, "MetroidVania",
        WS_POPUP, 
        0, 0, width, height,
        None, None, hinst, None
    )

    user32.ShowWindow(hwnd, 5)
    user32.SetWindowPos(hwnd, -1, 0, 0, width, height, 0x0040)
    
    msg = wintypes.MSG()
    while True:
        if user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            if msg.message == 0x0012:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        else:
            pass

if __name__ == "__main__":
    create_window()