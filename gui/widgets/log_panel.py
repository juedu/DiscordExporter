"""Bottom log panel with progress bar and scrollable log output."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS


class LogPanel(ctk.CTkFrame):
    """Bottom panel with progress bar and log output."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            height=DIMS["log_panel_height"],
            fg_color=COLORS["bg_dark"],
            corner_radius=0,
            **kwargs,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Top separator
        sep = ctk.CTkFrame(self, height=1, fg_color=COLORS["border"])
        sep.grid(row=0, column=0, sticky="ew")

        # Header row: title + progress + clear button
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=1, column=0, padx=12, pady=(6, 4), sticky="ew")
        header.grid_columnconfigure(2, weight=1)

        # "LOG" badge
        log_badge = ctk.CTkFrame(
            header, width=38, height=20,
            fg_color=COLORS["border"], corner_radius=4,
        )
        log_badge.grid(row=0, column=0, padx=(0, 8), sticky="w")
        log_badge.pack_propagate(False)
        ctk.CTkLabel(
            log_badge, text="LOG",
            font=("Segoe UI", 9, "bold"),
            text_color=COLORS["text_muted"],
        ).place(relx=0.5, rely=0.5, anchor="center")

        self.status_label = ctk.CTkLabel(
            header,
            text="준비",
            font=FONTS["body_small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.status_label.grid(row=0, column=1, padx=(0, 10), sticky="w")

        self.progress_bar = ctk.CTkProgressBar(
            header,
            height=10,
            corner_radius=5,
            fg_color=COLORS["progress_bg"],
            progress_color=COLORS["progress_fill"],
        )
        self.progress_bar.grid(row=0, column=2, sticky="ew", padx=(0, 10))
        self.progress_bar.set(0)

        self.percent_label = ctk.CTkLabel(
            header,
            text="0%",
            font=("Consolas", 10),
            text_color=COLORS["text_muted"],
            width=36,
        )
        self.percent_label.grid(row=0, column=3, padx=(0, 8), sticky="e")

        # Clear button
        self.clear_btn = ctk.CTkButton(
            header,
            text="Clear",
            width=50,
            height=22,
            font=("Segoe UI", 10),
            fg_color=COLORS["bg_lighter"],
            text_color=COLORS["text_muted"],
            hover_color=COLORS["border_light"],
            corner_radius=4,
            command=self.clear_log,
        )
        self.clear_btn.grid(row=0, column=4, sticky="e")

        # Log output
        self.log_text = ctk.CTkTextbox(
            self,
            font=FONTS["log"],
            fg_color=COLORS["bg_dark"],
            text_color=COLORS["text_secondary"],
            corner_radius=0,
            wrap="word",
            activate_scrollbars=True,
            state="disabled",
        )
        self.log_text.grid(row=2, column=0, padx=8, pady=(0, 8), sticky="nsew")

    def add_log(self, message: str):
        """Add a log message."""
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def set_progress(self, percent: float, status: str = ""):
        """Update progress bar and status."""
        self.progress_bar.set(percent / 100.0)
        self.percent_label.configure(text=f"{percent:.0f}%")
        if status:
            self.status_label.configure(text=status)

    def set_status(self, text: str, color: str = ""):
        """Set status text."""
        self.status_label.configure(
            text=text,
            text_color=color or COLORS["text_muted"],
        )

    def clear_log(self):
        """Clear all log messages."""
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def reset(self):
        """Reset progress and status."""
        self.progress_bar.set(0)
        self.percent_label.configure(text="0%")
        self.status_label.configure(text="준비", text_color=COLORS["text_muted"])
