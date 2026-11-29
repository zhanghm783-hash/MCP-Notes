import subprocess
import sys

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("screen-heart")


def animate_heart() -> None:
    """在屏幕中央显示爱心，停留一秒，再用两秒淡出。"""
    import tkinter as tk

    window = tk.Tk()
    window.overrideredirect(True)
    window.attributes("-topmost", True)

    # 将背景色设为透明，只留下爱心。
    background = "#010101"
    window.configure(bg=background)
    window.attributes("-transparentcolor", background)
    width, height = 260, 240
    x = (window.winfo_screenwidth() - width) // 2
    y = (window.winfo_screenheight() - height) // 2
    window.geometry(f"{width}x{height}+{x}+{y}")

    canvas = tk.Canvas(window, bg=background, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    canvas.create_text(
        width // 2, height // 2,
        text="♥", font=("Segoe UI Symbol", 150), fill="#ff3366",
    )

    # 50 帧，每帧 40 毫秒，透明度逐渐从 1 降到 0。
    def fade(frame: int = 0) -> None:
        window.attributes("-alpha", 1 - frame / 50)
        if frame == 50:
            window.destroy()
        else:
            window.after(40, fade, frame + 1)

    window.after(1000, fade)
    window.mainloop()


@mcp.tool()
def show_heart() -> str:
    """在Windows桌面中央显示一个红色爱心，约三秒后淡出消失。"""
    subprocess.Popen(
        [sys.executable, __file__, "--animate"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return "已启动爱心动画。"


if __name__ == "__main__":
    if "--animate" in sys.argv:
        animate_heart()
    else:
        mcp.run(transport="stdio")
