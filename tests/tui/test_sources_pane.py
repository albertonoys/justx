from __future__ import annotations

from pathlib import Path

from justx.justfiles.models import Scope, Source
from justx.tui.widgets.sources_pane import SourcesPane

JUSTFILE = Path("/project") / "justfile"


def _source(module_path: str | None = None, name: str = "justfile") -> Source:
    return Source(
        scope=Scope.LOCAL,
        path=Path("/project") / name,
        recipes=[],
        module_path=module_path,
        root_justfile=JUSTFILE if module_path else None,
    )


def _labels(sources: list[Source]) -> list[str]:
    return [label for _, label in SourcesPane._tree_labels(sources)]


class TestTreeLabelsFlat:
    def test_empty(self):
        assert _labels([]) == []

    def test_single_root(self):
        assert _labels([_source()]) == ["  justfile"]

    def test_single_top_level_module(self):
        assert _labels([_source("docker")]) == ["  docker"]

    def test_multiple_top_level_modules(self):
        sources = [_source("docker"), _source("infra")]
        assert _labels(sources) == ["  docker", "  infra"]


class TestTreeLabelsNested:
    def test_single_nested_child(self):
        sources = [_source("infra"), _source("infra::deploy")]
        assert _labels(sources) == [
            "  infra",
            "  └── deploy",
        ]

    def test_two_children(self):
        sources = [_source("infra"), _source("infra::deploy"), _source("infra::monitor")]
        assert _labels(sources) == [
            "  infra",
            "  ├── deploy",
            "  └── monitor",
        ]

    def test_deeply_nested(self):
        sources = [
            _source("infra"),
            _source("infra::deploy"),
            _source("infra::deploy::staging"),
            _source("infra::monitor"),
        ]
        assert _labels(sources) == [
            "  infra",
            "  ├── deploy",
            "  │   └── staging",
            "  └── monitor",
        ]

    def test_deeply_nested_multiple_leaves(self):
        sources = [
            _source("infra"),
            _source("infra::deploy"),
            _source("infra::deploy::staging"),
            _source("infra::deploy::prod"),
            _source("infra::monitor"),
        ]
        assert _labels(sources) == [
            "  infra",
            "  ├── deploy",
            "  │   ├── staging",
            "  │   └── prod",
            "  └── monitor",
        ]

    def test_mixed_root_and_nested(self):
        sources = [
            _source(),
            _source("docker"),
            _source("infra"),
            _source("infra::deploy"),
        ]
        assert _labels(sources) == [
            "  justfile",
            "  docker",
            "  infra",
            "  └── deploy",
        ]

    def test_three_levels_deep(self):
        sources = [
            _source("a"),
            _source("a::b"),
            _source("a::b::c"),
            _source("a::b::c::d"),
        ]
        assert _labels(sources) == [
            "  a",
            "  └── b",
            "      └── c",
            "          └── d",
        ]

    def test_sibling_continuation_lines(self):
        sources = [
            _source("a"),
            _source("a::b"),
            _source("a::b::x"),
            _source("a::c"),
        ]
        assert _labels(sources) == [
            "  a",
            "  ├── b",
            "  │   └── x",
            "  └── c",
        ]
