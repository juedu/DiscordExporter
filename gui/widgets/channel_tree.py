"""Custom collapsible channel tree widget for Discord server/channel hierarchy."""

import customtkinter as ctk
from gui.theme import COLORS, FONTS, DIMS
from state.models import Guild, Channel


class ChannelTreeNode(ctk.CTkFrame):
    """A single row in the channel tree."""

    def __init__(
        self, master, text: str, level: int = 0,
        is_expandable: bool = False, node_id: str = "",
        on_check=None, on_expand=None, **kwargs,
    ):
        super().__init__(master, fg_color="transparent", height=32, **kwargs)
        self.node_id = node_id
        self.level = level
        self.is_expandable = is_expandable
        self.is_expanded = True
        self.on_check = on_check
        self.on_expand = on_expand
        self.children_frame = None

        self.pack_propagate(False)

        indent = level * DIMS["indent_size"]

        # Row container
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=(indent, 4), pady=1, expand=True)

        # Expand/collapse button (for servers and categories)
        if is_expandable:
            self.expand_btn = ctk.CTkButton(
                row,
                text="\u25BC",
                width=20,
                height=20,
                font=("Segoe UI", 10),
                fg_color="transparent",
                text_color=COLORS["text_muted"],
                hover_color=COLORS["bg_lighter"],
                corner_radius=4,
                command=self._toggle_expand,
            )
            self.expand_btn.pack(side="left", padx=(0, 2))

        # Checkbox
        self.check_var = ctk.BooleanVar(value=False)
        self.checkbox = ctk.CTkCheckBox(
            row,
            text="",
            variable=self.check_var,
            width=22,
            height=22,
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=4,
            command=self._on_check_changed,
        )
        self.checkbox.pack(side="left", padx=(0, 4))

        # Icon + label
        prefix = ""
        if level == 0:
            text_color = COLORS["text_primary"]
            font = FONTS["subheading"]
        elif level == 1:
            prefix = ""
            text_color = COLORS["text_muted"]
            font = FONTS["body_small"]
        else:
            prefix = "# "
            text_color = COLORS["text_secondary"]
            font = FONTS["body"]

        self.label = ctk.CTkLabel(
            row,
            text=f"{prefix}{text}",
            font=font,
            text_color=text_color,
            anchor="w",
        )
        self.label.pack(side="left", fill="x", expand=True)

    def _toggle_expand(self):
        self.is_expanded = not self.is_expanded
        if hasattr(self, 'expand_btn'):
            self.expand_btn.configure(text="\u25BC" if self.is_expanded else "\u25B6")
        if self.on_expand:
            self.on_expand(self.node_id, self.is_expanded)

    def _on_check_changed(self):
        if self.on_check:
            self.on_check(self.node_id, self.check_var.get())

    def set_checked(self, checked: bool):
        if checked:
            self.checkbox.select()
        else:
            self.checkbox.deselect()


