"""Export settings and execution page."""

import os
import customtkinter as ctk
from tkinter import filedialog
from gui.theme import COLORS, FONTS, DIMS
from utils.constants import MODEL_TOKEN_LIMITS, MODEL_RECOMMENDED_CHUNKS


class ExportPage(ctk.CTkFrame):
    """Page 4: Export configuration and execution."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_light"], corner_radius=0, **kwargs)

        self.on_start_export = None  # callback()
        self.on_cancel_export = None  # callback()
        self._build_ui()

    def _build_ui(self):
        # Page title
        ctk.CTkLabel(
            self, text="내보내기 설정", font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(DIMS["padding_large"], 8))

        ctk.CTkLabel(
            self, text="출력 형식을 설정하고 내보내기를 시작합니다",
            font=FONTS["body"], text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=DIMS["padding_large"], pady=(0, 12))

        # Main content (no scrollable frame — fixes CTkOptionMenu dropdown issue)
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=DIMS["padding_large"], pady=(0, 8))

        # === Output Format ===
        format_card = ctk.CTkFrame(
            content, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["card_border"],
        )
        format_card.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            format_card, text="출력 형식",
            font=FONTS["subheading"], text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=16, pady=(12, 8))

        self.format_var = ctk.StringVar(value="AI-Prompt")
        self.format_selector = ctk.CTkSegmentedButton(
            format_card,
            values=["AI-Prompt", "JSON", "TXT", "Markdown"],
            variable=self.format_var,
            font=FONTS["body"],
            command=self._on_format_change,
        )
        self.format_selector.pack(fill="x", padx=16, pady=(0, 12))

        # === AI Optimization Settings ===
        self.ai_card = ctk.CTkFrame(
            content, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["card_border"],
        )
        self.ai_card.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            self.ai_card, text="AI 최적화",
            font=FONTS["subheading"], text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=16, pady=(12, 4))

        ai_content = ctk.CTkFrame(self.ai_card, fg_color="transparent")
        ai_content.pack(fill="x", padx=16, pady=(0, 12))

        # Row 1: Target model + Token limit
        row1 = ctk.CTkFrame(ai_content, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            row1, text="대상 모델:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self._model_map = {
            "Claude Opus 4.6": "claude-opus-4.6",
            "Claude Sonnet 4.5": "claude-sonnet-4.5",
            "GPT-5.3": "gpt-5.3",
            "GPT-5.2": "gpt-5.2",
            "Gemini 3 Pro": "gemini-3-pro",
            "Gemini 3 Flash": "gemini-3-flash",
        }

        self.model_var = ctk.StringVar(value="Claude Opus 4.6")
        self.model_menu = ctk.CTkOptionMenu(
            row1,
            values=list(self._model_map.keys()),
            variable=self.model_var,
            font=FONTS["body"],
            width=180,
            command=self._on_model_change,
        )
        self.model_menu.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(
            row1, text="청크 토큰:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self.token_limit_var = ctk.StringVar(value="4000")
        ctk.CTkEntry(
            row1, width=80, font=FONTS["mono"],
            fg_color=COLORS["bg_input"], textvariable=self.token_limit_var,
        ).pack(side="left", padx=(0, 4))

        for val in ["2K", "4K", "8K", "16K", "32K"]:
            num = val.replace("K", "000")
            ctk.CTkButton(
                row1, text=val, width=40, height=26,
                font=FONTS["body_small"],
                fg_color=COLORS["bg_lighter"],
                hover_color=COLORS["border_light"],
                command=lambda v=num: self.token_limit_var.set(v),
            ).pack(side="left", padx=1)

        # Row 1.5: Model context info
        row1_info = ctk.CTkFrame(ai_content, fg_color="transparent")
        row1_info.pack(fill="x", pady=(0, 6))

        self.model_info_label = ctk.CTkLabel(
            row1_info,
            text=self._get_model_info_text("claude-opus-4.6"),
            font=FONTS["body_small"],
            text_color=COLORS["text_muted"],
        )
        self.model_info_label.pack(anchor="w")

        # Row 2: Chunk strategy
        row2 = ctk.CTkFrame(ai_content, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            row2, text="청킹 전략:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self.chunk_var = ctk.StringVar(value="스마트 (대화 인식)")
        self.chunk_menu = ctk.CTkOptionMenu(
            row2,
            values=["스마트 (대화 인식)", "고정 크기", "시간 기반"],
            variable=self.chunk_var,
            font=FONTS["body"],
            width=220,
        )
        self.chunk_menu.pack(side="left")

        # Row 3: Options (checkboxes in a row)
        row3 = ctk.CTkFrame(ai_content, fg_color="transparent")
        row3.pack(fill="x", pady=(0, 2))

        self.count_tokens_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            row3, text="토큰 계산",
            variable=self.count_tokens_var,
            font=FONTS["body_small"], text_color=COLORS["text_secondary"],
            checkbox_width=18, checkbox_height=18,
        ).pack(side="left", padx=(0, 12))

        self.add_headers_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            row3, text="청크 헤더",
            variable=self.add_headers_var,
            font=FONTS["body_small"], text_color=COLORS["text_secondary"],
            checkbox_width=18, checkbox_height=18,
        ).pack(side="left", padx=(0, 12))

        self.preserve_ctx_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            row3, text="맥락 유지",
            variable=self.preserve_ctx_var,
            font=FONTS["body_small"], text_color=COLORS["text_secondary"],
            checkbox_width=18, checkbox_height=18,
        ).pack(side="left")

        # === Output Location ===
        output_card = ctk.CTkFrame(
            content, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["card_border"],
        )
        output_card.pack(fill="x", pady=(0, 8))

        output_inner = ctk.CTkFrame(output_card, fg_color="transparent")
        output_inner.pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(
            output_inner, text="출력 위치:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8))

        self.output_dir_var = ctk.StringVar(value="")
        self.dir_entry = ctk.CTkEntry(
            output_inner, font=FONTS["body"],
            fg_color=COLORS["bg_input"], textvariable=self.output_dir_var,
            placeholder_text="출력 폴더를 선택하세요...",
        )
        self.dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            output_inner, text="찾아보기", width=80, height=32,
            font=FONTS["body_small"],
            fg_color=COLORS["bg_lighter"],
            hover_color=COLORS["border_light"],
            command=self._browse_output,
        ).pack(side="left", padx=(0, 8))

        # Filename template
        ctk.CTkLabel(
            output_inner, text="파일명:",
            font=FONTS["label"], text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 4))

        self.filename_var = ctk.StringVar(value="export_{server}_{channel}_{n}")
        ctk.CTkEntry(
            output_inner, font=FONTS["mono_small"],
            fg_color=COLORS["bg_input"], textvariable=self.filename_var,
            width=240,
        ).pack(side="left")

        # === Preview ===
        preview_card = ctk.CTkFrame(
            content, fg_color=COLORS["card_bg"],
            corner_radius=8, border_width=1, border_color=COLORS["card_border"],
        )
        preview_card.pack(fill="x", pady=(0, 8))

        preview_header = ctk.CTkFrame(preview_card, fg_color="transparent")
        preview_header.pack(fill="x", padx=16, pady=(10, 6))

        ctk.CTkLabel(
            preview_header, text="내보내기 미리보기",
            font=FONTS["subheading"], text_color=COLORS["text_primary"],
        ).pack(side="left")

        preview_stats = ctk.CTkFrame(preview_card, fg_color="transparent")
        preview_stats.pack(fill="x", padx=16, pady=(0, 12))

        self.preview_labels = {}
        stat_items = [
            ("messages", "메시지"),
            ("tokens", "토큰"),
            ("chunks", "청크"),
            ("files", "파일"),
        ]
        for i, (key, label) in enumerate(stat_items):
            is_last = i == len(stat_items) - 1
            stat_box = ctk.CTkFrame(
                preview_stats, fg_color=COLORS["bg_light"],
                corner_radius=6, border_width=1, border_color=COLORS["border"],
            )
            stat_box.pack(side="left", fill="x", expand=True, padx=(0, 0 if is_last else 6))

            ctk.CTkLabel(
                stat_box, text=label, font=("Segoe UI", 10),
                text_color=COLORS["text_muted"],
            ).pack(anchor="w", padx=10, pady=(6, 0))

            self.preview_labels[key] = ctk.CTkLabel(
                stat_box, text="-",
                font=("Segoe UI", 16, "bold"),
                text_color=COLORS["text_primary"],
            )
            self.preview_labels[key].pack(anchor="w", padx=10, pady=(0, 6))

        # === Start Button ===
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=DIMS["padding_large"], pady=(0, DIMS["padding_large"]))

        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="내보내기 시작",
            font=("Segoe UI", 16, "bold"),
            height=52,
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["accent_blue_hover"],
            command=self._on_start_click,
        )
        self.start_btn.pack(fill="x")

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="취소",
            font=FONTS["button"],
            height=40,
            fg_color=COLORS["accent_red"],
            hover_color="#c13638",
            command=self._on_cancel_click,
        )
        # Cancel button hidden by default

    def _get_model_info_text(self, model_id: str) -> str:
        """Build info text showing context window and recommended chunk size."""
        ctx = MODEL_TOKEN_LIMITS.get(model_id, 200_000)
        rec = MODEL_RECOMMENDED_CHUNKS.get(model_id, 4_000)
        if ctx >= 1_000_000:
            ctx_str = f"{ctx // 1_000_000}M"
        else:
            ctx_str = f"{ctx // 1_000}K"
        return f"컨텍스트: {ctx_str} 토큰  |  추천 청크: {rec:,}"

    def _on_model_change(self, display_name: str):
        """Update token limit suggestion when model changes."""
        model_id = self._model_map.get(display_name, "claude-opus-4.6")
        rec = MODEL_RECOMMENDED_CHUNKS.get(model_id, 4_000)
        self.token_limit_var.set(str(rec))
        self.model_info_label.configure(text=self._get_model_info_text(model_id))

    def _on_format_change(self, value: str):
        if value == "AI-Prompt":
            self.ai_card.pack(fill="x", pady=(0, 8))
        else:
            self.ai_card.pack_forget()

    def _browse_output(self):
        try:
            directory = filedialog.askdirectory(
                title="출력 폴더 선택",
                parent=self.winfo_toplevel(),
                initialdir=os.path.expanduser("~"),
            )
        except Exception:
            directory = filedialog.askdirectory(
                parent=self.winfo_toplevel(),
            )
        if directory:
            self.output_dir_var.set(directory)

    def _on_start_click(self):
        if self.on_start_export:
            self.on_start_export()

    def _on_cancel_click(self):
        if self.on_cancel_export:
            self.on_cancel_export()

    # === Public Methods ===

    def set_exporting(self, is_exporting: bool):
        """Toggle between start and cancel buttons."""
        if is_exporting:
            self.start_btn.pack_forget()
            self.cancel_btn.pack(fill="x")
        else:
            self.cancel_btn.pack_forget()
            self.start_btn.pack(fill="x")

    def update_preview(self, messages: int = 0, tokens: int = 0, chunks: int = 0, files: int = 0):
        self.preview_labels["messages"].configure(text=f"{messages:,}")
        self.preview_labels["tokens"].configure(text=f"~{tokens:,}")
        self.preview_labels["chunks"].configure(text=f"{chunks}")
        self.preview_labels["files"].configure(text=f"{files}")

    def get_export_config(self) -> dict:
        """Collect export configuration."""
        format_map = {
            "AI-Prompt": "ai_prompt",
            "JSON": "json",
            "TXT": "txt",
            "Markdown": "md",
        }
        chunk_map = {
            "스마트 (대화 인식)": "smart",
            "고정 크기": "fixed",
            "시간 기반": "time_based",
        }

        try:
            token_limit = int(self.token_limit_var.get())
        except ValueError:
            token_limit = 4000

        return {
            "format": format_map.get(self.format_var.get(), "ai_prompt"),
            "target_model": self._model_map.get(self.model_var.get(), "claude-opus-4.6"),
            "token_limit": token_limit,
            "chunk_strategy": chunk_map.get(self.chunk_var.get(), "smart"),
            "count_tokens": self.count_tokens_var.get(),
            "add_headers": self.add_headers_var.get(),
            "preserve_context": self.preserve_ctx_var.get(),
            "output_dir": self.output_dir_var.get(),
            "filename_template": self.filename_var.get(),
        }
