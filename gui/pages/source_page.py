"""Source selection page - Channel tree and file list."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS
from gui.widgets.channel_tree import ChannelTree


class SourcePage(ctk.CTkFrame):
    """Page 2: Source selection - Choose channels to export."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_light"], corner_radius=0, **kwargs)

        self.on_selection_changed = None  # callback(selected_ids: set[str])
        self.on_load_more = None  # callback()
        self._build_ui()

    def _build_ui(self):
        # Page title
        ctk.CTkLabel(
            self, text="소스 선택", font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(DIMS["padding_large"], 8))

        ctk.CTkLabel(
            self, text="내보낼 채널을 선택하세요",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(0, 16))

        # Search bar
        search_frame = ctk.CTkFrame(self, fg_color="transparent")
        search_frame.pack(fill="x", padx=DIMS["padding_large"], pady=(0, 8))

        self.search_entry = ctk.CTkEntry(
            search_frame,
            font=FONTS["body"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text="채널 검색...",
            height=36,
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        # Select All / Deselect All buttons
        btn_frame = ctk.CTkFrame(search_frame, fg_color="transparent")
        btn_frame.pack(side="right")

        ctk.CTkButton(
            btn_frame, text="전체 선택", width=90, height=36,
            font=FONTS["body_small"],
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            command=self._select_all,
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            btn_frame, text="전체 해제", width=90, height=36,
            font=FONTS["body_small"],
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            command=self._deselect_all,
        ).pack(side="left")

        # Channel tree
        self.channel_tree = ChannelTree(
            self,
            on_selection_changed=self._on_tree_selection_changed,
        )
        self.channel_tree.pack(
            fill="both", expand=True,
            padx=DIMS["padding_large"], pady=(0, 8),
        )

        # "Load More" button (hidden by default)
        self.load_more_frame = ctk.CTkFrame(self, fg_color="transparent")

        self.load_more_btn = ctk.CTkButton(
            self.load_more_frame,
            text="더 보기",
            font=FONTS["button"],
            height=36,
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            text_color=COLORS["text_secondary"],
            command=self._on_load_more_click,
        )
        self.load_more_btn.pack(fill="x")

        # Status bar
        self.status_frame = ctk.CTkFrame(
            self, fg_color=COLORS["card_bg"],
            corner_radius=8, height=40,
        )
        self.status_frame.pack(
            fill="x", padx=DIMS["padding_large"],
            pady=(0, DIMS["padding_large"]),
        )
        self.status_frame.pack_propagate(False)

        self.selection_label = ctk.CTkLabel(
            self.status_frame,
            text="선택된 채널 없음",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )
        self.selection_label.pack(side="left", padx=16, pady=8)

        # Empty state
        self._empty_frame = ctk.CTkFrame(self.channel_tree, fg_color="transparent")
        self._empty_frame.pack(expand=True, pady=30)

        ctk.CTkLabel(
            self._empty_frame,
            text="#",
            font=("Segoe UI", 32),
            text_color=COLORS["border_light"],
        ).pack()

        self.empty_label = ctk.CTkLabel(
            self._empty_frame,
            text="먼저 Discord에 연결하거나 파일을 가져오세요",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )
        self.empty_label.pack(pady=(4, 0))

    def _on_tree_selection_changed(self, selected_ids: set[str]):
        count = len(selected_ids)
        if count == 0:
            self.selection_label.configure(text="선택된 채널 없음")
        else:
            self.selection_label.configure(text=f"{count}개 채널 선택됨")

        if self.on_selection_changed:
            self.on_selection_changed(selected_ids)

    def _select_all(self):
        self.channel_tree.select_all()

    def _deselect_all(self):
        self.channel_tree.deselect_all()

    def _on_load_more_click(self):
        if self.on_load_more:
            self.on_load_more()

    def load_guilds(self, guilds, remaining: int = 0):
        """Load guilds into the channel tree."""
        self._empty_frame.pack_forget()
        self.channel_tree.load_guilds(guilds)
        self._update_load_more(remaining)

    def append_guilds(self, guilds, remaining: int = 0):
        """Append additional guilds to the existing tree."""
        for guild in guilds:
            self.channel_tree.append_guild(guild)
        self._update_load_more(remaining)

    def _update_load_more(self, remaining: int):
        """Show or hide the 'Load More' button based on remaining guilds."""
        if remaining > 0:
            self.load_more_btn.configure(text=f"더 보기 ({remaining}개 서버 남음)")
            self.load_more_frame.pack(
                fill="x", padx=DIMS["padding_large"], pady=(0, 8),
                before=self.status_frame,
            )
        else:
            self.load_more_frame.pack_forget()

    def set_loading_more(self, loading: bool):
        """Toggle loading state on the load more button."""
        if loading:
            self.load_more_btn.configure(text="로딩 중...", state="disabled")
        else:
            self.load_more_btn.configure(state="normal")

    def get_selected_channel_ids(self) -> set[str]:
        return self.channel_tree.get_selected_channel_ids()
