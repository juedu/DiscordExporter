"""Connect page - Token input and file import."""

import customtkinter as ctk
from tkinter import filedialog
from gui.theme import COLORS, FONTS, DIMS


class ConnectPage(ctk.CTkFrame):
    """Page 1: Connection setup - Discord API or file import."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_light"], corner_radius=0, **kwargs)

        self.on_connect = None       # callback(token, token_type)
        self.on_import_files = None  # callback(file_paths)

        self._build_ui()

    def _build_ui(self):
        # Page title
        ctk.CTkLabel(
            self, text="연결", font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(DIMS["padding_large"], 8))

        ctk.CTkLabel(
            self, text="Discord API로 연결하거나 기존 내보내기 파일을 가져옵니다",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(0, 16))

        # Source type selector
        self.source_mode = ctk.StringVar(value="api")
        mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        mode_frame.pack(fill="x", padx=DIMS["padding_large"], pady=(0, 16))

        self.mode_selector = ctk.CTkSegmentedButton(
            mode_frame,
            values=["Discord API", "파일 가져오기"],
            font=FONTS["button"],
            command=self._on_mode_change,
        )
        self.mode_selector.set("Discord API")
        self.mode_selector.pack(fill="x")

        # Container for mode-specific content
        self.api_frame = self._build_api_section()
        self.import_frame = self._build_import_section()

        # Show API by default
        self.api_frame.pack(fill="both", expand=True, padx=DIMS["padding_large"])
        self.import_frame.pack_forget()

    def _build_api_section(self) -> ctk.CTkFrame:
        """Build the Discord API connection section."""
        frame = ctk.CTkFrame(self, fg_color="transparent")

        # Token type
        type_frame = ctk.CTkFrame(frame, fg_color="transparent")
        type_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            type_frame, text="토큰 유형",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 4))

        self.token_type_var = ctk.StringVar(value="bot")
        radio_frame = ctk.CTkFrame(type_frame, fg_color="transparent")
        radio_frame.pack(fill="x")

        ctk.CTkRadioButton(
            radio_frame, text="봇 토큰", variable=self.token_type_var,
            value="bot", font=FONTS["body"], text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, 20))

        ctk.CTkRadioButton(
            radio_frame, text="유저 토큰", variable=self.token_type_var,
            value="user", font=FONTS["body"], text_color=COLORS["text_secondary"],
        ).pack(side="left")

        # User token guide card (hidden by default)
        self.user_guide_card = ctk.CTkFrame(
            frame, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["accent_orange"],
        )

        # Warning header
        warn_header = ctk.CTkFrame(self.user_guide_card, fg_color="transparent")
        warn_header.pack(fill="x", padx=12, pady=(10, 0))

        ctk.CTkLabel(
            warn_header,
            text="! 주의: 유저 토큰은 Discord 이용약관에 위배됩니다. 자기 책임하에 사용하세요.",
            font=FONTS["body_small"],
            text_color=COLORS["accent_orange"],
            wraplength=500,
            justify="left",
        ).pack(side="left", fill="x", expand=True)

        self._guide_toggle_btn = ctk.CTkButton(
            warn_header, text="토큰 찾는 법 >",
            font=FONTS["body_small"], width=100, height=26,
            fg_color="transparent", hover_color=COLORS["bg_lighter"],
            text_color=COLORS["text_link"],
            command=self._toggle_token_guide,
        )
        self._guide_toggle_btn.pack(side="right")

        # Collapsible tutorial content
        self._guide_content = ctk.CTkFrame(self.user_guide_card, fg_color="transparent")
        self._guide_expanded = False

        guide_text = (
            "1. 브라우저(Chrome/Edge)에서 Discord 웹 버전에 로그인합니다\n"
            "    discord.com/app\n"
            "\n"
            "2. F12 키를 눌러 개발자 도구를 엽니다\n"
            "\n"
            "3. 상단 탭에서 'Network' (네트워크) 탭을 클릭합니다\n"
            "\n"
            "4. 필터 입력란에 /api 를 입력합니다\n"
            "\n"
            "5. Discord에서 아무 채널이나 클릭하면 네트워크 요청이 나타납니다\n"
            "\n"
            "6. 아무 요청을 클릭한 뒤 'Headers' 탭에서\n"
            "    Authorization 항목의 값이 당신의 유저 토큰입니다\n"
            "\n"
            "7. 해당 값을 복사하여 위 입력란에 붙여넣으세요"
        )

        ctk.CTkLabel(
            self._guide_content,
            text=guide_text,
            font=FONTS["body_small"],
            text_color=COLORS["text_secondary"],
            justify="left",
            anchor="w",
            wraplength=500,
        ).pack(fill="x", padx=12, pady=(8, 4))

        warn_footer = ctk.CTkLabel(
            self._guide_content,
            text="! 토큰은 비밀번호와 같습니다. 절대 타인에게 공유하지 마세요.",
            font=("Segoe UI", 10),
            text_color=COLORS["accent_red"],
            justify="left",
            anchor="w",
        )
        warn_footer.pack(fill="x", padx=12, pady=(0, 10))

        self.token_type_var.trace_add("write", self._on_token_type_change)

        # Token input
        token_frame = ctk.CTkFrame(frame, fg_color="transparent")
        token_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            token_frame, text="API 토큰",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 4))

        input_row = ctk.CTkFrame(token_frame, fg_color="transparent")
        input_row.pack(fill="x")
        input_row.grid_columnconfigure(0, weight=1)

        self.token_entry = ctk.CTkEntry(
            input_row,
            font=FONTS["mono"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text="Discord 토큰을 여기에 붙여넣으세요...",
            show="*",
            height=40,
        )
        self.token_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.show_token_var = ctk.BooleanVar(value=False)
        self.show_btn = ctk.CTkButton(
            input_row,
            text="보기",
            width=60,
            height=40,
            font=FONTS["body_small"],
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            command=self._toggle_token_visibility,
        )
        self.show_btn.grid(row=0, column=1)

        # Connect button
        self.connect_btn = ctk.CTkButton(
            frame,
            text="검증 및 연결",
            font=FONTS["button"],
            height=44,
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["accent_blue_hover"],
            command=self._on_connect_click,
        )
        self.connect_btn.pack(fill="x", pady=(8, 16))

        # Status card
        self.status_card = ctk.CTkFrame(
            frame, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["card_border"],
        )
        self.status_card.pack(fill="x")

        status_inner = ctk.CTkFrame(self.status_card, fg_color="transparent")
        status_inner.pack(fill="x", padx=14, pady=10)

        self._status_dot = ctk.CTkFrame(
            status_inner, width=8, height=8,
            fg_color=COLORS["text_muted"], corner_radius=4,
        )
        self._status_dot.pack(side="left", padx=(0, 10))
        self._status_dot.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            status_inner, text="연결되지 않음",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        )
        self.status_label.pack(side="left")

        return frame

    def _build_import_section(self) -> ctk.CTkFrame:
        """Build the file import section."""
        frame = ctk.CTkFrame(self, fg_color="transparent")

        ctk.CTkLabel(
            frame,
            text="지원 형식: DiscordChatExporter JSON, HTML",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 12))

        # Browse button
        self.browse_btn = ctk.CTkButton(
            frame,
            text="파일 찾아보기...",
            font=FONTS["button"],
            height=44,
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["accent_blue_hover"],
            command=self._on_browse_click,
        )
        self.browse_btn.pack(fill="x", pady=(0, 16))

        # File list
        ctk.CTkLabel(
            frame, text="가져온 파일:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(0, 4))

        self.file_list_frame = ctk.CTkScrollableFrame(
            frame,
            fg_color=COLORS["card_bg"],
            corner_radius=8,
            height=200,
        )
        self.file_list_frame.pack(fill="both", expand=True)

        self.no_files_label = ctk.CTkLabel(
            self.file_list_frame,
            text="아직 가져온 파일 없음",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )
        self.no_files_label.pack(pady=20)

        return frame

    def _on_mode_change(self, value: str):
        if value == "Discord API":
            self.source_mode.set("api")
            self.import_frame.pack_forget()
            self.api_frame.pack(fill="both", expand=True, padx=DIMS["padding_large"])
        else:  # "파일 가져오기"
            self.source_mode.set("import")
            self.api_frame.pack_forget()
            self.import_frame.pack(fill="both", expand=True, padx=DIMS["padding_large"])

    def _on_token_type_change(self, *args):
        if self.token_type_var.get() == "user":
            self.user_guide_card.pack(fill="x", pady=(0, 8), before=self.token_entry.master.master)
        else:
            self.user_guide_card.pack_forget()
            # Collapse guide when switching back
            if self._guide_expanded:
                self._guide_content.pack_forget()
                self._guide_expanded = False
                self._guide_toggle_btn.configure(text="토큰 찾는 법 >")

    def _toggle_token_guide(self):
        """Toggle the token tutorial section open/closed."""
        if self._guide_expanded:
            self._guide_content.pack_forget()
            self._guide_toggle_btn.configure(text="토큰 찾는 법 >")
        else:
            self._guide_content.pack(fill="x")
            self._guide_toggle_btn.configure(text="접기 <")
        self._guide_expanded = not self._guide_expanded

    def _toggle_token_visibility(self):
        if self.token_entry.cget("show") == "*":
            self.token_entry.configure(show="")
            self.show_btn.configure(text="숨기기")
        else:
            self.token_entry.configure(show="*")
            self.show_btn.configure(text="보기")

    def _on_connect_click(self):
        if self.on_connect:
            token = self.token_entry.get().strip()
            token_type = self.token_type_var.get()
            self.on_connect(token, token_type)

    def _on_browse_click(self):
        files = filedialog.askopenfilenames(
            title="Discord 내보내기 파일 선택",
            filetypes=[
                ("All supported", "*.json *.html *.htm"),
                ("JSON files", "*.json"),
                ("HTML files", "*.html *.htm"),
            ],
        )
        if files and self.on_import_files:
            self.on_import_files(list(files))

    # === Public Methods ===

    def set_connecting(self):
        """Show connecting state."""
        self.connect_btn.configure(text="연결 중...", state="disabled")
        self._status_dot.configure(fg_color=COLORS["accent_yellow"])
        self.status_label.configure(
            text="연결 중...", text_color=COLORS["accent_yellow"],
        )

    def set_connected(self, user_name: str, guild_count: int):
        """Show connected state."""
        self.connect_btn.configure(text="연결됨", state="normal")
        self._status_dot.configure(fg_color=COLORS["accent_green"])
        self.status_card.configure(border_color=COLORS["accent_green"])
        self.status_label.configure(
            text=f"연결됨: {user_name}  |  {guild_count}개 서버",
            text_color=COLORS["accent_green"],
        )

    def set_error(self, message: str):
        """Show error state."""
        self.connect_btn.configure(text="검증 및 연결", state="normal")
        self._status_dot.configure(fg_color=COLORS["accent_red"])
        self.status_card.configure(border_color=COLORS["accent_red"])
        self.status_label.configure(
            text=f"오류: {message}", text_color=COLORS["accent_red"],
        )

    def add_imported_file(self, filename: str, size_str: str, info: str):
        """Add a file to the import list."""
        self.no_files_label.pack_forget()

        row = ctk.CTkFrame(self.file_list_frame, fg_color="transparent")
        row.pack(fill="x", padx=4, pady=2)

        ctk.CTkLabel(
            row, text=filename, font=FONTS["body"],
            text_color=COLORS["text_primary"], anchor="w",
        ).pack(side="left", padx=(8, 0))

        ctk.CTkLabel(
            row, text=f"  {size_str}  |  {info}", font=FONTS["body_small"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")

        ctk.CTkButton(
            row, text="X", width=24, height=24,
            font=FONTS["body_small"],
            fg_color="transparent",
            text_color=COLORS["text_muted"],
            hover_color=COLORS["accent_red"],
            command=row.destroy,
        ).pack(side="right", padx=4)

    def get_token(self) -> str:
        return self.token_entry.get().strip()

    def get_token_type(self) -> str:
        return self.token_type_var.get()

    def get_source_mode(self) -> str:
        return self.source_mode.get()
