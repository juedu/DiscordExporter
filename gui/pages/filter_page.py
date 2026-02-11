"""Filter pipeline configuration page."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS
from gui.widgets.filter_card import (
    BotFilterCard, OOCFilterCard, DateFilterCard,
    UserFilterCard, TRPGSystemFilterCard, ContentFilterCard,
)


class FilterPage(ctk.CTkFrame):
    """Page 3: Filter pipeline configuration."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_light"], corner_radius=0, **kwargs)
        self._build_ui()

    def _build_ui(self):
        # Page title
        ctk.CTkLabel(
            self, text="필터 파이프라인", font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(DIMS["padding_large"], 8))

        ctk.CTkLabel(
            self,
            text="내보내기 전에 메시지를 정리할 필터를 설정합니다. 위에서 아래 순으로 적용됩니다.",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(0, 8))

        # Profile selector
        profile_frame = ctk.CTkFrame(self, fg_color="transparent")
        profile_frame.pack(fill="x", padx=DIMS["padding_large"], pady=(0, 16))

        ctk.CTkLabel(
            profile_frame, text="프로필:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self.profile_var = ctk.StringVar(value="TRPG (RP 추출)")
        self.profile_menu = ctk.CTkOptionMenu(
            profile_frame,
            values=["TRPG (RP 추출)", "기본", "전체 보관", "사용자 정의"],
            variable=self.profile_var,
            font=FONTS["body"],
            width=220,
            command=self._on_profile_change,
        )
        self.profile_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            profile_frame, text="프로필 저장",
            width=100, height=32, font=FONTS["body_small"],
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            command=self._save_profile,
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            profile_frame, text="초기화",
            width=60, height=32, font=FONTS["body_small"],
            fg_color="transparent",
            text_color=COLORS["text_muted"],
            hover_color=COLORS["bg_lighter"],
            command=self._reset_filters,
        ).pack(side="left")

        # Scrollable filter cards
        scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
        )
        scroll_frame.pack(
            fill="both", expand=True,
            padx=DIMS["padding_large"], pady=(0, DIMS["padding_large"]),
        )

        # Filter cards
        self.bot_card = BotFilterCard(scroll_frame)
        self.bot_card.pack(fill="x", pady=(0, 8))

        self.ooc_card = OOCFilterCard(scroll_frame)
        self.ooc_card.pack(fill="x", pady=(0, 8))

        self.trpg_card = TRPGSystemFilterCard(scroll_frame)
        self.trpg_card.pack(fill="x", pady=(0, 8))

        self.date_card = DateFilterCard(scroll_frame)
        self.date_card.pack(fill="x", pady=(0, 8))

        self.user_card = UserFilterCard(scroll_frame)
        self.user_card.pack(fill="x", pady=(0, 8))

        self.content_card = ContentFilterCard(scroll_frame)
        self.content_card.pack(fill="x", pady=(0, 8))

    def _on_profile_change(self, value: str):
        """Apply a preset profile."""
        if value == "TRPG (RP 추출)":
            self.bot_card.set_enabled(False)  # VTT 봇이 RP 메시지 발송하므로 비활성화
            self.bot_card.keep_rp_var.set(True)
            self.ooc_card.set_enabled(True)
            self.trpg_card.set_enabled(True)
            self.date_card.set_enabled(False)
            self.user_card.set_enabled(False)
            self.content_card.set_enabled(True)  # 봇 명령어 제거 활성화
        elif value == "전체 보관":
            self.bot_card.set_enabled(False)
            self.ooc_card.set_enabled(False)
            self.trpg_card.set_enabled(False)
            self.date_card.set_enabled(False)
            self.user_card.set_enabled(False)
            self.content_card.set_enabled(False)
        elif value == "기본":
            self.bot_card.set_enabled(True)
            self.bot_card.keep_rp_var.set(False)
            self.ooc_card.set_enabled(False)
            self.trpg_card.set_enabled(False)
            self.date_card.set_enabled(False)
            self.user_card.set_enabled(False)
            self.content_card.set_enabled(False)

    def _save_profile(self):
        # Will be wired to state/profiles later
        pass

    def _reset_filters(self):
        self._on_profile_change(self.profile_var.get())

    def get_filter_config(self) -> dict:
        """Collect all filter configurations."""
        from datetime import datetime
        config = {
            "bot_filter": {
                "enabled": self.bot_card.is_enabled,
                "keep_rp_bots": self.bot_card.keep_rp_var.get(),
            },
            "ooc_filter": {
                "enabled": self.ooc_card.is_enabled,
                "action": self.ooc_card.action_var.get(),
                "patterns": self.ooc_card.get_patterns(),
            },
            "date_filter": {
                "enabled": self.date_card.is_enabled,
                "from": self.date_card.from_entry.get().strip(),
                "to": self.date_card.to_entry.get().strip(),
            },
            "user_filter": {
                "enabled": self.user_card.is_enabled,
                "action": self.user_card.action_var.get(),
                "users": [
                    u.strip()
                    for u in self.user_card.users_text.get("1.0", "end").split("\n")
                    if u.strip()
                ],
            },
            "trpg_filter": {
                "enabled": self.trpg_card.is_enabled,
                "line_level": self.trpg_card.line_level_var.get(),
                "remove_empty_messages": self.trpg_card.remove_empty_var.get(),
                "system_patterns": self.trpg_card.get_system_patterns(),
                "rp_protection_patterns": self.trpg_card.get_rp_patterns(),
            },
            "content_filter": {
                "enabled": self.content_card.is_enabled,
                "remove_commands": self.content_card.remove_commands_var.get(),
                "patterns": [
                    p.strip()
                    for p in self.content_card.patterns_text.get("1.0", "end").split("\n")
                    if p.strip()
                ],
            },
        }
        return config