class ChannelTree(ctk.CTkScrollableFrame):
    """Custom collapsible tree for Discord server/channel hierarchy.

    Supports 3 levels: Server > Category > Channel
    Each node has a checkbox for selection.
    """

    def __init__(self, master, on_selection_changed=None, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["bg_medium"],
            corner_radius=8,
            **kwargs,
        )
        self.on_selection_changed = on_selection_changed
        self._nodes: dict[str, ChannelTreeNode] = {}
        self._children: dict[str, list[str]] = {}  # parent_id -> [child_ids]
        self._channel_ids: set[str] = set()  # All channel node IDs
        self._selected: set[str] = set()
        self._guild_frames: dict[str, ctk.CTkFrame] = {}

    def load_guilds(self, guilds: list[Guild]):
        """Populate tree from Discord guild data."""
        self.clear()

        for guild in guilds:
            self._add_guild(guild)

    def append_guild(self, guild: Guild):
        """Add a single guild to the existing tree (for load-more)."""
        self._add_guild(guild)

    def _add_guild(self, guild: Guild):
        """Add a guild (server) and its channels."""
        guild_id = f"guild_{guild.id}"

        # Server node
        server_node = ChannelTreeNode(
            self,
            text=guild.name,
            level=0,
            is_expandable=True,
            node_id=guild_id,
            on_check=self._on_node_check,
            on_expand=self._on_node_expand,
        )
        server_node.pack(fill="x", pady=(4, 0))
        self._nodes[guild_id] = server_node
        self._children[guild_id] = []

        # Container for children
        children_container = ctk.CTkFrame(self, fg_color="transparent")
        children_container.pack(fill="x")
        server_node.children_frame = children_container

        # Group channels by category
        categorized: dict[str, list[Channel]] = {}
        uncategorized: list[Channel] = []

        for channel in guild.channels:
            if channel.category_id and channel.category_id in guild.categories:
                cat_name = guild.categories[channel.category_id]
                cat_key = f"cat_{guild.id}_{channel.category_id}"
                if cat_key not in categorized:
                    categorized[cat_key] = []
                categorized[cat_key].append(channel)
            else:
                uncategorized.append(channel)

        # Add uncategorized channels first
        for ch in sorted(uncategorized, key=lambda c: c.position):
            self._add_channel_node(children_container, guild_id, ch, level=1)

        # Add categories with their channels
        for cat_key, channels in categorized.items():
            cat_name = channels[0].category_name if channels else "Unknown"
            cat_node = ChannelTreeNode(
                children_container,
                text=cat_name,
                level=1,
                is_expandable=True,
                node_id=cat_key,
                on_check=self._on_node_check,
                on_expand=self._on_node_expand,
            )
            cat_node.pack(fill="x")
            self._nodes[cat_key] = cat_node
            self._children[guild_id].append(cat_key)
            self._children[cat_key] = []

            # Category children container
            cat_children = ctk.CTkFrame(children_container, fg_color="transparent")
            cat_children.pack(fill="x")
            cat_node.children_frame = cat_children

            for ch in sorted(channels, key=lambda c: c.position):
                self._add_channel_node(cat_children, cat_key, ch, level=2)

    def _add_channel_node(self, parent, parent_id: str, channel: Channel, level: int):
        """Add a channel leaf node."""
        node_id = f"ch_{channel.id}"
        node = ChannelTreeNode(
            parent,
            text=channel.name,
            level=level,
            is_expandable=False,
            node_id=node_id,
            on_check=self._on_node_check,
        )
        node.pack(fill="x")
        self._nodes[node_id] = node
        self._channel_ids.add(node_id)
        if parent_id in self._children:
            self._children[parent_id].append(node_id)

    def _on_node_check(self, node_id: str, checked: bool):
        """Handle checkbox change. Cascade to children if parent."""
        if node_id in self._children:
            # Parent node: cascade to all children
            self._cascade_check(node_id, checked)
        else:
            # Leaf node: update selection
            ch_id = node_id.replace("ch_", "")
            if checked:
                self._selected.add(ch_id)
            else:
                self._selected.discard(ch_id)

        if self.on_selection_changed:
            self.on_selection_changed(self._selected.copy())

    def _cascade_check(self, parent_id: str, checked: bool):
        """Recursively check/uncheck all children."""
        for child_id in self._children.get(parent_id, []):
            if child_id in self._nodes:
                self._nodes[child_id].set_checked(checked)
            if child_id in self._channel_ids:
                ch_id = child_id.replace("ch_", "")
                if checked:
                    self._selected.add(ch_id)
                else:
                    self._selected.discard(ch_id)
            if child_id in self._children:
                self._cascade_check(child_id, checked)

    def _on_node_expand(self, node_id: str, expanded: bool):
        """Toggle visibility of children."""
        node = self._nodes.get(node_id)
        if node and node.children_frame:
            if expanded:
                # Re-pack right after the node to preserve ordering
                node.children_frame.pack(fill="x", after=node)
            else:
                node.children_frame.pack_forget()

    def get_selected_channel_ids(self) -> set[str]:
        """Get all selected channel IDs."""
        return self._selected.copy()

    def select_all(self):
        """Select all channels."""
        for node_id in self._channel_ids:
            self._nodes[node_id].set_checked(True)
            ch_id = node_id.replace("ch_", "")
            self._selected.add(ch_id)
        # Also check all parent nodes
        for nid, node in self._nodes.items():
            if nid not in self._channel_ids:
                node.set_checked(True)
        if self.on_selection_changed:
            self.on_selection_changed(self._selected.copy())

    def deselect_all(self):
        """Deselect all channels."""
        for node_id, node in self._nodes.items():
            node.set_checked(False)
        self._selected.clear()
        if self.on_selection_changed:
            self.on_selection_changed(self._selected.copy())

    def clear(self):
        """Remove all nodes."""
        for widget in self.winfo_children():
            widget.destroy()
        self._nodes.clear()
        self._children.clear()
        self._channel_ids.clear()
        self._selected.clear()
