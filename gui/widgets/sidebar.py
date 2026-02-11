"""Navigation sidebar with step indicators."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS
from utils.constants import APP_VERSION


class SidebarButton(ctk.CTkFrame):
    """Sidebar navigation button with active indicator bar and status badge."""

    def __init__(self, master, text: str, step: str = "", on_click=None, **kwargs):
        super().__init__(master, fg_color="transparent", height=40, **kwargs)
        self.pack_propagate(False)
        self._is_active = False
        self._status = "idle"
        self._on_click = on_click
        self._step = step
        self._text = text

        # Left accent bar (hidden by default)
        self._indicator = ctk.CTkFrame(
            self, width=3, fg_color=COLORS["accent_blue"], corner_radius=2,
        )

        # Button area
        self._btn = ctk.CTkButton(
            self,
            text="",
            anchor="w",
            height=36,
            corner_radius=6,
            font=FONTS["sidebar"],
            fg_color="transparent",
            text_color=COLORS["text_secondary"],
            hover_color=COLORS["sidebar_hover"],
            command=self._handle_click,
        )
        self._btn.pack(side="left", fill="both", expand=True, padx=(6, 4))

        self._update_label()

    def _update_label(self):
        """Build label text with step number and status badge."""
        status_icon = ""
        if self._status == "complete":
            status_icon = "  \u2713"  # checkmark

        label = f"  {self._step}  {self._text}{status_icon}"
        self._btn.configure(text=label)

        # Update status badge color
        if self._status == "complete" and not self._is_active:
            self._btn.configure(text_color=COLORS["accent_green"])
        elif self._is_active:
            self._btn.configure(text_color=COLORS["text_primary"])
        else:
            self._btn.configure(text_color=COLORS["text_secondary"])

    def _handle_click(self):
        if self._on_click:
            self._on_click()

    def set_active(self, active: bool):
        self._is_active = active
        if active:
            self._indicator.place(relx=0, rely=0.15, relheight=0.7)
            self._btn.configure(
                fg_color=COLORS["sidebar_active"],
                font=FONTS["sidebar_active"],
            )
        else:
            self._indicator.place_forget()
            self._btn.configure(
                fg_color="transparent",
                font=FONTS["sidebar"],
            )
        self._update_label()

    def set_status(self, status: str):
        """Set status: 'idle', 'complete', 'error'."""
        self._status = status
        self._update_label()


class Sidebar(ctk.CTkFrame):
    """Left sidebar with navigation buttons."""

    def __init__(self, master, on_navigate=None, **kwargs):
        super().__init__(
            master,
            width=DIMS["sidebar_width"],
            fg_color=COLORS["sidebar_bg"],
            corner_radius=0,
            **kwargs,
        )
        self.on_navigate = on_navigate
        self.buttons: dict[str, SidebarButton] = {}
        self._current_page = ""

        self.grid_propagate(False)
        self.grid_rowconfigure(10, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # App title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=14, pady=(20, 4), sticky="ew")

        ctk.CTkLabel(
            title_frame,
            text="Discord",
            font=("Segoe UI", 17, "bold"),
            text_color=COLORS["accent_blue"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="로그 추출기",
            font=("Segoe UI", 11),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(anchor="w")

        # Separator
        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["border"],
        ).grid(row=1, column=0, padx=14, pady=(10, 10), sticky="ew")

        # Navigation buttons
        nav_items = [
            ("connect",  "연결",     "1"),
            ("source",   "소스",     "2"),
            ("filter",   "필터",     "3"),
            ("export",   "내보내기", "4"),
        ]

        for i, (page_id, label, step) in enumerate(nav_items):
            btn = SidebarButton(
                self, text=label, step=step,
                on_click=lambda pid=page_id: self._on_click(pid),
            )
            btn.grid(row=i + 2, column=0, padx=4, pady=1, sticky="ew")
            self.buttons[page_id] = btn

        # Bottom section
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=11, column=0, padx=14, pady=(8, 16), sticky="sew")

        # Separator above bottom
        ctk.CTkFrame(
            bottom, height=1, fg_color=COLORS["border"],
        ).pack(fill="x", pady=(0, 10))

        self.theme_switch = ctk.CTkSwitch(
            bottom,
            text="다크 모드",
            font=FONTS["body_small"],
            text_color=COLORS["text_muted"],
            command=self._toggle_theme,
            onvalue=1,
            offvalue=0,
        )
        self.theme_switch.select()
        self.theme_switch.pack(anchor="w")

        ctk.CTkLabel(
            bottom,
            text=f"v{APP_VERSION}",
            font=("Segoe UI", 9),
            text_color=COLORS["border_light"],
        ).pack(anchor="w", pady=(6, 0))

    def _on_click(self, page_id: str):
        self.set_active(page_id)
        if self.on_navigate:
            self.on_navigate(page_id)

    def set_active(self, page_id: str):
        self._current_page = page_id
        for pid, btn in self.buttons.items():
            btn.set_active(pid == page_id)

    def set_step_status(self, page_id: str, status: str):
        if page_id in self.buttons:
            self.buttons[page_id].set_status(status)

    def _toggle_theme(self):
        mode = "dark" if self.theme_switch.get() else "light"
        ctk.set_appearance_mode(mode)
