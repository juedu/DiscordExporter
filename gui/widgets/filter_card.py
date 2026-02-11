"""Collapsible filter configuration card widget."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS


class FilterCard(ctk.CTkFrame):
    """Collapsible filter configuration card.

    A card with a checkbox to enable/disable, a title, and expandable content.
    Content is shown when both enabled AND expanded.
    """

    def __init__(
        self, master, title: str, description: str = "",
        default_enabled: bool = False, on_toggle=None, **kwargs,
    ):
        super().__init__(
            master,
            fg_color=COLORS["card_bg"],
            corner_radius=DIMS["card_corner_radius"],
            border_width=1,
            border_color=COLORS["card_border"],
            **kwargs,
        )
        self.on_toggle = on_toggle
        self._expanded = default_enabled

        # Header row
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=12, pady=(8, 4))

        # Enable checkbox
        self.enabled_var = ctk.BooleanVar(value=default_enabled)
        self.checkbox = ctk.CTkCheckBox(
            self.header,
            text=title,
            variable=self.enabled_var,
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
            command=self._on_toggle,
            checkbox_width=20,
            checkbox_height=20,
        )
        self.checkbox.pack(side="left")

        # Description (if any)
        if description:
            self.desc_label = ctk.CTkLabel(
                self.header,
                text=f"  -  {description}",
                font=FONTS["body_small"],
                text_color=COLORS["text_muted"],
            )
            self.desc_label.pack(side="left", padx=(4, 0))

        # Expand/collapse button
        self.expand_btn = ctk.CTkButton(
            self.header,
            text="\u25BC" if self._expanded else "\u25B6",
            width=28,
            height=28,
            font=("Segoe UI", 10),
            fg_color="transparent",
            text_color=COLORS["text_muted"],
            hover_color=COLORS["bg_lighter"],
            corner_radius=4,
            command=self._toggle_expand,
        )
        self.expand_btn.pack(side="right")

        # Content frame (configurable by subclass or caller)
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        if self._expanded:
            self.content.pack(fill="x", padx=16, pady=(0, 12))

    def _on_toggle(self):
        enabled = self.enabled_var.get()
        if enabled and not self._expanded:
            self._toggle_expand()
        if self.on_toggle:
            self.on_toggle(enabled)

    def _toggle_expand(self):
        self._expanded = not self._expanded
        self.expand_btn.configure(text="\u25BC" if self._expanded else "\u25B6")
        if self._expanded:
            self.content.pack(fill="x", padx=16, pady=(0, 12))
        else:
            self.content.pack_forget()

    @property
    def is_enabled(self) -> bool:
        return self.enabled_var.get()

    def set_enabled(self, enabled: bool):
        if enabled:
            self.checkbox.select()
        else:
            self.checkbox.deselect()


class BotFilterCard(FilterCard):
    """Filter card for bot message filtering."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="봇 필터",
            description="봇 메시지 제거",
            default_enabled=True,
            **kwargs,
        )

        self.keep_rp_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            self.content,
            text="RP 봇 유지 (Tupperbox, PluralKit)",
            variable=self.keep_rp_var,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=2)


class OOCFilterCard(FilterCard):
    """Filter card for OOC (Out of Character) filtering."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="OOC 필터",
            description="OOC(잡담) 메시지 제거",
            default_enabled=True,
            **kwargs,
        )

        # Action selection
        action_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        action_frame.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            action_frame,
            text="동작:",
            font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self.action_var = ctk.StringVar(value="remove")
        for text, val in [("제거", "remove"), ("태그", "tag")]:
            ctk.CTkRadioButton(
                action_frame,
                text=text,
                variable=self.action_var,
                value=val,
                font=FONTS["body"],
                text_color=COLORS["text_secondary"],
            ).pack(side="left", padx=(0, 12))

        # Pattern list
        ctk.CTkLabel(
            self.content,
            text="패턴 (정규식):",
            font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        self.pattern_entries: list[ctk.CTkEntry] = []
        default_patterns = [r"^\(\(.*\)\)$", r"^//\s", r"^\[OOC\]", r"^OOC:\s"]

        for pattern in default_patterns:
            self._add_pattern_row(pattern)

        # Add pattern button
        ctk.CTkButton(
            self.content,
            text="+ 패턴 추가",
            width=120,
            height=28,
            font=FONTS["body_small"],
            fg_color="transparent",
            text_color=COLORS["accent_blue"],
            hover_color=COLORS["bg_lighter"],
            command=lambda: self._add_pattern_row(""),
        ).pack(anchor="w", pady=(4, 0))

    def _add_pattern_row(self, default_value: str = ""):
        row = ctk.CTkFrame(self.content, fg_color="transparent")
        row.pack(fill="x", pady=2)

        entry = ctk.CTkEntry(
            row,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text="정규식 패턴...",
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        if default_value:
            entry.insert(0, default_value)
        self.pattern_entries.append(entry)

        ctk.CTkButton(
            row,
            text="X",
            width=24,
            height=24,
            font=FONTS["body_small"],
            fg_color="transparent",
            text_color=COLORS["text_muted"],
            hover_color=COLORS["accent_red"],
            command=lambda r=row, e=entry: self._remove_pattern(r, e),
        ).pack(side="right")

    def _remove_pattern(self, row, entry):
        self.pattern_entries.remove(entry)
        row.destroy()

    def get_patterns(self) -> list[str]:
        return [e.get() for e in self.pattern_entries if e.get().strip()]


class DateFilterCard(FilterCard):
    """Filter card for date range filtering."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="날짜 범위",
            description="날짜 범위로 필터링",
            default_enabled=False,
            **kwargs,
        )

        date_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        date_frame.pack(fill="x")

        ctk.CTkLabel(
            date_frame, text="시작:", font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 4))

        self.from_entry = ctk.CTkEntry(
            date_frame,
            width=130,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            placeholder_text="YYYY-MM-DD",
        )
        self.from_entry.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            date_frame, text="종료:", font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 4))

        self.to_entry = ctk.CTkEntry(
            date_frame,
            width=130,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            placeholder_text="YYYY-MM-DD",
        )
        self.to_entry.pack(side="left")


