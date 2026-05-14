import tkinter as tk
from tkinter import ttk, messagebox
import winsound
import json
import os
from pathlib import Path

SETTINGS_FILE = Path(__file__).parent / ".pomodoro_settings.json"


class PomodoroTimer:
    COLOR_WORK = "#E53935"
    COLOR_SHORT_BREAK = "#43A047"
    COLOR_LONG_BREAK = "#1E88E5"
    COLOR_BG = "#FAFAFA"
    COLOR_SURFACE = "#FFFFFF"
    COLOR_TEXT = "#212121"
    COLOR_SUBTEXT = "#757575"
    COLOR_PROGRESS_BG = "#E0E0E0"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.geometry("380x500")
        self.root.minsize(320, 440)
        self.root.configure(bg=self.COLOR_BG)

        if getattr(self, "iconbitmap", None):
            try:
                self.root.iconbitmap(default="")
            except Exception:
                pass

        self.phase = "work"
        self.running = False
        self.after_id = None
        self.sessions_completed = 0

        self.settings = {"work": 25, "short_break": 5, "long_break": 15, "always_on_top": False}
        self.load_settings()
        self.durations = {}
        self._apply_durations()
        self.remaining = self.durations[self.phase]
        self.total_seconds = self.durations[self.phase]

        self.setup_styles()
        self.setup_ui()
        self.update_display()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    # ── settings persistence ──────────────────────────────────────────

    def load_settings(self):
        try:
            if SETTINGS_FILE.exists():
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                for k in self.settings:
                    if k in data:
                        self.settings[k] = data[k]
        except Exception:
            pass

    def save_settings(self):
        try:
            SETTINGS_FILE.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
        except Exception:
            pass

    def _apply_durations(self):
        self.durations = {
            "work": self.settings["work"] * 60,
            "short_break": self.settings["short_break"] * 60,
            "long_break": self.settings["long_break"] * 60,
        }

    # ── ttk styles ────────────────────────────────────────────────────

    def setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TFrame", background=self.COLOR_BG)
        style.configure("Card.TFrame", background=self.COLOR_SURFACE)

        style.configure("Title.TLabel",
                        background=self.COLOR_BG,
                        foreground=self.COLOR_TEXT,
                        font=("Microsoft YaHei UI", 18, "bold"))

        style.configure("Timer.TLabel",
                        background=self.COLOR_SURFACE,
                        foreground=self.COLOR_TEXT,
                        font=("Consolas", 48, "bold"))

        style.configure("Phase.TLabel",
                        background=self.COLOR_SURFACE,
                        foreground=self.COLOR_SUBTEXT,
                        font=("Microsoft YaHei UI", 12))

        style.configure("Session.TLabel",
                        background=self.COLOR_SURFACE,
                        foreground=self.COLOR_SUBTEXT,
                        font=("Microsoft YaHei UI", 10))

        style.configure("Small.TLabel",
                        background=self.COLOR_BG,
                        foreground=self.COLOR_SUBTEXT,
                        font=("Microsoft YaHei UI", 9))

        style.configure("Control.TButton",
                        font=("Microsoft YaHei UI", 11, "bold"),
                        padding=(20, 8))

        style.configure("Work.TButton",
                        font=("Microsoft YaHei UI", 11, "bold"),
                        padding=(20, 8))

        style.configure("Opt.TButton",
                        font=("Microsoft YaHei UI", 9),
                        padding=(8, 4))

        style.configure("TCheckbutton",
                        background=self.COLOR_BG,
                        font=("Microsoft YaHei UI", 9))

        style.configure("TProgressbar",
                        thickness=8,
                        troughcolor=self.COLOR_PROGRESS_BG)

        style.configure("TScale", background=self.COLOR_BG)

    # ── UI construction ───────────────────────────────────────────────

    def setup_ui(self):
        # Title
        title = ttk.Label(self.root, text="番茄钟", style="Title.TLabel")
        title.pack(pady=(24, 12))

        # Timer card
        card = ttk.Frame(self.root, style="Card.TFrame", relief="solid", borderwidth=1)
        card.pack(padx=24, pady=(0, 12), fill="x")

        self.timer_label = ttk.Label(card, text="25:00", style="Timer.TLabel")
        self.timer_label.pack(pady=(20, 8))

        self.phase_label = ttk.Label(card, text="工作中", style="Phase.TLabel")
        self.phase_label.pack()

        self.session_label = ttk.Label(card, text="已完成: 0 个番茄", style="Session.TLabel")
        self.session_label.pack(pady=(4, 16))

        # Progress bar
        self.progress = ttk.Progressbar(self.root, mode="determinate", style="TProgressbar")
        self.progress.pack(padx=24, pady=(0, 16), fill="x")

        # Control buttons
        btn_frame = ttk.Frame(self.root, style="TFrame")
        btn_frame.pack(pady=(0, 16))

        self.start_btn = ttk.Button(btn_frame, text="开始", style="Control.TButton",
                                     command=self.start_timer)
        self.start_btn.pack(side="left", padx=6)

        self.pause_btn = ttk.Button(btn_frame, text="暂停", style="Control.TButton",
                                     command=self.pause_timer)
        self.pause_btn.pack(side="left", padx=6)
        self.pause_btn.state(["disabled"])

        self.reset_btn = ttk.Button(btn_frame, text="重置", style="Control.TButton",
                                     command=self.reset_timer)
        self.reset_btn.pack(side="left", padx=6)

        # Options row
        opt_frame = ttk.Frame(self.root, style="TFrame")
        opt_frame.pack(padx=24, pady=(0, 8), fill="x")

        self.top_var = tk.BooleanVar(value=self.settings["always_on_top"])
        cb = ttk.Checkbutton(opt_frame, text="窗口置顶", variable=self.top_var,
                             command=self.toggle_always_on_top, style="TCheckbutton")
        cb.pack(side="left")

        settings_btn = ttk.Button(opt_frame, text="设置", style="Opt.TButton",
                                  command=self.open_settings)
        settings_btn.pack(side="right")

        # Dots indicator
        self.dots_frame = ttk.Frame(self.root, style="TFrame")
        self.dots_frame.pack(pady=(4, 0))

        self.dot_labels = []
        for i in range(4):
            dot = ttk.Label(self.dots_frame, text="○", style="Small.TLabel")
            dot.pack(side="left", padx=4)
            self.dot_labels.append(dot)

        # Apply always-on-top from saved settings
        if self.settings["always_on_top"]:
            self.root.attributes("-topmost", True)

    # ── timer logic ───────────────────────────────────────────────────

    def start_timer(self):
        if self.running:
            return
        self.running = True
        self.start_btn.state(["disabled"])
        self.pause_btn.state(["!disabled"])
        self._schedule_tick()

    def pause_timer(self):
        if not self.running:
            return
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.start_btn.state(["!disabled"])
        self.pause_btn.state(["disabled"])

    def reset_timer(self):
        was_running = self.running
        self.pause_timer()
        self.remaining = self.durations[self.phase]
        self.total_seconds = self.durations[self.phase]
        self.update_display()
        if was_running:
            self.start_timer()

    def _schedule_tick(self):
        if not self.running:
            return
        self.after_id = self.root.after(1000, self._tick)

    def _tick(self):
        if not self.running:
            return
        self.remaining -= 1
        if self.remaining <= 0:
            self.remaining = 0
            self.update_display()
            self._on_timer_end()
            return
        self.update_display()
        self._schedule_tick()

    def _on_timer_end(self):
        self.running = False
        self.after_id = None
        self.start_btn.state(["!disabled"])
        self.pause_btn.state(["disabled"])

        if self.phase == "work":
            self.sessions_completed += 1

        self.notify()
        self.switch_phase()
        self.update_display()

    def switch_phase(self):
        if self.phase == "work":
            if self.sessions_completed > 0 and self.sessions_completed % 4 == 0:
                self.phase = "long_break"
            else:
                self.phase = "short_break"
        else:
            self.phase = "work"

        self.remaining = self.durations[self.phase]
        self.total_seconds = self.durations[self.phase]

    # ── display helpers ───────────────────────────────────────────────

    def update_display(self):
        mins, secs = divmod(self.remaining, 60)
        self.timer_label.config(text=f"{mins:02d}:{secs:02d}")

        phase_names = {"work": "工作中", "short_break": "短休息", "long_break": "长休息"}
        phase_colors = {
            "work": self.COLOR_WORK,
            "short_break": self.COLOR_SHORT_BREAK,
            "long_break": self.COLOR_LONG_BREAK,
        }
        color = phase_colors[self.phase]
        self.phase_label.config(text=phase_names[self.phase], foreground=color)
        self.session_label.config(text=f"已完成: {self.sessions_completed} 个番茄")

        # Progress bar
        if self.total_seconds > 0:
            elapsed = self.total_seconds - self.remaining
            pct = int(elapsed / self.total_seconds * 100)
        else:
            pct = 0
        self.progress.config(value=pct)
        ttk.Style().configure("TProgressbar", background=color)

        # Button color for start
        phase_style = "Work.TButton"
        ttk.Style().configure(phase_style, background=color)

        # Dots for completed sessions in this cycle
        completed_in_cycle = self.sessions_completed % 4
        for i, dot in enumerate(self.dot_labels):
            if i < completed_in_cycle:
                dot.config(text="●", foreground=color)
            else:
                dot.config(text="○", foreground=self.COLOR_SUBTEXT)

        # Window title
        title = f"{phase_names[self.phase]} - {mins:02d}:{secs:02d} - 番茄钟"
        self.root.title(title)

    # ── notifications ─────────────────────────────────────────────────

    def notify(self):
        phase_names = {"work": "工作完成！", "short_break": "休息结束！", "long_break": "长休息结束！"}
        msgs = {
            "work": "该休息一下了",
            "short_break": "开始下一个番茄",
            "long_break": "开始新一轮番茄",
        }

        self.root.bell()
        try:
            winsound.MessageBeep(winsound.MB_ICONINFORMATION)
        except Exception:
            pass

        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

        messagebox.showinfo(phase_names[self.phase], msgs[self.phase])

    # ── settings dialog ───────────────────────────────────────────────

    def open_settings(self):
        was_running = self.running
        if was_running:
            self.pause_timer()

        dialog = tk.Toplevel(self.root)
        dialog.title("设置")
        dialog.geometry("300x250")
        dialog.resizable(False, False)
        dialog.configure(bg=self.COLOR_BG)
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="番茄钟设置", style="Title.TLabel").pack(pady=(16, 12))

        frame = ttk.Frame(dialog, style="TFrame")
        frame.pack(padx=24, pady=(0, 12))

        def make_row(row, label_text, key):
            ttk.Label(frame, text=label_text, style="Small.TLabel",
                      background=self.COLOR_BG).grid(row=row, column=0, sticky="w", pady=6)
            var = tk.IntVar(value=self.settings[key])
            spin = ttk.Spinbox(frame, from_=1, to=120, textvariable=var, width=6)
            spin.grid(row=row, column=1, sticky="e", pady=6)
            ttk.Label(frame, text="分钟", style="Small.TLabel",
                      background=self.COLOR_BG).grid(row=row, column=2, sticky="w", padx=4)
            return var

        work_var = make_row(0, "工作时长", "work")
        short_var = make_row(1, "短休息时长", "short_break")
        long_var = make_row(2, "长休息时长", "long_break")

        def save():
            try:
                self.settings["work"] = max(1, min(120, work_var.get()))
                self.settings["short_break"] = max(1, min(120, short_var.get()))
                self.settings["long_break"] = max(1, min(120, long_var.get()))
            except Exception:
                pass
            self._apply_durations()
            self.phase = "work"
            self.sessions_completed = 0
            self.remaining = self.durations["work"]
            self.total_seconds = self.durations["work"]
            self.update_display()
            self.save_settings()
            dialog.destroy()

        btn_row = ttk.Frame(dialog, style="TFrame")
        btn_row.pack(pady=(8, 0))
        ttk.Button(btn_row, text="保存", style="Control.TButton", command=save).pack(side="left", padx=6)
        ttk.Button(btn_row, text="取消", style="Control.TButton",
                   command=dialog.destroy).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        def on_close_dialog():
            dialog.destroy()
            if was_running:
                self.start_timer()

        dialog.protocol("WM_DELETE_WINDOW", on_close_dialog)

    # ── helpers ───────────────────────────────────────────────────────

    def toggle_always_on_top(self):
        on = self.top_var.get()
        self.root.attributes("-topmost", on)
        self.settings["always_on_top"] = on
        self.save_settings()

    def on_close(self):
        if self.running:
            self.running = False
            if self.after_id is not None:
                self.root.after_cancel(self.after_id)
        self.save_settings()
        self.root.destroy()


if __name__ == "__main__":
    PomodoroTimer()
