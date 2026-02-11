"""Application orchestrator - wires GUI, state, and core engine together."""

import os
import threading
from datetime import datetime
from pathlib import Path

from state.store import AppState
from state.models import (
    TokenType, SourceMode, ExportFormat, ChunkStrategy,
    FilterAction, OOCAction, BotFilterConfig, OOCFilterConfig,
    DateFilterConfig, UserFilterConfig, ContentFilterConfig,
    TRPGFilterConfig, Guild, Channel, ImportedFile,
)
from gui.app_window import AppWindow
from utils.threading_helper import ThreadHelper
from utils.constants import APP_NAME


GUILD_BATCH_SIZE = 10


class App:
    """Main application controller. Wires GUI events to core engine operations."""

    def __init__(self):
        self.state = AppState()
        self.window = AppWindow()
        self.thread_helper = ThreadHelper(self.window)
        self._discord_client = None
        self._cancel_event = threading.Event()
        self._all_guilds: list[Guild] = []  # Full guild list (newest first)
        self._loaded_guild_count = 0  # How many guilds have channels loaded

        self._bind_events()
        self.window.log(f"{APP_NAME} 준비 완료. Discord에 연결하거나 파일을 가져와서 시작하세요.")

    def _bind_events(self):
        """Connect GUI callbacks to handler methods."""
        # Connect page
        self.window.connect_page.on_connect = self._handle_connect
        self.window.connect_page.on_import_files = self._handle_import_files

        # Source page
        self.window.source_page.on_selection_changed = self._handle_selection_changed
        self.window.source_page.on_load_more = self._handle_load_more_guilds

        # Export page
        self.window.export_page.on_start_export = self._handle_start_export
        self.window.export_page.on_cancel_export = self._handle_cancel_export

    # === Connection Handlers ===

    def _handle_connect(self, token: str, token_type: str):
        """Handle Discord API connection."""
        if not token:
            self.window.connect_page.set_error("토큰을 입력해주세요")
            return

        self.window.connect_page.set_connecting()
        self.window.log("Discord에 연결 중...")

        tt = TokenType.BOT if token_type == "bot" else TokenType.USER
        self.state.connection.token = token
        self.state.connection.token_type = tt

        self.thread_helper.run_in_thread(
            target=lambda: self._connect_worker(token, tt),
            on_complete=self._on_connect_complete,
            on_error=self._on_connect_error,
        )

    def _connect_worker(self, token: str, token_type: TokenType):
        """Worker thread: validate token and fetch guilds (newest first, first batch only)."""
        from core.discord_client import DiscordClient
        client = DiscordClient(token, token_type)
        user_info = client.validate_token()

        all_guilds = client.get_guilds()  # Already sorted newest-first
        # Only fetch channels for the first batch
        initial = all_guilds[:GUILD_BATCH_SIZE]
        for guild in initial:
            self._fetch_guild_channels(client, guild)

        self._discord_client = client
        return {
            "user_name": user_info.get("username", "Unknown"),
            "user_id": str(user_info.get("id", "")),
            "guilds_loaded": initial,
            "guilds_all": all_guilds,
            "total_count": len(all_guilds),
        }

    @staticmethod
    def _fetch_guild_channels(client, guild):
        """Fetch channels for a single guild and populate its data."""
        channels = client.get_channels(guild.id)
        guild.channels = channels
        guild.categories = {}
        for ch in channels:
            if ch.category_id and ch.category_name:
                guild.categories[ch.category_id] = ch.category_name

    def _on_connect_complete(self, result):
        """Main thread: update state and UI after successful connection."""
        user_name = result["user_name"]
        guilds_loaded = result["guilds_loaded"]
        total_count = result["total_count"]

        self._all_guilds = result["guilds_all"]
        self._loaded_guild_count = len(guilds_loaded)

        self.state.connection.is_connected = True
        self.state.connection.user_name = user_name
        self.state.connection.user_id = result["user_id"]
        self.state.connection.guild_count = total_count
        self.state.source.available_guilds = guilds_loaded

        self.window.connect_page.set_connected(user_name, total_count)

        remaining = total_count - self._loaded_guild_count
        self.window.source_page.load_guilds(guilds_loaded, remaining)

        self.window.log(
            f"{user_name}(으)로 연결됨. 총 {total_count}개 서버 중 "
            f"최신 {len(guilds_loaded)}개 로딩 완료."
        )
        self.window.sidebar.set_step_status("connect", "complete")

    def _on_connect_error(self, error):
        """Main thread: show connection error."""
        msg = str(error)
        self.window.connect_page.set_error(msg)
        self.window.log(f"연결 오류: {msg}")

    # === Import Handlers ===

    def _handle_import_files(self, file_paths: list[str]):
        """Handle file import from DiscordChatExporter exports."""
        from core.importers.json_importer import JSONImporter
        from core.importers.html_importer import HTMLImporter

        json_imp = JSONImporter()
        html_imp = HTMLImporter()

        for path in file_paths:
            filename = os.path.basename(path)
            size = os.path.getsize(path)
            size_str = self._format_size(size)

            try:
                if json_imp.can_import(path):
                    info = json_imp.get_channel_info(path)
                    messages = json_imp.import_file(path)
                    importer_name = "JSON"
                elif html_imp.can_import(path):
                    info = html_imp.get_channel_info(path)
                    messages = html_imp.import_file(path)
                    importer_name = "HTML"
                else:
                    self.window.log(f"지원하지 않는 파일 형식: {filename}")
                    continue

                imported = ImportedFile(
                    path=path,
                    filename=filename,
                    size_bytes=size,
                    channel_count=1,
                    message_count=len(messages),
                    messages=messages,
                )
                self.state.source.imported_files.append(imported)

                info_str = f"{info['channel_name']} ({len(messages)} msgs)"
                self.window.connect_page.add_imported_file(filename, size_str, info_str)
                self.window.log(
                    f"{importer_name} 가져오기 완료: {filename} - "
                    f"{info['guild_name']}/#{info['channel_name']} "
                    f"({len(messages)}개 메시지)"
                )

            except Exception as e:
                self.window.log(f"파일 가져오기 오류 {filename}: {e}")

        self.window.sidebar.set_step_status("connect", "complete")

    # === Source Selection ===

    def _handle_selection_changed(self, selected_ids: set[str]):
        """Handle channel selection change."""
        self.state.source.selected_channel_ids = selected_ids
        if selected_ids:
            self.window.sidebar.set_step_status("source", "complete")

    # === Load More Guilds ===

    def _handle_load_more_guilds(self):
        """Load the next batch of guilds."""
        if not self._discord_client or self._loaded_guild_count >= len(self._all_guilds):
            return

        self.window.source_page.set_loading_more(True)
        self.window.log("추가 서버 로딩 중...")

        self.thread_helper.run_in_thread(
            target=self._load_more_worker,
            on_complete=self._on_load_more_complete,
            on_error=self._on_load_more_error,
        )

    def _load_more_worker(self):
        """Worker thread: fetch channels for the next batch of guilds."""
        start = self._loaded_guild_count
        end = min(start + GUILD_BATCH_SIZE, len(self._all_guilds))
        batch = self._all_guilds[start:end]

        for guild in batch:
            self._fetch_guild_channels(self._discord_client, guild)

        return {"guilds": batch, "new_loaded_count": end}

    def _on_load_more_complete(self, result):
        """Main thread: add newly loaded guilds to the tree."""
        new_guilds = result["guilds"]
        self._loaded_guild_count = result["new_loaded_count"]

        self.state.source.available_guilds.extend(new_guilds)

        remaining = len(self._all_guilds) - self._loaded_guild_count
        self.window.source_page.append_guilds(new_guilds, remaining)
        self.window.source_page.set_loading_more(False)
        self.window.log(f"{len(new_guilds)}개 서버 추가 로딩 완료. (남은 서버: {remaining}개)")

    def _on_load_more_error(self, error):
        """Main thread: handle load more error."""
        self.window.source_page.set_loading_more(False)
        self.window.log(f"서버 추가 로딩 오류: {error}")

    # === Export Handlers ===

    def _handle_start_export(self):
        """Start the export process."""
        export_config = self.window.export_page.get_export_config()
        filter_config = self.window.filter_page.get_filter_config()

        # Validate
        if not export_config["output_dir"]:
            self.window.log("오류: 출력 폴더를 선택해주세요.")
            return

        has_api_channels = bool(self.state.source.selected_channel_ids)
        has_imported = bool(self.state.source.imported_files)

        if not has_api_channels and not has_imported:
            self.window.log("오류: 선택된 채널이 없고 가져온 파일도 없습니다.")
            return

        # Start export
        self.state.progress.is_running = True
        self._cancel_event.clear()
        self.window.export_page.set_exporting(True)
        self.window.log("내보내기 시작...")
        self.window.set_progress(0, "준비 중...")

        self.thread_helper.run_in_thread(
            target=lambda: self._export_worker(export_config, filter_config),
            on_complete=self._on_export_complete,
            on_error=self._on_export_error,
        )

    def _export_worker(self, export_config: dict, filter_config: dict):
        """Worker thread: run full export pipeline."""
        from core.filters.bot_filter import BotFilter
        from core.filters.ooc_filter import OOCFilter
        from core.filters.date_filter import DateFilter
        from core.filters.user_filter import UserFilter
        from core.filters.content_filter import ContentFilter
        from core.filters.trpg_system_filter import TRPGSystemFilter
        from core.tokenizer.counter import TokenCounter
        from core.tokenizer.chunker import SmartChunker
        from core.exporters.json_exporter import JSONExporter
        from core.exporters.txt_exporter import TxtExporter
        from core.exporters.markdown_exporter import MarkdownExporter
        from core.exporters.ai_prompt_exporter import AIPromptExporter

        all_messages = []

        # Step 1: Gather messages
        # From API
        if self._discord_client and self.state.source.selected_channel_ids:
            channel_ids = self.state.source.selected_channel_ids
            total_channels = len(channel_ids)

            for i, ch_id in enumerate(channel_ids):
                if self._cancel_event.is_set():
                    return {"cancelled": True}

                self._log_safe(f"채널 가져오는 중 {i+1}/{total_channels}...")
                self._progress_safe(
                    (i / total_channels) * 30,
                    f"채널 가져오는 중 {i+1}/{total_channels}"
                )

                for batch in self._discord_client.get_all_messages(ch_id):
                    if self._cancel_event.is_set():
                        return {"cancelled": True}
                    all_messages.extend(batch)

        # From imported files
        for imp_file in self.state.source.imported_files:
            all_messages.extend(imp_file.messages)
            self._log_safe(f"{imp_file.filename}에서 {imp_file.message_count}개 메시지 추가")

        if not all_messages:
            return {"files": [], "message_count": 0}

        self._log_safe(f"총 수집된 메시지: {len(all_messages)}개")
        self._progress_safe(30, "필터 적용 중...")

        # Step 2: Build filter list and run with per-filter stats
        fc = filter_config
        filters_to_run = []

        if fc["bot_filter"]["enabled"]:
            filters_to_run.append(BotFilter(BotFilterConfig(
                enabled=True,
                keep_rp_bots=fc["bot_filter"]["keep_rp_bots"],
            )))

        if fc["ooc_filter"]["enabled"]:
            action = OOCAction.REMOVE if fc["ooc_filter"]["action"] == "remove" else OOCAction.TAG
            filters_to_run.append(OOCFilter(OOCFilterConfig(
                enabled=True,
                action=action,
                patterns=fc["ooc_filter"]["patterns"],
            )))

        if fc["date_filter"]["enabled"]:
            date_from = None
            date_to = None
            if fc["date_filter"]["from"]:
                try:
                    date_from = datetime.strptime(fc["date_filter"]["from"], "%Y-%m-%d")
                except ValueError:
                    pass
            if fc["date_filter"]["to"]:
                try:
                    date_to = datetime.strptime(fc["date_filter"]["to"], "%Y-%m-%d")
                except ValueError:
                    pass
            filters_to_run.append(DateFilter(DateFilterConfig(
                enabled=True, date_from=date_from, date_to=date_to,
            )))

        if fc["user_filter"]["enabled"]:
            action = FilterAction.INCLUDE if fc["user_filter"]["action"] == "include" else FilterAction.EXCLUDE
            filters_to_run.append(UserFilter(UserFilterConfig(
                enabled=True, action=action,
                user_names=fc["user_filter"]["users"],
            )))

        if fc["trpg_filter"]["enabled"]:
            filters_to_run.append(TRPGSystemFilter(TRPGFilterConfig(
                enabled=True,
                system_patterns=fc["trpg_filter"]["system_patterns"],
                rp_protection_patterns=fc["trpg_filter"]["rp_protection_patterns"],
                line_level=fc["trpg_filter"]["line_level"],
                remove_empty_messages=fc["trpg_filter"]["remove_empty_messages"],
            )))

        if fc["content_filter"]["enabled"]:
            filters_to_run.append(ContentFilter(ContentFilterConfig(
                enabled=True,
                remove_commands=fc["content_filter"]["remove_commands"],
                patterns=fc["content_filter"]["patterns"],
            )))

        # Run filters one-by-one, collecting per-filter stats + samples
        filter_report = []
        current = list(all_messages)

        for f in filters_to_run:
            before_count = len(current)
            before_ids = {m.id for m in current}
            result = f.apply(current)
            after_count = len(result)
            removed = before_count - after_count

            # Collect sample removed messages (up to 5)
            after_ids = {m.id for m in result}
            removed_ids = before_ids - after_ids
            samples = []
            for m in current:
                if m.id in removed_ids and len(samples) < 5:
                    preview = (m.content or "")[:80].replace("\n", " ")
                    samples.append(f"  [{m.author.name}] {preview}")

            filter_report.append({
                "name": f.name,
                "before": before_count,
                "after": after_count,
                "removed": removed,
                "samples": samples,
            })
            self._log_safe(f"  {f.name}: {before_count} → {after_count} ({removed}개 제거)")
            current = result

        filtered = current
        self._log_safe(f"필터링 후: {len(filtered)}개 메시지 ({len(all_messages) - len(filtered)}개 제거)")
        self._progress_safe(50, "메시지 청킹 중...")

        # Step 3: Token counting and chunking
        model = export_config.get("target_model", "claude-opus-4.6")
        token_limit = export_config.get("token_limit", 4000)

        counter = TokenCounter(model)
        strategy_map = {
            "smart": ChunkStrategy.SMART,
            "fixed": ChunkStrategy.FIXED,
            "time_based": ChunkStrategy.TIME_BASED,
        }
        strategy = strategy_map.get(export_config.get("chunk_strategy", "smart"), ChunkStrategy.SMART)

        chunker = SmartChunker(counter, max_tokens=token_limit, strategy=strategy)

        # Sort messages by timestamp
        filtered.sort(key=lambda m: m.timestamp)

        # Set channel/guild info on messages if not set
        if filtered:
            first = filtered[0]
            channel_name = first.channel_name or "export"
            guild_name = first.guild_name or "Discord"
        else:
            channel_name = "export"
            guild_name = "Discord"

        chunks = chunker.chunk(filtered)

        # Set channel/guild names on chunks
        for chunk in chunks:
            chunk.channel_name = chunk.channel_name or channel_name
            chunk.guild_name = chunk.guild_name or guild_name

        self._log_safe(f"{len(chunks)}개 청크 생성")
        self._progress_safe(70, "파일 내보내는 중...")

        # Step 4: Export
        fmt = export_config.get("format", "ai_prompt")
        output_dir = export_config["output_dir"]
        filename_template = export_config.get("filename_template", "export_{server}_{channel}_{n}")

        exporter_map = {
            "ai_prompt": lambda: AIPromptExporter(model=model),
            "json": JSONExporter,
            "txt": TxtExporter,
            "md": MarkdownExporter,
        }

        exporter_cls = exporter_map.get(fmt, lambda: AIPromptExporter(model=model))
        exporter = exporter_cls()

        created_files = exporter.export(chunks, output_dir, filename_template)

        # Step 5: Generate filter report
        report_path = self._write_filter_report(
            output_dir, filter_report, len(all_messages), len(filtered),
            len(chunks), len(created_files),
        )
        if report_path:
            created_files.append(report_path)

        self._progress_safe(100, "내보내기 완료!")
        self._log_safe(f"내보내기 완료! {len(created_files)}개 파일이 {output_dir}에 생성됨")

        return {
            "files": created_files,
            "message_count": len(filtered),
            "chunk_count": len(chunks),
        }

    def _on_export_complete(self, result):
        """Main thread: handle export completion."""
        self.state.progress.is_running = False
        self.window.export_page.set_exporting(False)

        if result and result.get("cancelled"):
            self.window.log("내보내기가 취소되었습니다.")
            self.window.set_progress(0, "취소됨")
        elif result:
            files = result.get("files", [])
            msg_count = result.get("message_count", 0)
            chunk_count = result.get("chunk_count", 0)
            self.window.export_page.update_preview(
                messages=msg_count,
                tokens=0,
                chunks=chunk_count,
                files=len(files),
            )
            self.window.log(f"완료! {len(files)}개 파일, {msg_count}개 메시지, {chunk_count}개 청크.")
            self.window.sidebar.set_step_status("export", "complete")

    def _on_export_error(self, error):
        """Main thread: handle export error."""
        self.state.progress.is_running = False
        self.window.export_page.set_exporting(False)
        self.window.log(f"내보내기 오류: {error}")
        self.window.set_progress(0, "오류")

    def _handle_cancel_export(self):
        """Cancel the running export."""
        self._cancel_event.set()
        self.window.log("내보내기 취소 중...")

    # === Filter Report ===

    @staticmethod
    def _write_filter_report(
        output_dir: str, filter_report: list[dict],
        total_before: int, total_after: int,
        chunk_count: int, file_count: int,
    ) -> str:
        """Write a filter pipeline report to the output directory."""
        lines = [
            "=" * 60,
            "  필터링 결과 보고서 (Filter Report)",
            "=" * 60,
            "",
            f"총 입력 메시지:  {total_before:,}개",
            f"총 출력 메시지:  {total_after:,}개",
            f"총 제거 메시지:  {total_before - total_after:,}개",
            f"생성 청크:       {chunk_count}개",
            f"생성 파일:       {file_count}개",
            "",
            "-" * 60,
            "  필터별 상세",
            "-" * 60,
        ]

        for entry in filter_report:
            lines.append("")
            lines.append(f"[{entry['name']}]")
            lines.append(f"  입력: {entry['before']:,}  →  출력: {entry['after']:,}  (제거: {entry['removed']:,})")

            if entry["removed"] > 0 and entry["samples"]:
                lines.append("  제거된 메시지 샘플:")
                for sample in entry["samples"]:
                    lines.append(f"    {sample}")

        lines.append("")
        lines.append("-" * 60)

        if total_before > 0 and total_after == 0:
            lines.append("")
            lines.append("⚠ 경고: 모든 메시지가 필터링되었습니다!")
            lines.append("  가능한 원인:")
            lines.append("  - 봇 필터: VTT 봇의 RP 메시지가 전부 제거됨 (TRPG 프로필에서는 비활성화 권장)")
            lines.append("  - OOC 필터: 패턴이 너무 넓어서 일반 메시지도 매칭됨")
            lines.append("  - TRPG 시스템 필터: 시스템 패턴이 RP 내용까지 매칭됨")
        elif total_before > 0 and total_after / total_before < 0.05:
            lines.append("")
            lines.append(f"⚠ 경고: 메시지의 {100 - (total_after / total_before * 100):.1f}%가 필터링되었습니다.")
            lines.append("  필터 설정을 확인해주세요.")

        lines.append("")

        report_path = os.path.join(output_dir, "_filter_report.txt")
        try:
            with open(report_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            return report_path
        except Exception:
            return ""

    # === Utility ===

    def _log_safe(self, message: str):
        """Thread-safe log to main thread."""
        self.thread_helper.schedule_on_main(self.window.log, message)

    def _progress_safe(self, percent: float, status: str = ""):
        """Thread-safe progress update."""
        self.thread_helper.schedule_on_main(self.window.set_progress, percent, status)

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Format bytes into human-readable string."""
        for unit in ("B", "KB", "MB", "GB"):
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"

    def run(self):
        """Start the application."""
        self.window.mainloop()
