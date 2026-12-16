"""Helpers for generating and merging zensical.toml files."""

from dataclasses import dataclass
from typing import Self

from tomlkit import (
    aot,
    array,
    comment,
    document,
    dumps,
    inline_table,
    item,
    parse,
    table,
)
from tomlkit.items import Table
from tomlkit.toml_document import TOMLDocument

from .common import merge_toml_table


@dataclass(frozen=True, slots=True)
class ZensicalSettings:
    """Project metadata and paths used to generate Zensical configuration."""

    project_name: str
    authors: str
    site_path: str
    docs_path: str
    source_path: str
    nav_file: str
    line_length: int
    source_module_path: str
    api_title: str
    api_path: str


class ZensicalToml:
    """Represent a zensical.toml document."""

    def __init__(self, toml_document: TOMLDocument) -> None:
        """Store a parsed or generated document."""
        self._document = toml_document

    @classmethod
    def build(cls, settings: ZensicalSettings) -> Self:
        """Build the default Zensical configuration for a project."""
        config = document()
        config.add(
            comment("zensical.toml options: https://zensical.org/docs/setup/basics/")
        )
        project = table()
        project.add("site_name", settings.project_name)
        project.add("site_description", "")
        project.add("site_author", settings.authors)
        project.add("site_dir", settings.site_path)
        project.add(
            comment(
                'site_url = "https://your-domain.com/"'
                " # Canonical URL for SEO and social preview cards"
            )
        )
        project.add("docs_dir", settings.docs_path)

        project.add("theme", cls._build_theme())
        project.add("plugins", cls._build_plugins(settings))
        project.add("markdown_extensions", cls._build_extensions())
        config.add("project", project)
        return cls(config)

    @staticmethod
    def _build_theme() -> Table:
        theme = table()
        theme.add("name", "material")
        theme.add(
            comment('logo = "docs/assets/logo.png" # Path to logo displayed in header')
        )
        theme.add(comment('favicon = "docs/assets/favicon.png" # Browser tab icon'))
        features = array().multiline(True)
        features.add_line(indent="  ", comment="Navigation & Layout")
        for value, description in (
            ("navigation.footer", "Show next/previous page navigation footer links"),
            (
                "navigation.indexes",
                "Allow clicking section titles directly to view index page",
            ),
            ("navigation.instant", "Enable SPA-like fast page loads"),
            (
                "navigation.instant.prefetch",
                "Prefetch pages on link hover for faster loads",
            ),
            ("navigation.path", "Render breadcrumb navigation paths at top of page"),
            ("navigation.sections", "Display top-level sections"),
            (
                "navigation.tracking",
                "Update browser URL active heading while scrolling",
            ),
            ("navigation.tabs", "Display top-level sections as horizontal tabs"),
            (
                "",
                '"navigation.tabs.sticky", # Keep top navigation tabs fixed'
                " when scrolling down",
            ),
            ("navigation.top", '"Back to top" floating button'),
            ("", "Content & Interactive Elements"),
            ("content.code.copy", "One-click copy button on code blocks"),
            ("content.code.annotate", "Inline code block comment callouts"),
            ("content.code.select", "Select-all button for code blocks"),
            ("content.tabs.link", "Sync selected tab language/type across pages"),
            ("content.tooltips", "Modern rich tooltips"),
            (
                "content.footnote.tooltips",
                "Display inline preview tooltips for footnotes",
            ),
            ("content.action.edit", 'Show "Edit this page" repository link'),
            ("", "Search & Sidebar Integrations"),
            ("search.highlight", "Highlight searched terms on target pages"),
            ("toc.integrate", "Embed Table of Contents into left sidebar"),
        ):
            if value:
                features.add_line(value, indent="  ", comment=description)
            else:
                features.add_line(indent="  ", comment=description)
        theme.add("features", features)
        font = table()
        font.add("text", "Inter")
        font["text"].comment("Main body font")
        font.add("code", "Fira Code")
        font["code"].comment("Monospace font for code snippets and signatures")
        theme.add("font", font)
        palette = aot()
        for media, scheme in (("light", "default"), ("dark", "slate")):
            item = table()
            item.add("media", f"(prefers-color-scheme: {media})")
            item.add("scheme", scheme)
            palette.append(item)
        theme.add("palette", palette)
        return theme

    @staticmethod
    def _build_plugins(settings: ZensicalSettings) -> Table:
        plugins = table()
        plugins.add(comment("Markdown cross-referencing (autorefs)"))
        plugins.add(
            comment("Automatically cross-links Markdown references, e.g. [MyClass][]")
        )
        plugins.add("autorefs", inline_table())
        navigation = table()
        navigation.add("nav_file", settings.nav_file)
        plugins.add("literate-nav", navigation)
        mkdocstrings = table()
        handlers = table()
        python = table()
        python.add(
            comment(
                "Load inventory files to enable cross-linking to external documentation"
            )
        )
        python.add("inventories", ["https://docs.python.org/3/objects.inv"])
        python.add("paths", [settings.source_path])
        python["paths"].comment("Root directory containing Python source packages")
        options = table()
        options.add(comment("Style and formatting"))
        for name, value, description in (
            (
                "docstring_style",
                "google",
                "Parse Google-style docstrings (Args, Returns, etc.)",
            ),
            (
                "line_length",
                settings.line_length,
                "Target line length for formatted signatures",
            ),
            (
                "members_order",
                "source",
                "Order API members as they appear in source code",
            ),
            (
                "merge_init_into_class",
                True,
                "Combine __init__ docstrings with class-level docstrings",
            ),
            ("show_source", True, "Add a dropdown button showing raw source code"),
            (
                "inherited_members",
                True,
                "Show methods/attributes inherited from base classes",
            ),
            (
                "show_root_heading",
                True,
                "Render heading for the root module/class being documented",
            ),
            (
                "show_symbol_type_heading",
                True,
                "Add badge indicating type (e.g., class, function, method)",
            ),
            (
                "show_symbol_type_toc",
                True,
                "Display symbol type indicator in Table of Contents",
            ),
            (
                "separate_signature",
                True,
                "Render function signature on a separate line from heading",
            ),
            (
                "signature_crossrefs",
                True,
                "Convert type hint names in signatures into active links",
            ),
            (
                "show_signature_annotations",
                True,
                "Keep type annotations visible in function signatures",
            ),
            (
                "unwrap_annotated",
                True,
                "Unwraps Annotated[T, ...] to link directly to T",
            ),
        ):
            if name == "show_source":
                options.add(comment("Display switches"))
            elif name == "signature_crossrefs":
                options.add(comment("Cross-linking and type annotations"))
            options.add(name, item(value).comment(description))
        python.add("options", options)
        handlers.add("python", python)
        mkdocstrings.add("handlers", handlers)
        plugins.add("mkdocstrings", mkdocstrings)
        autonav = table()
        autonav.add(
            comment(
                "List of source paths or Python packages to automatically scan"
                " and build navigation for"
            )
        )
        autonav.add("modules", [settings.source_module_path])
        autonav.add(comment("Title of the navigation section generated in the sidebar"))
        autonav.add("nav_section_title", settings.api_title)
        autonav.add(
            comment(
                "Root URI path where the generated API documentation files"
                " will be placed"
            )
        )
        autonav.add("api_root_uri", settings.api_path)
        module_options = table()
        matcher = table()
        matcher.add("docstring_style", "google")
        matcher["docstring_style"].comment(
            "Parse module docstrings using Google style format"
        )
        matcher.add("heading_level", 1)
        matcher["heading_level"].comment(
            "Starting markdown heading level for generated module pages"
        )
        matcher.add(
            "show_symbol_type_heading",
            item(True).comment("Include symbol type badges in generated headings"),
        )
        module_options.add(".*", matcher)
        autonav.add("module_options", module_options)
        plugins.add("api-autonav", autonav)
        return plugins

    @staticmethod
    def _build_extensions() -> Table:
        extensions = table()
        highlight = table()
        highlight.add(
            "anchor_linenums",
            item(True).comment("Clickable line numbers with anchor tags"),
        )
        highlight.add("line_spans", "line")
        highlight["line_spans"].comment(
            "Wrap lines in spans to allow highlighting individual lines"
        )
        highlight.add(
            "pygments_lang_class",
            item(True).comment("Add CSS class for language name on code blocks"),
        )
        extensions.add("pymdownx.highlight", highlight)
        extensions.add("pymdownx.superfences", table())
        tabbed = table()
        tabbed.add(
            "alternate_style",
            item(True).comment("Modern tabbed UI style provided by Material theme"),
        )
        extensions.add("pymdownx.tabbed", tabbed)
        return extensions

    @classmethod
    def from_string(cls, contents: str) -> Self:
        """Parse an existing configuration, retaining formatting."""
        return cls(parse(contents))

    def set_site_name(self, name: str) -> None:
        """Set the documentation site name."""
        self._document["project"]["site_name"] = name

    def merge(self, generated: Self) -> None:
        """Add missing generated settings while preserving existing ones."""
        merge_toml_table(self._document, generated._document)

    def to_string(self) -> str:
        """Serialize the configuration with comments and formatting."""
        return dumps(self._document)
