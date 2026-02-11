"""Main application window with sidebar navigation, content pages, and log panel."""

import customtkinter as ctk
from gui.theme import COLORS, DIMS, FONTS
from gui.widgets.sidebar import Sidebar
from gui.widgets.log_panel import LogPanel
from gui.pages.connect_page import ConnectPage
from gui.pages.source_page import SourcePage
from gui.pages.filter_page import FilterPage
from gui.pages.export_page import ExportPage
from utils.constants import APP_NAME, APP_VERSION


class AppWindow(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        # Window setup
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry(f"{DIMS['window_width']}x{DIMS['window_height']}")
        self.minsize(DIMS["window_min_width"], DIMS["window_min_height"])

        # Dark mode
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.configure(fg_color=COLORS["bg_light"])

        # Grid layout: sidebar | content over log panel
        self.grid_columnconfigure(0, weight=0, minsize=DIMS["sidebar_width"])
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0, minsize=DIMS["log_panel_height"])

        # === Sidebar ===
        self.sidebar = Sidebar(self, on_navigate=self._navigate_to)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")

        # === Content Area ===
        self.content_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_light"], corner_radius=0,
        )
        self.content_frame.grid(row=0, column=1, sticky="nsew")
        self.content_frame.grid_rowconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(0, weight=1)

        # === Pages ===
        self.pages: dict[str, ctk.CTkFrame] = {}
        self._current_page = ""

        self.connect_page = ConnectPage(self.content_frame)
        self.pages["connect"] = self.connect_page

        self.source_page = SourcePage(self.content_frame)
        self.pages["source"] = self.source_page

        self.filter_page = FilterPage(self.content_frame)
        self.pages["filter"] = self.filter_page

        self.export_page = ExportPage(self.content_frame)
        self.pages["export"] = self.export_page

        # Register grid options for all pages, then hide them
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")
            page.grid_remove()

        # === Log Panel ===
        self.log_panel = LogPanel(self)
        self.log_panel.grid(row=1, column=1, sticky="nsew")

        # === Welcome Page (shown as initial content) ===
        self._loading_page = ctk.CTkFrame(
            self.content_frame, fg_color=COLORS["bg_light"], corner_radius=0,
        )
        self._loading_page.grid(row=0, column=0, sticky="nsew")
        self.pages["_loading"] = self._loading_page

        center = ctk.CTkFrame(self._loading_page, fg_color="transparent")
        center.place(relx=0.5, rely=0.40, anchor="center")

        # Brand mark
        ctk.CTkLabel(
            center, text="Discord",
            font=("Segoe UI", 36, "bold"),
            text_color=COLORS["accent_blue"],
        ).pack()
        ctk.CTkLabel(
            center, text="로그 추출기",
            font=("Segoe UI", 14),
            text_color=COLORS["text_muted"],
        ).pack(pady=(0, 32))

        # Decorative divider
        divider = ctk.CTkFrame(center, height=2, width=60, fg_color=COLORS["accent_blue"])
        divider.pack(pady=(0, 28))

        # Feature hints
        hints_frame = ctk.CTkFrame(center, fg_color="transparent")
        hints_frame.pack()

        hints = [
            ("1", "Discord API 연결 또는 파일 가져오기"),
            ("2", "서버와 채널 선택"),
            ("3", "TRPG·봇·OOC 필터링"),
            ("4", "AI 프롬프트용 최적화 내보내기"),
        ]
        for step, desc in hints:
            row = ctk.CTkFrame(hints_frame, fg_color="transparent")
            row.pack(fill="x", pady=3)

            badge = ctk.CTkFrame(
                row, width=22, height=22,
                fg_color=COLORS["accent_blue"], corner_radius=11,
            )
            badge.pack(side="left", padx=(0, 10))
            badge.pack_propagate(False)
            ctk.CTkLabel(
                badge, text=step,
                font=("Segoe UI", 10, "bold"), text_color="#ffffff",
            ).place(relx=0.5, rely=0.5, anchor="center")

            ctk.CTkLabel(
                row, text=desc,
                font=("Segoe UI", 12), text_color=COLORS["text_secondary"],
            ).pack(side="left")

        # CTA
        ctk.CTkLabel(
            center,
            text="  \u2190  왼쪽 메뉴에서 시작하세요",
            font=("Segoe UI", 13),
            text_color=COLORS["text_muted"],
        ).pack(pady=(32, 0))

        # Version
        ctk.CTkLabel(
            center, text=f"v{APP_VERSION}",
            font=("Segoe UI", 10),
            text_color=COLORS["border_light"],
        ).pack(pady=(20, 0))

        self._current_page = "_loading"

    def _navigate_to(self, page_id: str):
        """Switch to a page."""
        if page_id == self._current_page:
            return

        # Clean up welcome page on first real navigation
        if self._current_page == "_loading":
            self._loading_page.grid_remove()
            self._loading_page.destroy()
            del self.pages["_loading"]
        elif self._current_page and self._current_page in self.pages:
            self.pages[self._current_page].grid_remove()

        # Show new page
        if page_id in self.pages:
            self.pages[page_id].grid()
            self._current_page = page_id
            self.sidebar.set_active(page_id)

    def navigate_to(self, page_id: str):
        """Public method to navigate to a page."""
        self._navigate_to(page_id)

    def log(self, message: str):
        """Add a message to the log panel."""
        self.log_panel.add_log(message)

    def set_progress(self, percent: float, status: str = ""):
        """Update the progress bar."""
        self.log_panel.set_progress(percent, status)
