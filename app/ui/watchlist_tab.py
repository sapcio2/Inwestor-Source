"""Widok Watchlisty.

RC1.26.2.1
----------

Moduł odpowiada za interfejs użytkownika Watchlisty.

WatchlistTab jest właścicielem:
- budowy interfejsu,
- konfiguracji tabeli,
- konfiguracji tagów,
- sortowania,
- odświeżania widoku,
- obsługi zaznaczenia pozycji.

Operacje biznesowe (dodawanie, edycja, import, włączanie,
wyłączanie i usuwanie pozycji) pozostają realizowane przez
MainWindow za pomocą przekazanych callbacków.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from app.config import load_config, save_config
from app.core.services.watchlist_service import watchlist_service
from app.ui.dialogs.watchlist_columns_dialog import WatchlistColumnsDialog


class WatchlistTab(ttk.Frame):
    """Kontener interfejsu Watchlisty."""

    COLUMNS = (
        "ticker",
        "market",
        "name",
        "group",
        "sector",
        "index",
        "price",
        "delta",
        "b1",
        "b2",
        "b3",
        "stop",
        "take",
        "weight",
        "margin",
        "upside",
        "rating",
        "dividend",
        "ex_date",
        "payment_date",
        "sig",
        "status",
    )

    HEADINGS = (
        "Ticker",
        "Rynek",
        "Spółka",
        "Grupa",
        "Sektor",
        "Indeks",
        "Kurs",
        "Od Kup1",
        "Kup1",
        "Kup2",
        "Kup3",
        "Stop",
        "Take",
        "Udział %",
        "Margin %",
        "Upside %",
        "Rating",
        "Dywidenda %",
        "Ex-Day",
        "Wypłata",
        "Sygnał",
        "Status",
    )


    DEFAULT_VISIBLE_COLUMNS = COLUMNS

    @classmethod
    def column_definitions(
        cls,
    ) -> tuple[tuple[str, str], ...]:
        """Zwraca pary ``(identyfikator, nagłówek)`` kolumn."""

        return tuple(zip(cls.COLUMNS, cls.HEADINGS))


    CONFIG_SECTION = "ui"
    CONFIG_KEY = "watchlist_filters"
    COLUMNS_CONFIG_KEY = "watchlist_visible_columns"
    COLUMN_WIDTHS_CONFIG_KEY = "watchlist_column_widths"

    MIN_COLUMN_WIDTH = 50
    MAX_COLUMN_WIDTH = 600

    DEFAULT_COLUMN_WIDTHS = {
        "ticker": 80,
        "market": 80,
        "name": 190,
        "group": 120,
        "sector": 150,
        "index": 100,
        "price": 110,
        "delta": 90,
        "b1": 110,
        "b2": 110,
        "b3": 110,
        "stop": 100,
        "take": 100,
        "weight": 90,
        "margin": 90,
        "upside": 90,
        "rating": 110,
        "dividend": 105,
        "ex_date": 105,
        "payment_date": 105,
        "sig": 130,
        "status": 95,
    }

    FILTER_DEFAULTS = {
        "market": "Wszystkie",
        "group": "Wszystkie",
        "sector": "Wszystkie",
        "index_name": "Wszystkie",
        "status": "Wszystkie",
        "search": "",
    }

    FILTER_PRESETS = (
        (
            "Wszystkie",
            {
                "market": "Wszystkie",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "Wszystkie",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "GPW",
            {
                "market": "GPW",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "Wszystkie",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "USA",
            {
                "market": "USA",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "Wszystkie",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "WIG20",
            {
                "market": "GPW",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "WIG20",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "mWIG40",
            {
                "market": "GPW",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "MWIG40",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "sWIG80",
            {
                "market": "GPW",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "SWIG80",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "NASDAQ100",
            {
                "market": "USA",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "NASDAQ100",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "S&P500",
            {
                "market": "USA",
                "group": "Wszystkie",
                "sector": "Wszystkie",
                "index_name": "S&P500",
                "status": "Wszystkie",
                "search": "",
            },
        ),
        (
            "Dywidendowe",
            {
                "market": "Wszystkie",
                "group": "Dividend",
                "sector": "Wszystkie",
                "index_name": "Wszystkie",
                "status": "Wszystkie",
                "search": "",
            },
        ),
    )

    def __init__(
        self,
        parent,
        *,
        on_add: Callable[[], None],
        on_edit: Callable[[], None],
        on_import_group: Callable[[], None],
        on_enable: Callable[[], None],
        on_disable: Callable[[], None],
        on_delete: Callable[[], None],
    ) -> None:
        super().__init__(parent)

        self.on_add = on_add
        self.on_edit = on_edit
        self.on_import_group = on_import_group
        self.on_enable = on_enable
        self.on_disable = on_disable
        self.on_delete = on_delete

        saved_filters = self._load_filter_state()

        self.market_var = tk.StringVar(
            value=saved_filters["market"],
        )
        self.group_var = tk.StringVar(
            value=saved_filters["group"],
        )
        self.sector_var = tk.StringVar(
            value=saved_filters["sector"],
        )
        self.index_var = tk.StringVar(
            value=saved_filters["index_name"],
        )
        self.status_var = tk.StringVar(
            value=saved_filters["status"],
        )
        self.search_var = tk.StringVar(
            value=saved_filters["search"],
        )

        self.market_combo: ttk.Combobox
        self.group_combo: ttk.Combobox
        self.sector_combo: ttk.Combobox
        self.index_combo: ttk.Combobox
        self.opportunities_label: ttk.Label
        self.results_label: ttk.Label
        self.tree: ttk.Treeview
        self._watch_sort_reverse: dict[str, bool] = {}
        self._visible_columns = self._load_visible_columns()
        self._column_widths = self._load_column_widths()

        self._build()

    @classmethod
    def _normalized_filter_state(
        cls,
        value,
    ) -> dict[str, str]:
        """Zwraca bezpieczny, kompletny stan filtrów."""

        source = value if isinstance(value, dict) else {}
        result = dict(cls.FILTER_DEFAULTS)

        for key in result:
            raw_value = source.get(key, result[key])

            if not isinstance(raw_value, str):
                continue

            normalized = raw_value.strip()

            if key == "search":
                result[key] = normalized
            elif normalized:
                result[key] = normalized

        valid_statuses = {
            "Wszystkie",
            "Aktywne",
            "Wyłączone",
        }

        if result["status"] not in valid_statuses:
            result["status"] = "Wszystkie"

        return result

    @classmethod
    def _load_filter_state(
        cls,
    ) -> dict[str, str]:
        """Odczytuje zapamiętane filtry z konfiguracji użytkownika."""

        try:
            config = load_config()
        except Exception:
            return dict(cls.FILTER_DEFAULTS)

        if not isinstance(config, dict):
            return dict(cls.FILTER_DEFAULTS)

        ui_config = config.get(cls.CONFIG_SECTION, {})

        if not isinstance(ui_config, dict):
            return dict(cls.FILTER_DEFAULTS)

        return cls._normalized_filter_state(
            ui_config.get(cls.CONFIG_KEY, {}),
        )

    def _current_filter_state(self) -> dict[str, str]:
        """Zwraca aktualne wartości kontrolek filtrujących."""

        return self._normalized_filter_state(
            {
                "market": self.market_var.get(),
                "group": self.group_var.get(),
                "sector": self.sector_var.get(),
                "index_name": self.index_var.get(),
                "status": self.status_var.get(),
                "search": self.search_var.get(),
            }
        )

    def _save_filter_state(self) -> bool:
        """
        Zapisuje filtry bez naruszania innych ustawień aplikacji.

        Plik jest zapisywany tylko wtedy, gdy stan faktycznie się zmienił.
        """

        try:
            config = load_config()
        except Exception:
            config = {}

        if not isinstance(config, dict):
            config = {}

        ui_config = config.get(self.CONFIG_SECTION)

        if not isinstance(ui_config, dict):
            ui_config = {}
            config[self.CONFIG_SECTION] = ui_config

        state = self._current_filter_state()
        previous = self._normalized_filter_state(
            ui_config.get(self.CONFIG_KEY, {}),
        )

        if previous == state and self.CONFIG_KEY in ui_config:
            return False

        ui_config[self.CONFIG_KEY] = state

        try:
            save_config(config)
        except Exception:
            return False

        return True

    def _build(self) -> None:
        """Buduje pasek narzędzi, filtry i tabelę."""

        self._build_toolbar()
        self._build_filter_presets()
        self._build_filters()
        self._build_opportunities_panel()
        self._build_tree()

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))

        edit_group = ttk.Frame(bar)
        edit_group.pack(side="left")

        ttk.Button(
            edit_group,
            text="➕ Dodaj",
            command=self.on_add,
        ).pack(side="left")

        ttk.Button(
            edit_group,
            text="✏ Edytuj",
            command=self.on_edit,
        ).pack(side="left", padx=(6, 0))

        ttk.Button(
            edit_group,
            text="📥 Import grupy…",
            command=self.on_import_group,
        ).pack(side="left", padx=(6, 0))

        state_group = ttk.Frame(bar)
        state_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            state_group,
            text="▶ Włącz",
            command=self.on_enable,
        ).pack(side="left")

        ttk.Button(
            state_group,
            text="⏸ Wyłącz",
            command=self.on_disable,
        ).pack(side="left", padx=(6, 0))

        delete_group = ttk.Frame(bar)
        delete_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            delete_group,
            text="🗑 Usuń",
            command=self.on_delete,
        ).pack(side="left")

        refresh_group = ttk.Frame(bar)
        refresh_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            refresh_group,
            text="🔄 Odśwież",
            command=self.refresh,
        ).pack(side="left")

        view_group = ttk.Frame(bar)
        view_group.pack(side="right")

        ttk.Button(
            view_group,
            text="⚙ Kolumny…",
            command=self._configure_visible_columns,
        ).pack(side="left")

    @classmethod
    def normalize_visible_columns(
        cls,
        columns,
    ) -> tuple[str, ...]:
        """
        Zwraca poprawną listę widocznych kolumn w kolejności tabeli.

        Nieznane wartości i duplikaty są ignorowane. Gdy po normalizacji
        nic nie pozostanie, przywracane są kolumny domyślne.
        """

        known_columns = set(cls.COLUMNS)
        normalized = []
        seen = set()

        for raw_column in columns or ():
            column = str(raw_column).strip()

            if (
                not column
                or column not in known_columns
                or column in seen
            ):
                continue

            normalized.append(column)
            seen.add(column)

        if normalized:
            return tuple(normalized)

        return tuple(cls.DEFAULT_VISIBLE_COLUMNS)

    @classmethod
    def _load_visible_columns(
        cls,
    ) -> tuple[str, ...]:
        """Odczytuje zapamiętany zestaw widocznych kolumn."""

        try:
            config = load_config()
        except Exception:
            return tuple(cls.DEFAULT_VISIBLE_COLUMNS)

        if not isinstance(config, dict):
            return tuple(cls.DEFAULT_VISIBLE_COLUMNS)

        ui_config = config.get(cls.CONFIG_SECTION, {})

        if not isinstance(ui_config, dict):
            return tuple(cls.DEFAULT_VISIBLE_COLUMNS)

        saved = ui_config.get(cls.COLUMNS_CONFIG_KEY)

        if not isinstance(saved, (list, tuple)):
            return tuple(cls.DEFAULT_VISIBLE_COLUMNS)

        return cls.normalize_visible_columns(saved)

    def _save_visible_columns(self) -> bool:
        """
        Zapisuje widoczne kolumny bez naruszania innych ustawień.

        Plik konfiguracji jest zapisywany tylko wtedy, gdy wybór
        rzeczywiście się zmienił.
        """

        try:
            config = load_config()
        except Exception:
            config = {}

        if not isinstance(config, dict):
            config = {}

        ui_config = config.get(self.CONFIG_SECTION)

        if not isinstance(ui_config, dict):
            ui_config = {}
            config[self.CONFIG_SECTION] = ui_config

        current = list(
            WatchlistTab.normalize_visible_columns(
                self._visible_columns
            )
        )
        previous = ui_config.get(self.COLUMNS_CONFIG_KEY)

        if previous == current:
            return False

        ui_config[self.COLUMNS_CONFIG_KEY] = current

        try:
            save_config(config)
        except Exception:
            return False

        return True

    @classmethod
    def normalize_column_widths(
        cls,
        widths,
    ) -> dict[str, int]:
        """Normalizuje szerokości znanych kolumn."""

        source = widths if isinstance(widths, dict) else {}
        result = dict(cls.DEFAULT_COLUMN_WIDTHS)

        for column in cls.COLUMNS:
            value = source.get(column)

            if isinstance(value, bool):
                continue

            try:
                width = int(value)
            except (TypeError, ValueError):
                continue

            result[column] = max(
                cls.MIN_COLUMN_WIDTH,
                min(cls.MAX_COLUMN_WIDTH, width),
            )

        return result

    @classmethod
    def _load_column_widths(
        cls,
    ) -> dict[str, int]:
        """Odczytuje zapisane szerokości kolumn."""

        try:
            config = load_config()
        except Exception:
            return dict(cls.DEFAULT_COLUMN_WIDTHS)

        if not isinstance(config, dict):
            return dict(cls.DEFAULT_COLUMN_WIDTHS)

        ui_config = config.get(cls.CONFIG_SECTION, {})

        if not isinstance(ui_config, dict):
            return dict(cls.DEFAULT_COLUMN_WIDTHS)

        return cls.normalize_column_widths(
            ui_config.get(cls.COLUMN_WIDTHS_CONFIG_KEY, {}),
        )

    def _save_column_widths(self) -> bool:
        """Zapisuje szerokości bez naruszania innych ustawień."""

        current = WatchlistTab.normalize_column_widths(
            self._column_widths
        )

        try:
            config = load_config()
        except Exception:
            config = {}

        if not isinstance(config, dict):
            config = {}

        ui_config = config.get(self.CONFIG_SECTION)

        if not isinstance(ui_config, dict):
            ui_config = {}
            config[self.CONFIG_SECTION] = ui_config

        previous = ui_config.get(self.COLUMN_WIDTHS_CONFIG_KEY)

        if previous == current:
            return False

        ui_config[self.COLUMN_WIDTHS_CONFIG_KEY] = current

        try:
            save_config(config)
        except Exception:
            return False

        return True

    def _capture_column_widths(self) -> dict[str, int]:
        """Odczytuje aktualne szerokości z kontrolki Treeview."""

        captured = {}

        for column in self.COLUMNS:
            captured[column] = self.tree.column(
                column,
                option="width",
            )

        self._column_widths = WatchlistTab.normalize_column_widths(
            captured
        )

        return dict(self._column_widths)

    def _on_tree_button_release(self, event) -> None:
        """Zapisuje szerokości po zakończeniu zmiany separatora."""

        if self.tree.identify_region(event.x, event.y) != "separator":
            return

        self.after_idle(self._capture_and_save_column_widths)

    def _capture_and_save_column_widths(self) -> bool:
        """Przechwytuje i zapisuje bieżące szerokości."""

        self._capture_column_widths()
        return self._save_column_widths()

    def _apply_visible_columns(
        self,
        columns,
    ) -> tuple[str, ...]:
        """Stosuje wybór widocznych kolumn w tabeli."""

        normalized = WatchlistTab.normalize_visible_columns(columns)
        self._visible_columns = normalized
        self.tree.configure(displaycolumns=normalized)
        self._save_visible_columns()

        return normalized

    def _configure_visible_columns(self) -> None:
        """Otwiera okno wyboru widocznych kolumn."""

        visible = tuple(self._visible_columns)
        hidden = tuple(
            column
            for column in WatchlistTab.COLUMNS
            if column not in visible
        )
        ordered_columns = visible + hidden
        headings = dict(WatchlistTab.column_definitions())

        dialog = WatchlistColumnsDialog(
            self,
            columns=tuple(
                (column, headings[column])
                for column in ordered_columns
            ),
            selected=visible,
        )
        selected = dialog.show()

        if selected is None:
            return

        self._apply_visible_columns(selected)

    def _build_filter_presets(self) -> None:
        """Buduje pasek szybkich presetów filtrów."""

        presets = ttk.Frame(self)
        presets.pack(fill="x", pady=(0, 6))

        ttk.Label(
            presets,
            text="Szybkie filtry:",
            style="Muted.TLabel",
        ).pack(side="left", padx=(0, 8))

        for label, _values in self.FILTER_PRESETS:
            ttk.Button(
                presets,
                text=label,
                command=lambda selected=label: (
                    self._apply_filter_preset(selected)
                ),
            ).pack(side="left", padx=(0, 5))

    @classmethod
    def _preset_values(
        cls,
        name: str,
    ) -> dict[str, str] | None:
        """Zwraca kopię ustawień wskazanego presetu."""

        normalized_name = str(name or "").strip().casefold()

        for label, values in cls.FILTER_PRESETS:
            if label.casefold() == normalized_name:
                return dict(values)

        return None

    def _apply_filter_preset(
        self,
        name: str,
    ) -> bool:
        """Ustawia filtry z presetu i odświeża Watchlistę."""

        values = WatchlistTab._preset_values(name)

        if values is None:
            return False

        self.market_var.set(values["market"])
        self.group_var.set(values["group"])
        self.sector_var.set(values["sector"])
        self.index_var.set(values["index_name"])
        self.status_var.set(values["status"])
        self.search_var.set(values["search"])
        self.refresh()

        return True

    def _build_filters(self) -> None:
        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 8))

        primary_filters = ttk.Frame(filters)
        primary_filters.pack(fill="x", pady=(0, 6))

        ttk.Label(
            primary_filters,
            text="Rynek:",
        ).pack(side="left")

        self.market_combo = ttk.Combobox(
            primary_filters,
            textvariable=self.market_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_markets(),
            ),
            state="readonly",
            width=12,
        )
        self.market_combo.pack(side="left", padx=(6, 18))
        self.market_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        ttk.Label(
            primary_filters,
            text="Grupa:",
        ).pack(side="left")

        self.group_combo = ttk.Combobox(
            primary_filters,
            textvariable=self.group_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_groups(),
            ),
            state="readonly",
            width=14,
        )
        self.group_combo.pack(side="left", padx=(6, 18))
        self.group_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        ttk.Label(
            primary_filters,
            text="Sektor:",
        ).pack(side="left")

        self.sector_combo = ttk.Combobox(
            primary_filters,
            textvariable=self.sector_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_sectors(),
            ),
            state="readonly",
            width=16,
        )
        self.sector_combo.pack(side="left", padx=(6, 18))
        self.sector_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        ttk.Label(
            primary_filters,
            text="Indeks:",
        ).pack(side="left")

        self.index_combo = ttk.Combobox(
            primary_filters,
            textvariable=self.index_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_indexes(),
            ),
            state="readonly",
            width=14,
        )
        self.index_combo.pack(side="left", padx=(6, 0))
        self.index_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        secondary_filters = ttk.Frame(filters)
        secondary_filters.pack(fill="x")

        ttk.Label(
            secondary_filters,
            text="Status:",
        ).pack(side="left")

        status_combo = ttk.Combobox(
            secondary_filters,
            textvariable=self.status_var,
            values=(
                "Wszystkie",
                "Aktywne",
                "Wyłączone",
            ),
            state="readonly",
            width=12,
        )
        status_combo.pack(side="left", padx=(6, 18))
        status_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh(),
        )

        ttk.Label(
            secondary_filters,
            text="Szukaj:",
        ).pack(side="left")

        search_entry = ttk.Entry(
            secondary_filters,
            textvariable=self.search_var,
            width=34,
        )
        search_entry.pack(side="left", padx=(6, 0))
        search_entry.bind(
            "<KeyRelease>",
            lambda _event: self.refresh(),
        )

        ttk.Button(
            secondary_filters,
            text="Wyczyść filtry",
            command=self._reset_filters,
        ).pack(side="left", padx=(12, 0))

        self.results_label = ttk.Label(
            secondary_filters,
            text="Widoczne: 0 / 0",
            style="Muted.TLabel",
        )
        self.results_label.pack(side="right")

    def _reset_filters(self) -> None:
        """Przywraca domyślne wartości wszystkich filtrów."""

        self.market_var.set("Wszystkie")
        self.group_var.set("Wszystkie")
        self.sector_var.set("Wszystkie")
        self.index_var.set("Wszystkie")
        self.status_var.set("Wszystkie")
        self.search_var.set("")
        self.refresh()

    @staticmethod
    def _matches_filters(
        item,
        *,
        market: str = "Wszystkie",
        group: str = "Wszystkie",
        sector: str = "Wszystkie",
        index_name: str = "Wszystkie",
        status: str = "Wszystkie",
        search: str = "",
    ) -> bool:
        """Sprawdza, czy pozycja spełnia wszystkie aktywne filtry."""

        normalized_market = str(market or "Wszystkie").strip()
        normalized_group = str(group or "Wszystkie").strip()
        normalized_sector = str(sector or "Wszystkie").strip()
        normalized_index = str(index_name or "Wszystkie").strip()
        normalized_status = str(status or "Wszystkie").strip()
        normalized_search = str(search or "").strip().casefold()

        if (
            normalized_market != "Wszystkie"
            and str(item.market).strip().casefold()
            != normalized_market.casefold()
        ):
            return False

        if (
            normalized_group != "Wszystkie"
            and str(item.group_name).strip().casefold()
            != normalized_group.casefold()
        ):
            return False

        if (
            normalized_sector != "Wszystkie"
            and str(item.sector).strip().casefold()
            != normalized_sector.casefold()
        ):
            return False

        if (
            normalized_index != "Wszystkie"
            and str(item.index_name).strip().casefold()
            != normalized_index.casefold()
        ):
            return False

        if normalized_status == "Aktywne" and not item.enabled:
            return False

        if normalized_status == "Wyłączone" and item.enabled:
            return False

        searchable_text = " ".join(
            (
                str(item.ticker),
                str(item.market),
                str(item.name),
                str(item.group_name),
                str(item.sector),
                str(item.index_name),
            )
        ).casefold()

        return (
            not normalized_search
            or normalized_search in searchable_text
        )

    def _build_opportunities_panel(self) -> None:
        """Buduje kompaktowy panel najlepszych okazji."""

        panel = ttk.LabelFrame(
            self,
            text="⭐ Najlepsze okazje",
            padding=(10, 6),
        )
        panel.pack(fill="x", pady=(0, 8))

        self.opportunities_label = ttk.Label(
            panel,
            text="Brak danych.",
            anchor="w",
            justify="left",
        )
        self.opportunities_label.pack(fill="x")

    def _build_tree(self) -> None:
        table = ttk.Frame(self)
        table.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            table,
            columns=self.COLUMNS,
            displaycolumns=self._visible_columns,
            show="headings",
        )

        for column, heading in zip(
            self.COLUMNS,
            self.HEADINGS,
        ):
            self.tree.heading(
                column,
                text=heading,
                command=lambda selected=column: (
                    self._sort_watchlist_column(selected)
                ),
            )
            self.tree.column(
                column,
                width=110,
                anchor="center",
                stretch=True,
            )

        for column, width in self._column_widths.items():
            self.tree.column(
                column,
                width=width,
            )

        self.tree.column("name", anchor="w")
        self.tree.column("sector", anchor="w")

        vertical_scrollbar = ttk.Scrollbar(
            table,
            orient="vertical",
            command=self.tree.yview,
        )
        horizontal_scrollbar = ttk.Scrollbar(
            table,
            orient="horizontal",
            command=self.tree.xview,
        )

        self.tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )

        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        vertical_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
        )
        horizontal_scrollbar.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        table.rowconfigure(0, weight=1)
        table.columnconfigure(0, weight=1)

        self.tree.bind(
            "<ButtonRelease-1>",
            self._on_tree_button_release,
            add="+",
        )

        self.tree.bind(
            "<Double-1>",
            lambda _event: self.on_edit(),
        )


    def get_selected_identity(
        self,
    ) -> tuple[str, str] | None:
        """Zwraca ``(market, ticker)`` zaznaczonego instrumentu."""

        selection = self.tree.selection()

        if not selection:
            messagebox.showwarning(
                "Brak zaznaczenia",
                "Najpierw zaznacz spółkę na Watchliście.",
                parent=self.winfo_toplevel(),
            )
            return None

        values = self.tree.item(
            selection[0],
            "values",
        )

        if not values or len(values) < 2:
            return None

        ticker = str(values[0]).strip().upper()
        market = str(values[1]).strip().upper()

        if not ticker or not market:
            return None

        return market, ticker

    def get_selected_ticker(self):
        """Zwraca ticker dla zachowania zgodności starszego API."""

        identity = self.get_selected_identity()

        if identity is None:
            return None

        _market, ticker = identity
        return ticker

    @staticmethod
    def _format_dividend_yield(
        value: float | None,
    ) -> str:
        """Formatuje stopę dywidendy do prezentacji w tabeli."""

        if value is None:
            return "—"

        return f"{value:.2f}%"

    @staticmethod
    def _format_dividend_date(
        value: str | None,
    ) -> str:
        """Formatuje datę dywidendy lub zwraca znak braku danych."""

        normalized = str(value or "").strip()

        if not normalized:
            return "—"

        return normalized[:10]

    @staticmethod
    def _score_stars(score: int) -> str:
        """Zwraca pięciostopniową reprezentację AI Score."""

        normalized_score = max(0, min(100, int(score)))
        filled = min(5, max(1, (normalized_score + 19) // 20))

        return "★" * filled + "☆" * (5 - filled)

    @staticmethod
    def _format_intelligence_panel(
        ranking,
        *,
        limit: int = 3,
        explanation_limit: int = 1,
    ) -> str:
        """Formatuje zwarty ranking AI bez zasłaniania tabeli."""

        insights = list(
            getattr(ranking, "insights", ())
        )[:max(0, limit)]

        if not insights:
            return "Brak danych do analizy AI."

        lines = []

        for position, insight in enumerate(
            insights,
            start=1,
        ):
            margin = (
                f"{insight.margin_of_safety_pct:.1f}%"
                if insight.margin_of_safety_pct is not None
                else "—"
            )
            upside = (
                f"{insight.upside_pct:.1f}%"
                if insight.upside_pct is not None
                else "—"
            )
            action = str(
                insight.action or "CZEKAJ"
            ).strip()
            priority = str(
                insight.priority or "NORMALNY"
            ).strip()

            lines.append(
                f"{position}. "
                f"{WatchlistTab._score_stars(insight.score)} "
                f"{insight.ticker}  •  "
                f"AI {insight.score}/100  •  "
                f"{action}  •  {priority}  •  "
                f"Margin {margin}  •  "
                f"Upside {upside}  •  "
                f"Pewność {insight.confidence}%"
            )

            reasons = [
                str(reason).strip()
                for reason in getattr(
                    insight,
                    "reasons",
                    (),
                )
                if str(reason).strip()
            ]
            warnings = [
                str(warning).strip()
                for warning in getattr(
                    insight,
                    "warnings",
                    (),
                )
                if str(warning).strip()
            ]

            details = []

            for reason in reasons[:max(0, explanation_limit)]:
                details.append(f"✓ {reason}")

            for warning in warnings[:max(0, explanation_limit)]:
                details.append(f"⚠ {warning}")

            if details:
                lines.append(
                    "   " + "  |  ".join(details)
                )

        average_score = getattr(
            ranking,
            "average_score",
            None,
        )

        if average_score is not None:
            lines.append(
                f"Średni AI Score Watchlisty: "
                f"{average_score}/100"
            )

        return "\n".join(lines)

    def refresh(self) -> None:
        """Odświeża tabelę z uwzględnieniem aktywnych filtrów."""

        intelligence = watchlist_service.get_intelligence()

        self.opportunities_label.configure(
            text=self._format_intelligence_panel(
                intelligence,
                limit=3,
                explanation_limit=1,
            ),
        )

        self.tree.delete(
            *self.tree.get_children()
        )

        def fmt(value):
            if value is None:
                return ""

            return f"{value:.2f}"

        market_filter = self.market_var.get().strip()
        group_filter = self.group_var.get().strip()
        sector_filter = self.sector_var.get().strip()
        index_filter = self.index_var.get().strip()
        status_filter = self.status_var.get().strip()
        search_filter = self.search_var.get().strip().lower()

        available_markets = (
            "Wszystkie",
            *watchlist_service.get_markets(),
        )
        available_groups = (
            "Wszystkie",
            *watchlist_service.get_groups(),
        )
        available_sectors = (
            "Wszystkie",
            *watchlist_service.get_sectors(),
        )
        available_indexes = (
            "Wszystkie",
            *watchlist_service.get_indexes(),
        )

        self.market_combo.configure(values=available_markets)
        self.group_combo.configure(values=available_groups)
        self.sector_combo.configure(values=available_sectors)
        self.index_combo.configure(values=available_indexes)

        filter_definitions = (
            (
                market_filter,
                available_markets,
                self.market_var,
            ),
            (
                group_filter,
                available_groups,
                self.group_var,
            ),
            (
                sector_filter,
                available_sectors,
                self.sector_var,
            ),
            (
                index_filter,
                available_indexes,
                self.index_var,
            ),
        )

        normalized_filters = []

        for selected, available, variable in filter_definitions:
            if selected not in available:
                selected = "Wszystkie"
                variable.set(selected)

            normalized_filters.append(selected)

        (
            market_filter,
            group_filter,
            sector_filter,
            index_filter,
        ) = normalized_filters

        items = watchlist_service.get_items(
            enabled_only=False,
        )
        visible_count = 0

        for item in items:
            if not self._matches_filters(
                item,
                market=market_filter,
                group=group_filter,
                sector=sector_filter,
                index_name=index_filter,
                status=status_filter,
                search=search_filter,
            ):
                continue

            visible_count += 1

            current_price = (
                f"{item.current_price:.2f}"
                if item.current_price
                else "—"
            )

            status = (
                "Aktywna"
                if item.enabled
                else "Wyłączona"
            )

            opportunity_tag = self._watch_opportunity_tag(
                item.current_price,
                item.buy1,
            )

            self.tree.insert(
                "",
                "end",
                values=(
                    item.ticker,
                    item.market,
                    item.name,
                    item.group_name or "—",
                    item.sector or "—",
                    item.index_name or "—",
                    current_price,
                    self._watch_buy_delta(
                        item.current_price,
                        item.buy1,
                    ),
                    fmt(item.buy1),
                    fmt(item.buy2),
                    fmt(item.buy3),
                    fmt(item.stop_loss),
                    fmt(item.take_profit),
                    fmt(item.target_weight),
                    (
                        f"{item.margin_of_safety_pct:.1f}%"
                        if item.margin_of_safety_pct is not None
                        else "—"
                    ),
                    (
                        f"{item.upside_pct:.1f}%"
                        if item.upside_pct is not None
                        else "—"
                    ),
                    (
                        item.valuation_rating
                        if item.valuation_rating
                        else "—"
                    ),
                    self._format_dividend_yield(
                        item.dividend_yield
                    ),
                    self._format_dividend_date(
                        item.next_dividend_ex_date
                    ),
                    self._format_dividend_date(
                        item.next_dividend_payment_date
                    ),
                    item.signal,
                    status,
                ),
                tags=(
                    (opportunity_tag,)
                    if opportunity_tag
                    else ()
                ),
            )


        self.results_label.configure(
            text=f"Widoczne: {visible_count} / {len(items)}",
        )
        self._save_filter_state()


    def configure_tags(self, theme_mode: str) -> None:
        """Konfiguruje semantyczne kolory wierszy Watchlisty."""

        if theme_mode == "dark":
            colors = {
                "watch_buy_strong": {
                    "foreground": "#72E39A",
                    "background": "#173A27",
                },
                "watch_buy": {
                    "foreground": "#A4E7B8",
                    "background": "#234734",
                },
                "watch_near": {
                    "foreground": "#FFE09A",
                    "background": "#51451F",
                },
                "watch_wait": {
                    "foreground": "#FFC27A",
                    "background": "#51351E",
                },
                "watch_expensive": {
                    "foreground": "#FFAAAA",
                    "background": "#512626",
                },
            }
        else:
            colors = {
                "watch_buy_strong": {
                    "foreground": "#075E2C",
                    "background": "#C8EFD6",
                },
                "watch_buy": {
                    "foreground": "#176B38",
                    "background": "#E0F3E5",
                },
                "watch_near": {
                    "foreground": "#7A5200",
                    "background": "#FFF3C4",
                },
                "watch_wait": {
                    "foreground": "#8A4300",
                    "background": "#FFE0B3",
                },
                "watch_expensive": {
                    "foreground": "#8A1C1C",
                    "background": "#F8D0D0",
                },
            }

        for tag_name, options in colors.items():
            self.tree.tag_configure(
                tag_name,
                **options,
            )



    @staticmethod
    def _watch_buy_delta(price, buy1):
        """Oblicza procentową odległość kursu od poziomu Kup1."""

        def to_float(value):
            if value is None:
                return None

            normalized = (
                str(value)
                .strip()
                .replace(" ", "")
                .replace(",", ".")
                .replace("%", "")
            )

            if normalized in {"", "—", "-"}:
                return None

            try:
                return float(normalized)
            except ValueError:
                return None

        price_value = to_float(price)
        buy1_value = to_float(buy1)

        if (
            price_value is None
            or buy1_value is None
            or buy1_value <= 0
        ):
            return "—"

        delta = (
            (price_value - buy1_value)
            / buy1_value
            * 100
        )

        return f"{delta:+.2f}%"

    def _watch_opportunity_tag(self, price, buy1):
        """Zwraca semantyczny tag okazji zakupowej."""

        def to_float(value):
            if value is None:
                return None

            normalized = (
                str(value)
                .strip()
                .replace(" ", "")
                .replace(",", ".")
                .replace("%", "")
            )

            if normalized in {"", "—", "-"}:
                return None

            try:
                return float(normalized)
            except ValueError:
                return None

        price_value = to_float(price)
        buy1_value = to_float(buy1)

        if (
            price_value is None
            or buy1_value is None
            or buy1_value <= 0
        ):
            return ""

        delta = (
            (price_value - buy1_value)
            / buy1_value
            * 100
        )

        if delta <= -5:
            return "watch_buy_strong"

        if delta <= 0:
            return "watch_buy"

        if delta <= 3:
            return "watch_near"

        if delta <= 8:
            return "watch_wait"

        return "watch_expensive"


    @staticmethod
    def _watch_numeric_sort_value(value, *, reverse):
        """Zwraca bezpieczny klucz sortowania liczbowego."""

        normalized = str(value).strip().replace(
            ",",
            ".",
        )

        if normalized in {"", "—", "-"}:
            return float("-inf") if reverse else float("inf")

        normalized = normalized.replace("%", "")

        try:
            return float(normalized)
        except ValueError:
            return float("-inf") if reverse else float("inf")

    def _sort_watchlist_column(self, column):
        """Sortuje Watchlistę po wskazanej kolumnie."""

        numeric_columns = {
            "price",
            "delta",
            "b1",
            "b2",
            "b3",
            "stop",
            "take",
            "weight",
            "margin",
            "upside",
            "dividend",
        }

        reverse = self._watch_sort_reverse.get(
            column,
            False,
        )

        rows = []

        for item_id in self.tree.get_children(""):
            raw_value = self.tree.set(
                item_id,
                column,
            )

            if column in numeric_columns:
                sort_value = self._watch_numeric_sort_value(
                    raw_value,
                    reverse=reverse,
                )
            else:
                sort_value = (
                    raw_value.strip().casefold()
                    if raw_value
                    else ""
                )

            rows.append((sort_value, item_id))

        rows.sort(
            key=lambda row: row[0],
            reverse=reverse,
        )

        for index, (_value, item_id) in enumerate(rows):
            self.tree.move(
                item_id,
                "",
                index,
            )

        self._watch_sort_reverse[column] = not reverse
