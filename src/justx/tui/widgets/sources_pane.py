from __future__ import annotations

from typing import Any, ClassVar

from textual.binding import Binding
from textual.message import Message
from textual.widgets import Label, ListItem, ListView

from justx.justfiles.models import JustxConfig, Source
from justx.tui.utils import first_enabled_index


class SourceListItem(ListItem):
    """A ListItem that carries a reference to its Source."""

    def __init__(self, *args: Any, source: Source, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.source = source


class SourcesPane(ListView):
    """Left pane — lists justfile sources grouped by scope."""

    DEFAULT_CSS = """
    SourcesPane > ListItem.header {
        background: $panel;
        color: $accent;
        text-style: bold;
    }
    SourcesPane > ListItem.header:hover {
        background: $panel;
    }
    """

    BINDINGS: ClassVar = [
        Binding("enter", "activate", "Select", show=False, priority=True),
        Binding("j", "cursor_down", show=False),
        Binding("k", "cursor_up", show=False),
    ]

    class SourceSelected(Message):
        """Emitted when a source is highlighted."""

        def __init__(self, source: Source) -> None:
            self.source = source
            super().__init__()

    class SourceActivated(Message):
        """Emitted when the user confirms a source (Enter key)."""

    def __init__(self, config: JustxConfig) -> None:
        self._config = config
        self._query = ""
        super().__init__(id="sources")
        self.border_title = "Sources"

    def on_mount(self) -> None:
        self._rebuild()

    def filter(self, query: str) -> None:
        self._query = query
        self._rebuild()

    def _rebuild(self) -> None:
        self.clear()

        local_sources = [s for s in self._config.local_sources if s.filter_recipes(self._query)]
        global_sources = [s for s in self._config.global_sources if s.filter_recipes(self._query)]

        def make_header(title: str) -> ListItem:
            item = ListItem(Label(f" {title} "), classes="header")
            item.disabled = True
            return item

        if local_sources:
            self.append(make_header("Local"))
            for source, label in self._tree_labels(local_sources):
                self.append(SourceListItem(Label(label), source=source))

        if global_sources:
            self.append(make_header("Global"))
            for source, label in self._tree_labels(global_sources):
                self.append(SourceListItem(Label(label), source=source))

        self.call_after_refresh(lambda: setattr(self, "index", first_enabled_index(self)))

    @staticmethod
    def _tree_labels(sources: list[Source]) -> list[tuple[Source, str]]:
        """Compute display labels with box-drawing tree lines for nested modules."""
        result: list[tuple[Source, str]] = []

        all_parts = [
            s.module_path.split("::") if s.module_path and "::" in s.module_path else None
            for s in sources
        ]

        has_sibling_after: list[dict[int, bool]] = [{} for _ in sources]
        seen_children: dict[tuple[str, ...], set[str]] = {}

        for i in range(len(sources) - 1, -1, -1):
            parts = all_parts[i]
            if parts is None:
                continue
            for k in range(1, len(parts)):
                parent = tuple(parts[:k])
                child = parts[k]
                after = seen_children.get(parent)
                has_sibling_after[i][k] = after is not None and not after <= {child}
                seen_children.setdefault(parent, set()).add(child)

        for i, source in enumerate(sources):
            parts = all_parts[i]
            if parts is None:
                result.append((source, f"  {source.display_name}"))
                continue

            leaf = parts[-1]
            depth = len(parts) - 1
            is_last = not has_sibling_after[i].get(depth, False)

            prefix = "  "
            for level in range(1, depth):
                prefix += "│   " if has_sibling_after[i].get(level, False) else "    "

            connector = "└── " if is_last else "├── "
            result.append((source, prefix + connector + leaf))
        return result

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if isinstance(event.item, SourceListItem):
            self.post_message(self.SourceSelected(event.item.source))

    def action_activate(self) -> None:
        self.post_message(self.SourceActivated())