class UserFilterCard(FilterCard):
    """Filter card for user-based filtering."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="사용자 필터",
            description="사용자별 필터링",
            default_enabled=False,
            **kwargs,
        )

        # Action
        action_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        action_frame.pack(fill="x", pady=(0, 8))

        self.action_var = ctk.StringVar(value="exclude")
        for text, val in [("사용자 제외", "exclude"), ("선택한 사용자만", "include")]:
            ctk.CTkRadioButton(
                action_frame,
                text=text,
                variable=self.action_var,
                value=val,
                font=FONTS["body"],
                text_color=COLORS["text_secondary"],
            ).pack(side="left", padx=(0, 12))

        # Username input
        ctk.CTkLabel(
            self.content, text="사용자명 (한 줄에 하나씩):",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        self.users_text = ctk.CTkTextbox(
            self.content,
            height=60,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
        )
        self.users_text.pack(fill="x", pady=2)


class TRPGSystemFilterCard(FilterCard):
    """Filter card for TRPG system message filtering (line-level)."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="TRPG 시스템 필터",
            description="VTT 시스템 메시지 라인 단위 제거",
            default_enabled=False,
            **kwargs,
        )

        # Line-level toggle
        self.line_level_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            self.content,
            text="라인 단위 필터링 (메시지 내 시스템 라인만 제거)",
            variable=self.line_level_var,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=2)

        self.remove_empty_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            self.content,
            text="비어있는 메시지 제거 (모든 라인 필터링 시)",
            variable=self.remove_empty_var,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=2)

        # System patterns
        ctk.CTkLabel(
            self.content,
            text="시스템 패턴 (제거할 정규식, 한 줄에 하나씩):",
            font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(8, 2))

        self.system_text = ctk.CTkTextbox(
            self.content,
            height=80,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
        )
        self.system_text.pack(fill="x", pady=2)

        # Pre-fill with defaults
        from utils.constants import DEFAULT_TRPG_SYSTEM_PATTERNS
        self.system_text.insert("1.0", "\n".join(DEFAULT_TRPG_SYSTEM_PATTERNS))

        # RP protection patterns
        ctk.CTkLabel(
            self.content,
            text="RP 보호 패턴 (항상 유지할 정규식):",
            font=FONTS["label"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(8, 2))

        self.rp_text = ctk.CTkTextbox(
            self.content,
            height=50,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
        )
        self.rp_text.pack(fill="x", pady=2)

        from utils.constants import TRPG_RP_PROTECTION_PATTERNS
        self.rp_text.insert("1.0", "\n".join(TRPG_RP_PROTECTION_PATTERNS))

        # Legend
        legend_text = (
            '규칙: "" = 대사, \'\' = 생각, () = 귓속말, @ = 행동, * * = 행동'
        )
        ctk.CTkLabel(
            self.content,
            text=legend_text,
            font=FONTS["body_small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(4, 0))

    def get_system_patterns(self) -> list[str]:
        return [
            p.strip()
            for p in self.system_text.get("1.0", "end").split("\n")
            if p.strip()
        ]

    def get_rp_patterns(self) -> list[str]:
        return [
            p.strip()
            for p in self.rp_text.get("1.0", "end").split("\n")
            if p.strip()
        ]


class ContentFilterCard(FilterCard):
    """Filter card for content regex filtering."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            title="콘텐츠 필터",
            description="메시지 내용으로 필터링",
            default_enabled=False,
            **kwargs,
        )

        self.remove_commands_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            self.content,
            text="봇 명령어 제거 (!roll, /roll 등)",
            variable=self.remove_commands_var,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=2)

        ctk.CTkLabel(
            self.content, text="사용자 정의 패턴 (정규식, 한 줄에 하나씩):",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(8, 2))

        self.patterns_text = ctk.CTkTextbox(
            self.content,
            height=60,
            font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
        )
        self.patterns_text.pack(fill="x", pady=2)
