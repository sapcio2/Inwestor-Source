
import tkinter as tk, threading
from pathlib import Path
from tkinter import ttk,filedialog,messagebox,simpledialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import XTB_DIR, load_config, save_config
from app.core.services.account_type import AccountType
from app.database.db import connect,init_schema
from app.database.backup import backup_database
from app.importers.xtb import import_file
from app.market.quotes import refresh_all as refresh_quotes,provider_ticker
from app.market.technical import download_history,add_indicators,summary
from app.portfolio.positions import valued_positions
from app.services.watchlist import signal
from app.services.risk import analyze
from app.services.planner import build_plan,save_plan
from app.services.calendar import EVENT_TYPES,save_event,alert
from app.ui.scanner_tab import ScannerTab
from app.ui.fundamentals_tab import FundamentalsTab
from app.ui.alerts_tab import AlertsTab
from app.ui.decision_assistant_tab import DecisionAssistantTab
from app.ui.portfolio_simulator_tab import PortfolioSimulatorTab
from app.ui.backtest_tab import BacktestTab
from app.ui.reports_tab import ReportsTab
from app.ui.automation_tab import AutomationTab
from app.ui.ike_tab import IkeTab
from app.ui.settings_tab import SettingsTab
from app.ui.profile_tab import ProfileTab
from app.ui.first_run_wizard import FirstRunWizard
from app.ui.system25_tab import System25Tab
from app.ui.decision_center_tab import DecisionCenterTab
from app.ui.action_plan_tab import ActionPlanTab
from app.ui.performance_tab import PerformanceTab
from app.ui.events_center_tab import EventsCenterTab
from app.ui.valuation_tab import ValuationTab
from app.ui.strategy_effectiveness_tab import StrategyEffectivenessTab
from app.ui.capital_management_tab import CapitalManagementTab
from app.ui.opportunity_scanner_tab import OpportunityScannerTab
from app.ui.intelligent_portfolio_tab import IntelligentPortfolioTab
from app.ui.daily_briefing_tab import DailyBriefingTab
from app.ui.orders_center_tab import OrdersCenterTab
from app.dashboard.dashboard import DashboardFrame
from app.core.task_queue import task_queue
from app.services.first_run import should_show_wizard
from app.ui.theme import ThemeManager
from app.services.logging_service import configure_logging, log_exception, LOG_PATH
from app.core.version import APP_VERSION, WINDOW_TITLE
from app.core.services.order_matching import match_pending_orders
from app.core.services.refresh_events import RefreshEvent
from app.core.services.watchlist_service import watchlist_service
from app.ui.dialogs.watchlist_dialog import WatchlistDialog
from app.ui.dialogs.import_group_dialog import ImportGroupDialog

class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        configure_logging()
        self.title(WINDOW_TITLE)
        self.geometry("1680x980")
        self.minsize(1200,760)
        self.conn=connect(); init_schema(self.conn)

        config = load_config()
        configured_theme = (
            config.get("ui", {}).get("default_theme", "light")
        )
        self.current_theme = (
            configured_theme
            if configured_theme in {"light", "dark"}
            else "light"
        )

        self.theme_manager = ThemeManager(self)
        self.theme_manager.apply(self.current_theme)
        self._build(); self.refresh_all()
        self.after(
            150,
            lambda: self.apply_theme(
                self.current_theme,
                save=False,
            ),
        )
        self.after(350, self.maybe_show_first_run_wizard)
        self.protocol("WM_DELETE_WINDOW",self.close)

    def _build(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self, padding=(16, 10))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.columnconfigure(1, weight=1)

        ttk.Label(
            header,
            text=WINDOW_TITLE,
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")

        self.status=tk.StringVar(value="Gotowy")
        ttk.Label(
            header,
            textvariable=self.status,
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="w", padx=24)

        self.update_btn=ttk.Button(
            header,
            text="Aktualizuj dane",
            command=self.update_market,
            style="Accent.TButton",
        )
        self.update_btn.grid(row=0, column=2, padx=4)
        ttk.Button(
            header,
            text="Import XTB",
            command=self.import_xtb,
        ).grid(row=0, column=3, padx=4)
        ttk.Button(
            header,
            text="Diagnostyka",
            command=self.show_diagnostics,
        ).grid(row=0, column=4, padx=4)

        # Przewijany pasek boczny. W wersji 2.5 dolna sekcja SYSTEM
        # znajdowała się poza ekranem na mniejszych rozdzielczościach.
        self.sidebar_container = ttk.Frame(
            self,
            style="Sidebar.TFrame",
        )
        self.sidebar_container.grid(row=1, column=0, sticky="nsew")
        self.sidebar_container.rowconfigure(0, weight=1)
        self.sidebar_container.columnconfigure(0, weight=1)

        sidebar_background = (
            ttk.Style().lookup("Sidebar.TFrame", "background")
            or ttk.Style().lookup("TFrame", "background")
            or "#F0F0F0"
        )

        self.sidebar_canvas = tk.Canvas(
            self.sidebar_container,
            width=215,
            highlightthickness=0,
            borderwidth=0,
            background=sidebar_background,
        )
        self.sidebar_canvas.grid(row=0, column=0, sticky="nsew")

        self.sidebar_scrollbar = ttk.Scrollbar(
            self.sidebar_container,
            orient="vertical",
            command=self.sidebar_canvas.yview,
        )
        self.sidebar_scrollbar.grid(row=0, column=1, sticky="ns")
        self.sidebar_canvas.configure(
            yscrollcommand=self.sidebar_scrollbar.set,
            yscrollincrement=38,
        )

        self.sidebar = ttk.Frame(
            self.sidebar_canvas,
            style="Sidebar.TFrame",
            padding=(8, 12),
        )
        self.sidebar_window = self.sidebar_canvas.create_window(
            (0, 0),
            window=self.sidebar,
            anchor="nw",
        )
        self.sidebar.bind(
            "<Configure>",
            self._update_sidebar_scrollregion,
        )
        self.sidebar_canvas.bind(
            "<Configure>",
            self._resize_sidebar_window,
        )
        self._bind_sidebar_mousewheel(self.sidebar_canvas)
        self._bind_sidebar_mousewheel(self.sidebar_scrollbar)

        content = ttk.Frame(self, padding=(8, 4, 12, 12))
        content.grid(row=1, column=1, sticky="nsew")
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        self.nb=ttk.Notebook(content, style="Hidden.TNotebook")
        self.nb.grid(row=0, column=0, sticky="nsew")

        self.tabs={}
        for name in [
            "Centrum Dowodzenia","Dashboard","Automatyzacja","Centrum raportów","Centrum alertów",
            "Asystent decyzji","Symulator portfela","Backtest","Wyniki portfela","Wycena spółek","Skuteczność strategii","Ranking okazji","Portfel",
            "Watchlista","Skaner rynku","Fundamenty","Karta spółki","Ryzyko",
            "Plan zakupów","Centrum Zleceń","Plan działań","Zarządzanie kapitałem","Daily Briefing","Inteligentny portfel","Centrum decyzji","Centrum wydarzeń","IKE","Kalendarz","Transakcje","Dywidendy",
            "Notowania","System 2.5","Profil","Ustawienia"
        ]:
            f=ttk.Frame(self.nb,padding=10)
            self.nb.add(f,text=name)
            self.tabs[name]=f

        self._command_center()
        self._dashboard()
        self._automation()
        self._reports()
        self._alerts()
        self._decision_assistant()
        self._portfolio_simulator()
        self._backtest()
        self._performance()
        self._valuation()
        self._strategy_effectiveness()
        self._opportunity_scanner()
        self._portfolio()
        self._watchlist()
        self._scanner()
        self._fundamentals()
        self._company()
        self._risk()
        self._planner()
        self._orders_center()
        self._action_plan()
        self._capital_management()
        self._daily_briefing()
        self._intelligent_portfolio()
        self._decision_center()
        self._events_center()
        self._ike()
        self._calendar()
        self._simple_tables()
        self._system25()
        self._profile()
        self._settings()
        self._build_sidebar()
        self._bind_sidebar_mousewheel_tree(self.sidebar)
        self.show_page("Centrum Dowodzenia")

        self.footer = ttk.Frame(self, padding=(10, 4))
        self.footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.footer.columnconfigure(0, weight=1)
        ttk.Label(
            self.footer,
            text=f"Inwestor {APP_VERSION} • Centrum Dowodzenia • dane w ~/.local/share/inwestor",
            style="Muted.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            self.footer,
            text="Dane i wyniki mają charakter pomocniczy",
            style="Muted.TLabel",
        ).grid(row=0, column=1, sticky="e")


    def _update_sidebar_scrollregion(self, event=None):
        self.sidebar_canvas.configure(
            scrollregion=self.sidebar_canvas.bbox("all")
        )

    def _resize_sidebar_window(self, event):
        self.sidebar_canvas.itemconfigure(
            self.sidebar_window,
            width=event.width,
        )

    def _bind_sidebar_mousewheel(self, widget):
        """Przypina przewijanie wyłącznie do elementów sidebara."""

        widget.bind(
            "<MouseWheel>",
            self._scroll_sidebar_mousewheel,
            add="+",
        )
        widget.bind(
            "<Button-4>",
            self._scroll_sidebar_linux,
            add="+",
        )
        widget.bind(
            "<Button-5>",
            self._scroll_sidebar_linux,
            add="+",
        )

    def _bind_sidebar_mousewheel_tree(self, widget):
        """Przypina przewijanie do całego drzewa elementów sidebara."""

        self._bind_sidebar_mousewheel(widget)

        for child in widget.winfo_children():
            self._bind_sidebar_mousewheel_tree(child)

    def _scroll_sidebar_mousewheel(self, event):
        if not event.delta:
            return None

        steps = -int(event.delta / 120)

        if steps == 0:
            steps = -1 if event.delta > 0 else 1

        self.sidebar_canvas.yview_scroll(
            steps,
            "units",
        )

        return "break"

    def _scroll_sidebar_linux(self, event):
        direction = -1 if event.num == 4 else 1
        self.sidebar_canvas.yview_scroll(direction, "units")

        return "break"

    def make_tree(self,parent,columns,headings,width=110):
        c=ttk.Frame(parent); c.pack(fill="both",expand=True)
        tree=ttk.Treeview(c,columns=columns,show="headings")
        y=ttk.Scrollbar(c,orient="vertical",command=tree.yview); x=ttk.Scrollbar(c,orient="horizontal",command=tree.xview)
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        tree.grid(row=0,column=0,sticky="nsew"); y.grid(row=0,column=1,sticky="ns"); x.grid(row=1,column=0,sticky="ew")
        c.rowconfigure(0,weight=1); c.columnconfigure(0,weight=1)
        for col,h in zip(columns,headings):
            tree.heading(col,text=h); tree.column(col,width=width,anchor="center")
        return tree

    def _command_center(self):
        """Buduje główny ekran Inwestora 4.0."""

        placeholder = self.tabs["Centrum Dowodzenia"]

        dashboard = DashboardFrame(placeholder)
        dashboard.pack(fill="both", expand=True)

        self.command_center = dashboard

        # Udostępnienie obsługi zmiany motywu kontenerowi zakładki.
        placeholder.on_theme_changed = (
            dashboard.on_theme_changed
        )

        # Pierwsze wypełnienie widgetów po zbudowaniu interfejsu.
        dashboard.after_idle(dashboard.refresh)



    def _dashboard(self):
        p=self.tabs["Dashboard"]; self.metrics={}
        grid=ttk.Frame(p); grid.pack(fill="x")
        for i,(k,l) in enumerate([("value","Wartość"),("gain","Zysk"),("ordinary","Zwykły"),("ike","IKE"),("div","Dywidendy"),("alerts","Sygnały")]):
            b=ttk.LabelFrame(grid,text=l,padding=10); b.grid(row=i//3,column=i%3,sticky="nsew",padx=5,pady=5); grid.columnconfigure(i%3,weight=1)
            v=tk.StringVar(value="—"); ttk.Label(b,textvariable=v,font=("Sans",14,"bold")).pack(); self.metrics[k]=v
        self.account_tree=self.make_tree(p,("acc","num","count","value","gain"),("Rachunek","Numer","Pozycje","Wartość","Zysk"))





    def _build_sidebar(self):
        sections = [
            ("START", [
                ("Centrum Dowodzenia", "Centrum Dowodzenia"),
                ("Dashboard 3.10", "Dashboard"),
                ("Pełna aktualizacja", "Automatyzacja"),
                ("Raport dzienny", "Centrum raportów"),
            ]),
            ("DECYZJE", [
                ("Alerty", "Centrum alertów"),
                ("Asystent decyzji", "Asystent decyzji"),
                ("Plan zakupów", "Plan zakupów"),
                ("Centrum Zleceń", "Centrum Zleceń"),
                ("Plan działań", "Plan działań"),
                ("Zarządzanie kapitałem", "Zarządzanie kapitałem"),
                ("Daily Briefing", "Daily Briefing"),
                ("Inteligentny portfel", "Inteligentny portfel"),
                ("Centrum decyzji", "Centrum decyzji"),
                ("Centrum wydarzeń", "Centrum wydarzeń"),
                ("Symulator", "Symulator portfela"),
            ]),
            ("ANALIZA", [
                ("Wyniki i benchmarki", "Wyniki portfela"),
                ("Wycena spółek", "Wycena spółek"),
                ("Skuteczność strategii", "Skuteczność strategii"),
                ("Ranking okazji", "Ranking okazji"),
                ("Portfel", "Portfel"),
                ("Watchlista", "Watchlista"),
                ("Skaner rynku", "Skaner rynku"),
                ("Fundamenty", "Fundamenty"),
                ("Karta spółki", "Karta spółki"),
                ("Ryzyko", "Ryzyko"),
                ("Backtest", "Backtest"),
            ]),
            ("EWIDENCJA", [
                ("IKE", "IKE"),
                ("Kalendarz", "Kalendarz"),
                ("Transakcje", "Transakcje"),
                ("Dywidendy", "Dywidendy"),
                ("Notowania", "Notowania"),
            ]),
            ("SYSTEM", [
                ("System 2.5", "System 2.5"),
                ("Profil i przenoszenie", "Profil"),
                ("Ustawienia", "Ustawienia"),
            ]),
        ]

        for section, entries in sections:
            ttk.Label(
                self.sidebar,
                text=section,
                style="Muted.TLabel",
                font=("DejaVu Sans", 8, "bold"),
            ).pack(fill="x", padx=8, pady=(10, 3))
            for label, page in entries:
                ttk.Button(
                    self.sidebar,
                    text=label,
                    style="Nav.TButton",
                    command=lambda target=page: self.show_page(target),
                    width=22,
                ).pack(fill="x", pady=1)

    def show_page(self, page_name):
        for tab_id in self.nb.tabs():
            if self.nb.tab(tab_id, "text") == page_name:
                self.nb.select(tab_id)
                self.status.set(page_name)
                tab = self.tabs.get(page_name)
                refresh = getattr(tab, "refresh", None)
                if callable(refresh):
                    try:
                        refresh()
                    except Exception as exc:
                        log_exception(f"Odświeżanie strony {page_name}", exc)
                return

    def apply_theme(self, mode, save=True):
        """Stosuje motyw i opcjonalnie zapisuje wybór użytkownika."""

        selected_mode = (
            mode
            if mode in {"light", "dark"}
            else "light"
        )

        self.current_theme = selected_mode
        self.theme_manager.apply(selected_mode)

        if hasattr(self, "sidebar_canvas"):
            sidebar_background = (
                ttk.Style().lookup(
                    "Sidebar.TFrame",
                    "background",
                )
                or ttk.Style().lookup(
                    "TFrame",
                    "background",
                )
                or "#F0F0F0"
            )

            self.sidebar_canvas.configure(
                background=sidebar_background,
            )

        if hasattr(self, "watch_tree"):
            self._configure_watchlist_tags()

        self._broadcast_theme_change(selected_mode)

        if save:
            config = load_config()
            ui_config = config.setdefault("ui", {})
            ui_config["default_theme"] = selected_mode
            save_config(config)

    def _broadcast_theme_change(self, mode):
        """Przekazuje zmianę motywu otwartym zakładkom.

        Zakładka może opcjonalnie udostępnić metodę:

            on_theme_changed(mode)

        Brak tej metody nie wpływa na jej działanie.
        """

        tabs = getattr(self, "tabs", {})

        for tab_name, tab in tabs.items():
            theme_hook = getattr(
                tab,
                "on_theme_changed",
                None,
            )

            if not callable(theme_hook):
                continue

            try:
                theme_hook(mode)
            except Exception as exc:
                log_exception(
                    f"Zmiana motywu zakładki {tab_name}",
                    exc,
                )










    def _daily_briefing(self):
        placeholder = self.tabs.get("Daily Briefing")
        if placeholder is not None:
            placeholder.destroy()
        page = DailyBriefingTab(self.nb, self.conn)
        self.nb.add(page, text="Daily Briefing")
        self.tabs["Daily Briefing"] = page

    def _intelligent_portfolio(self):
        placeholder = self.tabs.get("Inteligentny portfel")
        if placeholder is not None:
            placeholder.destroy()
        page = IntelligentPortfolioTab(self.nb, self.conn)
        self.nb.add(page, text="Inteligentny portfel")
        self.tabs["Inteligentny portfel"] = page

    def _opportunity_scanner(self):
        placeholder = self.tabs.get("Ranking okazji")
        if placeholder is not None:
            placeholder.destroy()
        page = OpportunityScannerTab(self.nb, self.conn)
        self.nb.add(page, text="Ranking okazji")
        self.tabs["Ranking okazji"] = page

    def _capital_management(self):
        placeholder = self.tabs.get("Zarządzanie kapitałem")
        if placeholder is not None:
            placeholder.destroy()
        page = CapitalManagementTab(self.nb, self.conn)
        self.nb.add(page, text="Zarządzanie kapitałem")
        self.tabs["Zarządzanie kapitałem"] = page

    def _strategy_effectiveness(self):
        placeholder = self.tabs.get("Skuteczność strategii")
        if placeholder is not None:
            placeholder.destroy()
        page = StrategyEffectivenessTab(self.nb, self.conn)
        self.nb.add(page, text="Skuteczność strategii")
        self.tabs["Skuteczność strategii"] = page

    def _valuation(self):
        placeholder = self.tabs.get("Wycena spółek")
        if placeholder is not None:
            placeholder.destroy()
        page = ValuationTab(self.nb, self.conn)
        self.nb.add(page, text="Wycena spółek")
        self.tabs["Wycena spółek"] = page

    def _events_center(self):
        placeholder = self.tabs["Centrum wydarzeń"]
        placeholder.destroy()
        page = EventsCenterTab(self.nb, self.conn)
        self.nb.add(page, text="Centrum wydarzeń")
        self.tabs["Centrum wydarzeń"] = page

    def _performance(self):
        placeholder = self.tabs["Wyniki portfela"]
        placeholder.destroy()
        page = PerformanceTab(self.nb, self.conn)
        self.nb.add(page, text="Wyniki portfela")
        self.tabs["Wyniki portfela"] = page

    def _action_plan(self):
        placeholder = self.tabs["Plan działań"]
        placeholder.destroy()
        page = ActionPlanTab(self.nb, self.conn)
        self.nb.add(page, text="Plan działań")
        self.tabs["Plan działań"] = page

    def _decision_center(self):
        DecisionCenterTab(self.tabs["Centrum decyzji"], self.conn).pack(fill="both",expand=True)

    def _ike(self):
        placeholder = self.tabs["IKE"]
        placeholder.destroy()
        page = IkeTab(self.nb, self.conn)
        self.nb.add(page, text="IKE")
        self.tabs["IKE"] = page



    def maybe_show_first_run_wizard(self):
        try:
            if not should_show_wizard():
                return
            wizard = FirstRunWizard(
                self,
                reconnect_callback=self.reconnect_database,
            )
            self.wait_window(wizard)
            self.show_page("Dashboard")
        except Exception as exc:
            log_exception("Kreator pierwszego uruchomienia", exc)

    def reconnect_database(self):
        try:
            self.conn.close()
        except Exception:
            pass
        self.conn = connect()
        init_schema(self.conn)

        for tab in self.tabs.values():
            if hasattr(tab, "connection"):
                tab.connection = self.conn

        try:
            self.refresh_all()
            self.refresh_child_tabs()
        except Exception as exc:
            log_exception("Odświeżanie po imporcie profilu", exc)


    def _system25(self):
        placeholder = self.tabs["System 2.5"]
        placeholder.destroy()
        page = System25Tab(self.nb, self.conn)
        self.nb.add(page, text="System 2.5")
        self.tabs["System 2.5"] = page

    def _profile(self):
        placeholder = self.tabs["Profil"]
        placeholder.destroy()
        page = ProfileTab(
            self.nb,
            self.conn,
            reconnect_callback=self.reconnect_database,
        )
        self.nb.add(page, text="Profil")
        self.tabs["Profil"] = page

    def _settings(self):
        placeholder = self.tabs["Ustawienia"]
        placeholder.destroy()
        page = SettingsTab(
            self.nb,
            self.conn,
            theme_callback=self.apply_theme,
            initial_theme=self.current_theme,
        )
        self.nb.add(page, text="Ustawienia")
        self.tabs["Ustawienia"] = page

    def _automation(self):
        placeholder = self.tabs["Automatyzacja"]
        placeholder.destroy()
        automation = AutomationTab(self.nb, self.conn)
        self.nb.insert(1, automation, text="Automatyzacja")
        self.tabs["Automatyzacja"] = automation

    def _reports(self):
        placeholder = self.tabs["Centrum raportów"]
        placeholder.destroy()
        reports = ReportsTab(self.nb, self.conn)
        self.nb.insert(1, reports, text="Centrum raportów")
        self.tabs["Centrum raportów"] = reports

    def _alerts(self):
        placeholder = self.tabs["Centrum alertów"]
        placeholder.destroy()
        alerts = AlertsTab(self.nb, self.conn)
        self.nb.insert(1, alerts, text="Centrum alertów")
        self.tabs["Centrum alertów"] = alerts


    def _decision_assistant(self):
        placeholder = self.tabs["Asystent decyzji"]
        placeholder.destroy()
        assistant = DecisionAssistantTab(self.nb, self.conn)
        self.nb.insert(2, assistant, text="Asystent decyzji")
        self.tabs["Asystent decyzji"] = assistant


    def _portfolio_simulator(self):
        placeholder = self.tabs["Symulator portfela"]
        placeholder.destroy()
        simulator = PortfolioSimulatorTab(self.nb, self.conn)
        self.nb.insert(3, simulator, text="Symulator portfela")
        self.tabs["Symulator portfela"] = simulator


    def _backtest(self):
        placeholder = self.tabs["Backtest"]
        placeholder.destroy()
        backtest = BacktestTab(self.nb, self.conn)
        self.nb.insert(4, backtest, text="Backtest")
        self.tabs["Backtest"] = backtest

    def _portfolio(self):
        self.portfolio_tree=self.make_tree(self.tabs["Portfel"],
            ("acc","name","ticker","shares","avg","price","cur","fx","value","gain","ret"),
            ("Rachunek","Spółka","Ticker","Akcje","Śr.cena","Kurs","Waluta","FX","Wartość PLN","Zysk PLN","Zwrot %"))

    def _watchlist(self):
        p = self.tabs["Watchlista"]

        bar = ttk.Frame(p)
        bar.pack(fill="x", pady=(0, 6))

        edit_group = ttk.Frame(bar)
        edit_group.pack(side="left")

        ttk.Button(
            edit_group,
            text="➕ Dodaj",
            command=self.add_watch,
        ).pack(side="left")

        ttk.Button(
            edit_group,
            text="✏ Edytuj",
            command=self.edit_selected_watch,
        ).pack(side="left", padx=(6, 0))

        ttk.Button(
            edit_group,
            text="📥 Import grupy…",
            command=self.import_watchlist_group,
        ).pack(side="left", padx=(6, 0))

        state_group = ttk.Frame(bar)
        state_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            state_group,
            text="▶ Włącz",
            command=self.enable_selected_watch,
        ).pack(side="left")

        ttk.Button(
            state_group,
            text="⏸ Wyłącz",
            command=self.disable_selected_watch,
        ).pack(side="left", padx=(6, 0))

        delete_group = ttk.Frame(bar)
        delete_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            delete_group,
            text="🗑 Usuń",
            command=self.delete_selected_watch,
        ).pack(side="left")

        refresh_group = ttk.Frame(bar)
        refresh_group.pack(side="left", padx=(20, 0))

        ttk.Button(
            refresh_group,
            text="🔄 Odśwież",
            command=self.refresh_watchlist,
        ).pack(side="left")

        filters = ttk.Frame(p)
        filters.pack(fill="x", pady=(0, 8))

        self.watch_market_var = tk.StringVar(value="Wszystkie")
        self.watch_group_var = tk.StringVar(value="Wszystkie")
        self.watch_status_var = tk.StringVar(value="Wszystkie")
        self.watch_search_var = tk.StringVar()

        ttk.Label(
            filters,
            text="Rynek:",
        ).pack(side="left")

        market_combo = ttk.Combobox(
            filters,
            textvariable=self.watch_market_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_markets(),
            ),
            state="readonly",
            width=12,
        )
        market_combo.pack(side="left", padx=(6, 18))
        market_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh_watchlist(),
        )

        ttk.Label(
            filters,
            text="Grupa:",
        ).pack(side="left")

        self.watch_group_combo = ttk.Combobox(
            filters,
            textvariable=self.watch_group_var,
            values=(
                "Wszystkie",
                *watchlist_service.get_groups(),
            ),
            state="readonly",
            width=14,
        )
        self.watch_group_combo.pack(side="left", padx=(6, 18))
        self.watch_group_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh_watchlist(),
        )

        ttk.Label(
            filters,
            text="Status:",
        ).pack(side="left")

        status_combo = ttk.Combobox(
            filters,
            textvariable=self.watch_status_var,
            values=("Wszystkie", "Aktywne", "Wyłączone"),
            state="readonly",
            width=12,
        )
        status_combo.pack(side="left", padx=(6, 18))
        status_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh_watchlist(),
        )

        ttk.Label(
            filters,
            text="Szukaj:",
        ).pack(side="left")

        search_entry = ttk.Entry(
            filters,
            textvariable=self.watch_search_var,
            width=28,
        )
        search_entry.pack(side="left", padx=(6, 0))
        search_entry.bind(
            "<KeyRelease>",
            lambda _event: self.refresh_watchlist(),
        )

        self.watch_tree = self.make_tree(
            p,
            (
                "ticker",
                "name",
                "group",
                "price",
                "delta",
                "b1",
                "b2",
                "b3",
                "stop",
                "take",
                "weight",
                "sig",
                "status",
            ),
            (
                "Ticker",
                "Spółka",
                "Grupa",
                "Kurs",
                "Od Kup1",
                "Kup1",
                "Kup2",
                "Kup3",
                "Stop",
                "Take",
                "Udział %",
                "Sygnał",
                "Status",
            ),
        )

        self._watch_sort_reverse = {}
        self._configure_watchlist_tags()

        for column in self.watch_tree["columns"]:
            heading_text = self.watch_tree.heading(
                column,
                "text",
            )
            self.watch_tree.heading(
                column,
                text=heading_text,
                command=lambda selected=column: (
                    self._sort_watchlist_column(selected)
                ),
            )

        self.watch_tree.bind(
            "<Double-1>",
            lambda _event: self.edit_selected_watch(),
        )


    def _configure_watchlist_tags(self):
        """Konfiguruje semantyczne kolory wierszy Watchlisty."""

        if not hasattr(self, "watch_tree"):
            return

        if self.theme_manager.mode == "dark":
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
            self.watch_tree.tag_configure(
                tag_name,
                **options,
            )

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
        }

        reverse = self._watch_sort_reverse.get(
            column,
            False,
        )

        rows = []

        for item_id in self.watch_tree.get_children(""):
            raw_value = self.watch_tree.set(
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
            self.watch_tree.move(
                item_id,
                "",
                index,
            )

        self._watch_sort_reverse[column] = not reverse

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


    def _scanner(self):
        placeholder = self.tabs["Skaner rynku"]
        placeholder.destroy()
        scanner = ScannerTab(self.nb, self.conn)
        tab_index = 3
        self.nb.insert(tab_index, scanner, text="Skaner rynku")
        self.tabs["Skaner rynku"] = scanner


    def _fundamentals(self):
        placeholder = self.tabs["Fundamenty"]
        placeholder.destroy()
        fundamentals = FundamentalsTab(self.nb, self.conn)
        tab_index = 4
        self.nb.insert(tab_index, fundamentals, text="Fundamenty")
        self.tabs["Fundamenty"] = fundamentals

    def _company(self):
        p=self.tabs["Karta spółki"]
        top=ttk.Frame(p); top.pack(fill="x")
        self.company_var=tk.StringVar()
        self.company_combo=ttk.Combobox(top,textvariable=self.company_var,state="readonly",width=32); self.company_combo.pack(side="left")
        self.period_var=tk.StringVar(value="1y")
        ttk.Combobox(top,textvariable=self.period_var,state="readonly",values=["6mo","1y","2y","5y"],width=8).pack(side="left",padx=5)
        ttk.Button(top,text="Analizuj",command=self.load_company).pack(side="left")
        self.company_metrics={}; mg=ttk.Frame(p); mg.pack(fill="x")
        for i,(k,l) in enumerate([("price","Kurs"),("trend","Trend"),("ema20","EMA20"),("ema50","EMA50"),("ema200","EMA200"),("rsi","RSI"),("macd","MACD"),("atr","ATR"),("sup","Wsparcie"),("res","Opór")]):
            b=ttk.LabelFrame(mg,text=l,padding=5); b.grid(row=i//5,column=i%5,sticky="nsew",padx=3,pady=3); mg.columnconfigure(i%5,weight=1)
            v=tk.StringVar(value="—"); ttk.Label(b,textvariable=v,font=("Sans",11,"bold")).pack(); self.company_metrics[k]=v
        self.company_fig=Figure(figsize=(11,6),dpi=100); self.company_canvas=FigureCanvasTkAgg(self.company_fig,master=p); self.company_canvas.get_tk_widget().pack(fill="both",expand=True)

    def _risk(self):
        p=self.tabs["Ryzyko"]; self.risk_vars={}
        grid=ttk.Frame(p); grid.pack(fill="x")
        for i,(k,l) in enumerate([("score","Ocena"),("top3","TOP3"),("top5","TOP5")]):
            b=ttk.LabelFrame(grid,text=l,padding=8); b.grid(row=0,column=i,sticky="nsew",padx=4); grid.columnconfigure(i,weight=1)
            v=tk.StringVar(value="—"); ttk.Label(b,textvariable=v,font=("Sans",13,"bold")).pack(); self.risk_vars[k]=v
        self.risk_text=tk.Text(p,height=8); self.risk_text.pack(fill="x",pady=6)
        self.risk_fig=Figure(figsize=(10,5),dpi=100); self.risk_canvas=FigureCanvasTkAgg(self.risk_fig,master=p); self.risk_canvas.get_tk_widget().pack(fill="both",expand=True)

    def _planner(self):
        p=self.tabs["Plan zakupów"]; bar=ttk.Frame(p); bar.pack(fill="x")
        self.cash_var=tk.StringVar(value="10000"); self.reserve_var=tk.StringVar(value="20"); self.maxpos_var=tk.StringVar(value="12")
        for label,var in [("Kwota",self.cash_var),("Rezerwa %",self.reserve_var),("Max pozycja %",self.maxpos_var)]:
            ttk.Label(bar,text=label).pack(side="left",padx=(5,2)); ttk.Entry(bar,textvariable=var,width=10).pack(side="left")
        self.near_var=tk.BooleanVar(value=False); ttk.Checkbutton(bar,text="BLISKO ZAKUPU",variable=self.near_var).pack(side="left",padx=8)
        ttk.Button(bar,text="Oblicz",command=self.calculate_plan).pack(side="left",padx=4)
        self.plan_tree=self.make_tree(p,("prio","ticker","name","sig","shares","amount","target"),
            ("Priorytet","Ticker","Spółka","Sygnał","Akcje","Kwota PLN","Cel %"))
        self.plan_summary=tk.StringVar(value=""); ttk.Label(p,textvariable=self.plan_summary).pack(anchor="w",pady=5)

    def _orders_center(self):
        placeholder = self.tabs["Centrum Zleceń"]
        placeholder.destroy()

        orders_center = OrdersCenterTab(
            self.nb,
            self.conn,
            on_orders_changed=lambda **kwargs: self.refresh_command_center(
                event_type=RefreshEvent.ORDERS_CHANGED,
                **kwargs,
            ),
        )

        tab_index = self.nb.index(
            self.tabs["Plan zakupów"]
        ) + 1

        self.nb.insert(
            tab_index,
            orders_center,
            text="Centrum Zleceń",
        )

        self.tabs["Centrum Zleceń"] = orders_center

    def _calendar(self):
        p=self.tabs["Kalendarz"]; bar=ttk.Frame(p); bar.pack(fill="x",pady=(0,5))
        ttk.Button(bar,text="Dodaj wydarzenie",command=self.add_event).pack(side="left")
        self.calendar_tree=self.make_tree(p,("date","ticker","company","type","amount","status","alert"),
            ("Data","Ticker","Spółka","Typ","Kwota/akcję","Status","Alert"))

    def _simple_tables(self):
        self.tx_tree=self.make_tree(self.tabs["Transakcje"],("date","acc","ticker","side","qty","price"),
            ("Data","Rachunek","Ticker","Typ","Liczba","Cena"))
        self.div_tree=self.make_tree(self.tabs["Dywidendy"],("acc","ticker","gross","tax","net","cur"),
            ("Rachunek","Ticker","Brutto","Podatek","Netto","Waluta"))
        self.quote_tree=self.make_tree(self.tabs["Notowania"],("ticker","provider","price","cur","time"),
            ("Ticker","Symbol","Kurs","Waluta","Aktualizacja"))

    def import_xtb(self):
        files = filedialog.askopenfilenames(
            initialdir=str(XTB_DIR),
            filetypes=[
                ("CSV", "*.csv"),
                ("Wszystkie", "*.*"),
            ],
        )
        if not files:
            return

        backup_database()
        msgs = []
        errs = []

        for name in files:
            try:
                result = import_file(
                    self.conn,
                    Path(name),
                )
                msgs.append(
                    f"{result['file']}: "
                    f"{result['trades']} trans., "
                    f"{result['cash']} oper."
                )
            except Exception as exc:
                errs.append(
                    f"{Path(name).name}: {exc}"
                )

        matching = {
            "matched_count": 0,
            "ambiguous_count": 0,
        }

        try:
            matching = match_pending_orders(self.conn)
        except Exception as exc:
            errs.append(
                f"Automatyczne dopasowanie zleceń: {exc}"
            )
            log_exception(
                "Automatyczne dopasowanie zleceń po imporcie XTB",
                exc,
            )

        matched_count = int(
            matching.get("matched_count", 0)
        )
        ambiguous_count = int(
            matching.get("ambiguous_count", 0)
        )

        if matched_count:
            msgs.append(
                "Automatycznie zrealizowane zlecenia: "
                f"{matched_count}"
            )

        if ambiguous_count:
            msgs.append(
                "Niejednoznaczne dopasowania: "
                f"{ambiguous_count}"
            )

        self.refresh_all()

        orders_center = self.tabs.get(
            "Centrum Zleceń"
        )
        orders_refresh = getattr(
            orders_center,
            "refresh",
            None,
        )
        if callable(orders_refresh):
            orders_refresh()

        self.refresh_command_center(
            event_type=RefreshEvent.XTB_IMPORT,
        )

        message = "\n".join(
            msgs + errs
        ) or "Brak nowych danych"

        if errs:
            messagebox.showwarning(
                "Import",
                message,
            )
        else:
            messagebox.showinfo(
                "Import",
                message,
            )

    def update_market(self):
        self.update_btn.configure(state="disabled"); self.status.set("Aktualizacja…")
        threading.Thread(target=self._update_worker,daemon=True).start()

    def _update_worker(self):
        c=connect(); init_schema(c)
        try:
            r=refresh_quotes(c); c.close(); self.after(0,lambda:self._update_done(r))
        except Exception as e:
            log_exception("Aktualizacja notowań", e)
            c.close()
            error_text = str(e)
            self.after(0, lambda: self._update_error(error_text))

    def _update_done(self,r):
        # Połączenie używane przez GUI pozostaje otwarte. Wątek roboczy
        # korzysta z osobnego połączenia i tylko zapisuje dane do tej samej bazy.
        # Zamknięcie self.conn unieważniało połączenia przechowywane przez zakładki.
        self.update_btn.configure(state="normal")
        self.status.set("Zaktualizowano")
        try:
            self.refresh_all()
            self.refresh_child_tabs()
            self.refresh_command_center(
                event_type=RefreshEvent.QUOTES_UPDATED,
            )
        except Exception as exc:
            log_exception("Odświeżenie po aktualizacji danych", exc)
            messagebox.showerror(
                "Aktualizacja",
                f"Dane zapisano, ale nie udało się odświeżyć widoku:\n{exc}\n\n"
                f"Szczegóły zapisano w:\n{LOG_PATH}",
            )
            return
        if r["failed"]:
            messagebox.showwarning(
                "Aktualizacja",
                f"Zaktualizowano: {r['updated']}\nNie pobrano:\n" + "\n".join(r["failed"]),
            )
        else:
            messagebox.showinfo("Aktualizacja", f"Zaktualizowano: {r['updated']}")

    def _update_error(self,e):
        self.update_btn.configure(state="normal")
        self.status.set("Błąd")
        messagebox.showerror(
            "Aktualizacja",
            f"{e}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
        )

    def _get_selected_watch_ticker(self):
        """Zwraca ticker zaznaczonej pozycji Watchlisty."""

        selection = self.watch_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Brak zaznaczenia",
                "Najpierw zaznacz spółkę na Watchliście.",
                parent=self,
            )
            return None

        values = self.watch_tree.item(
            selection[0],
            "values",
        )

        if not values:
            return None

        return str(values[0]).strip().upper()

    def add_watch(self):
        """Otwiera formularz dodawania pozycji."""

        self.edit_watch()

    def import_watchlist_group(self):
        """Importuje wybraną gotową grupę do Watchlisty."""

        groups = watchlist_service.available_groups()

        if not groups:
            messagebox.showwarning(
                "Import grupy",
                "Brak dostępnych grup do importu.",
                parent=self,
            )
            return

        dialog = ImportGroupDialog(
            self,
            groups=groups,
        )
        group_name = dialog.show()

        if group_name is None:
            return

        try:
            result = watchlist_service.import_group(group_name)
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                "Import grupy",
                str(exc),
                parent=self,
            )
            return

        self.refresh_watchlist()

        messagebox.showinfo(
            "Import grupy zakończony",
            (
                f"Grupa: {result.group_name}\n\n"
                f"Dodano: {result.added}\n"
                f"Zaktualizowano: {result.updated}\n"
                f"Pominięto: {result.skipped}"
            ),
            parent=self,
        )

    def edit_selected_watch(self):
        """Otwiera formularz dla zaznaczonej pozycji."""

        ticker = self._get_selected_watch_ticker()

        if ticker is None:
            return

        self.edit_watch(ticker=ticker)

    def enable_selected_watch(self):
        """Włącza zaznaczoną pozycję Watchlisty."""

        ticker = self._get_selected_watch_ticker()

        if ticker is None:
            return

        if not watchlist_service.enable(ticker):
            messagebox.showwarning(
                "Watchlista",
                f"Nie znaleziono pozycji {ticker}.",
                parent=self,
            )
            return

        self.refresh_watchlist()

    def disable_selected_watch(self):
        """Wyłącza zaznaczoną pozycję Watchlisty."""

        ticker = self._get_selected_watch_ticker()

        if ticker is None:
            return

        if not watchlist_service.disable(ticker):
            messagebox.showwarning(
                "Watchlista",
                f"Nie znaleziono pozycji {ticker}.",
                parent=self,
            )
            return

        self.refresh_watchlist()

    def delete_selected_watch(self):
        """Usuwa zaznaczoną pozycję Watchlisty po potwierdzeniu."""

        ticker = self._get_selected_watch_ticker()

        if ticker is None:
            return

        confirmed = messagebox.askyesno(
            "Usuń z Watchlisty",
            (
                f"Czy na pewno usunąć {ticker} "
                "z Watchlisty?"
            ),
            parent=self,
        )

        if not confirmed:
            return

        if not watchlist_service.delete(ticker):
            messagebox.showwarning(
                "Watchlista",
                f"Nie znaleziono pozycji {ticker}.",
                parent=self,
            )
            return

        self.refresh_watchlist()

    def edit_watch(self, ticker=None):
        """Dodaje lub edytuje pozycję przez WatchlistService."""

        item = None

        if ticker is not None:
            normalized_ticker = ticker.strip().upper()
            item = watchlist_service.get_item(normalized_ticker)

            if item is None:
                messagebox.showwarning(
                    "Watchlista",
                    f"Nie znaleziono pozycji {normalized_ticker}.",
                    parent=self,
                )
                return

        dialog = WatchlistDialog(
            self,
            item=item,
            groups=watchlist_service.get_groups(),
            markets=watchlist_service.get_markets(),
            currencies=watchlist_service.get_currencies(),
        )
        data = dialog.show()

        if data is None:
            return

        try:
            watchlist_service.save_item(
                **data,
                notes=item.notes if item else "",
                enabled=item.enabled if item else True,
            )
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror(
                "Watchlista",
                str(exc),
                parent=self,
            )
            return

        self.refresh_watchlist()

    def load_company(self):
        label=self.company_var.get()
        if not label: return
        ticker=label.split(" — ")[0]
        row=self.conn.execute("SELECT * FROM instruments WHERE ticker=?",(ticker,)).fetchone()
        if not row: return
        symbol=provider_ticker(ticker,row["ticker_full"],row["market"])
        try:
            df=add_indicators(download_history(symbol,self.period_var.get())); info=summary(df)
        except Exception as e:
            messagebox.showerror("Karta spółki",str(e)); return
        for k,val in [("price",f"{info['close']:.2f}"),("trend",info["trend"]),("ema20",f"{info['ema20']:.2f}"),("ema50",f"{info['ema50']:.2f}"),("ema200",f"{info['ema200']:.2f}"),("rsi",f"{info['rsi']:.1f}"),("macd",f"{info['macd']:.3f}"),("atr",f"{info['atr']:.2f}"),("sup",", ".join(f"{x:.2f}" for x in info["supports"]) or "—"),("res",", ".join(f"{x:.2f}" for x in info["resistances"]) or "—")]:
            self.company_metrics[k].set(val)
        self.company_fig.clear(); ax1=self.company_fig.add_subplot(211); ax2=self.company_fig.add_subplot(212,sharex=ax1)
        ax1.plot(df.index,df["Close"],label="Close"); ax1.plot(df.index,df["EMA20"],label="EMA20"); ax1.plot(df.index,df["EMA50"],label="EMA50"); ax1.plot(df.index,df["EMA200"],label="EMA200"); ax1.legend(); ax1.grid(True)
        ax2.plot(df.index,df["RSI14"],label="RSI"); ax2.axhline(70,linestyle="--"); ax2.axhline(30,linestyle="--"); ax2.set_ylim(0,100); ax2.grid(True)
        self.company_fig.tight_layout(); self.company_canvas.draw()

    def calculate_plan(self):
        try:
            plan=build_plan(self.conn,float(self.cash_var.get().replace(",",".")),float(self.reserve_var.get().replace(",",".")),float(self.maxpos_var.get().replace(",",".")),self.near_var.get())
        except Exception as e:
            messagebox.showerror("Plan",str(e)); return
        self.plan_tree.delete(*self.plan_tree.get_children())
        for r in plan["purchases"]:
            self.plan_tree.insert("","end",values=(r["priority"],r["ticker"],r["name"],r["signal"],r["shares"],f"{r['amount_pln']:,.2f}",f"{r['target']:.1f}"))
        self.plan_summary.set(f"Zaplanowano {plan['allocated']:,.2f} zł; pozostanie {plan['cash_left']:,.2f} zł")

    def add_event(self):
        ticker=simpledialog.askstring("Kalendarz","Ticker:") or ""
        company=simpledialog.askstring("Kalendarz","Spółka:") or ticker
        event_type=simpledialog.askstring("Kalendarz","Typ wydarzenia:",initialvalue=EVENT_TYPES[0]) or EVENT_TYPES[0]
        event_date=simpledialog.askstring("Kalendarz","Data RRRR-MM-DD:")
        if not event_date: return
        data={"ticker":ticker.upper(),"company_name":company,"event_type":event_type,"event_date":event_date,
              "status":"PLANOWANE","source":"RĘCZNIE","reminder_days":3}
        try: save_event(self.conn,data)
        except Exception as e: messagebox.showerror("Kalendarz",str(e)); return
        self.refresh_calendar()

    def refresh_command_center(
        self,
        *,
        event_type: str | None = None,
        force_refresh: bool = False,
    ):
        """Odświeża Centrum Dowodzenia przez jeden punkt wejścia.

        Import XTB i aktualizacja notowań unieważniają dane rynkowe,
        dlatego zawsze wymuszają ponowne przeliczenie Dashboardu.
        """

        full_refresh_events = {
            RefreshEvent.XTB_IMPORT,
            RefreshEvent.QUOTES_UPDATED,
        }
        effective_force_refresh = (
            force_refresh
            or event_type in full_refresh_events
        )

        command_center = self.__dict__.get(
            "command_center"
        )
        refresh_method = getattr(
            command_center,
            "refresh",
            None,
        )

        if not callable(refresh_method):
            return

        refresh_method(
            force_refresh=effective_force_refresh,
        )

    def refresh_all(self):
        positions=valued_positions(self.conn)
        total=sum(p["value_pln"] for p in positions); gain=sum(p["unrealized_pln"] for p in positions)
        ordinary=sum(p["value_pln"] for p in positions if p["account_type"] == AccountType.ORDINARY)
        ike=sum(p["value_pln"] for p in positions if p["account_type"] == AccountType.IKE)
        div=float(self.conn.execute("SELECT COALESCE(SUM(amount),0) FROM cash_operations WHERE operation_type IN ('Dividend','Withholding tax') AND currency='PLN'").fetchone()[0])
        alerts = watchlist_service.count_actionable_signals()
        for k,v in [("value",f"{total:,.2f} zł"),("gain",f"{gain:+,.2f} zł"),("ordinary",f"{ordinary:,.2f} zł"),("ike",f"{ike:,.2f} zł"),("div",f"{div:,.2f} zł"),("alerts",str(alerts))]: self.metrics[k].set(v)

        self.account_tree.delete(*self.account_tree.get_children()); grouped={}
        for p in positions:
            key=(p["account_type"],p["account_number"]); g=grouped.setdefault(key,[0,0,0]); g[0]+=1; g[1]+=p["value_pln"]; g[2]+=p["unrealized_pln"]
        for (acc,num),g in grouped.items(): self.account_tree.insert("","end",values=(acc,num,g[0],f"{g[1]:,.2f}",f"{g[2]:+,.2f}"))

        self.portfolio_tree.delete(*self.portfolio_tree.get_children())
        for p in positions: self.portfolio_tree.insert("","end",values=(p["account_type"],p["name"],p["ticker"],f"{p['shares']:.4f}",f"{p['avg_price']:.4f}",f"{p['current_price']:.4f}" if p["current_price"] else "—",p["currency"],f"{p['fx']:.4f}" if p["fx"] else "—",f"{p['value_pln']:,.2f}" if p["value_pln"] else "—",f"{p['unrealized_pln']:+,.2f}" if p["value_pln"] else "—",f"{p['return_pct']:+.2f}%" if p["value_pln"] else "—"))

        self.company_combo["values"]=[f"{r['ticker']} — {r['name']}" for r in self.conn.execute("SELECT ticker,name FROM instruments ORDER BY name")]
        if self.company_combo["values"] and not self.company_var.get(): self.company_var.set(self.company_combo["values"][0])
        self.refresh_watchlist(); self.refresh_risk(); self.refresh_calendar(); self.refresh_simple()

    def refresh_watchlist(self):
        """Odświeża widok Watchlisty z uwzględnieniem filtrów."""

        self.watch_tree.delete(
            *self.watch_tree.get_children()
        )

        def fmt(value):
            if value is None:
                return ""

            return f"{value:.2f}"

        market_filter = self.watch_market_var.get().strip()
        group_filter = self.watch_group_var.get().strip()
        status_filter = self.watch_status_var.get().strip()
        search_filter = self.watch_search_var.get().strip().lower()

        available_groups = (
            "Wszystkie",
            *watchlist_service.get_groups(),
        )
        self.watch_group_combo.configure(values=available_groups)

        if group_filter not in available_groups:
            group_filter = "Wszystkie"
            self.watch_group_var.set(group_filter)

        for item in watchlist_service.get_items(
            enabled_only=False,
        ):
            if (
                market_filter != "Wszystkie"
                and item.market.upper() != market_filter.upper()
            ):
                continue

            if (
                group_filter != "Wszystkie"
                and item.group_name != group_filter
            ):
                continue

            if status_filter == "Aktywne" and not item.enabled:
                continue

            if status_filter == "Wyłączone" and item.enabled:
                continue

            searchable_text = (
                f"{item.ticker} {item.name} {item.group_name}"
            ).lower()

            if (
                search_filter
                and search_filter not in searchable_text
            ):
                continue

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

            self.watch_tree.insert(
                "",
                "end",
                values=(
                    item.ticker,
                    item.name,
                    item.group_name or "—",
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
                    item.signal,
                    status,
                ),
                tags=(
                    (opportunity_tag,)
                    if opportunity_tag
                    else ()
                ),
            )

    def refresh_risk(self):
        d=analyze(self.conn); self.risk_vars["score"].set(f"{d['score']}/100"); self.risk_vars["top3"].set(f"{d['top3']:.1f}%"); self.risk_vars["top5"].set(f"{d['top5']:.1f}%")
        self.risk_text.delete("1.0","end"); self.risk_text.insert("end","\n".join("• "+w for w in d["warnings"]) or "Brak istotnych ostrzeżeń.")
        self.risk_fig.clear()
        for idx,(rows,title) in enumerate([(d["by_ticker"][:8],"Pozycje"),(d["by_sector"],"Sektory"),(d["by_market"],"Rynki"),(d["by_currency"],"Waluty")],1):
            ax=self.risk_fig.add_subplot(2,2,idx); labels=[x[0] for x in rows]; vals=[x[1] for x in rows]
            if vals: ax.pie(vals,labels=labels,autopct="%1.0f%%"); ax.set_title(title)
        self.risk_fig.tight_layout(); self.risk_canvas.draw()

    def refresh_calendar(self):
        self.calendar_tree.delete(*self.calendar_tree.get_children())
        for r in self.conn.execute("SELECT * FROM calendar_events ORDER BY event_date"):
            amount="" if r["amount_per_share"] is None else f"{r['amount_per_share']:.4f}"
            self.calendar_tree.insert("","end",values=(r["event_date"],r["ticker"],r["company_name"],r["event_type"],amount,r["status"],alert(r)))

    def refresh_simple(self):
        self.tx_tree.delete(*self.tx_tree.get_children())
        for r in self.conn.execute("SELECT trade_time,account_type,ticker,side,quantity,price FROM trades ORDER BY trade_time DESC LIMIT 500"):
            self.tx_tree.insert("","end",values=(r["trade_time"],r["account_type"],r["ticker"],r["side"],f"{r['quantity']:.4f}",f"{r['price']:.4f}"))
        self.div_tree.delete(*self.div_tree.get_children())
        for r in self.conn.execute("""
            SELECT account_type,ticker,currency,
            SUM(CASE WHEN operation_type='Dividend' THEN amount ELSE 0 END) gross,
            SUM(CASE WHEN operation_type='Withholding tax' THEN amount ELSE 0 END) tax
            FROM cash_operations WHERE operation_type IN ('Dividend','Withholding tax')
            GROUP BY account_type,ticker,currency
        """):
            self.div_tree.insert("","end",values=(r["account_type"],r["ticker"],f"{r['gross']:.2f}",f"{r['tax']:.2f}",f"{r['gross']+r['tax']:.2f}",r["currency"]))
        self.quote_tree.delete(*self.quote_tree.get_children())
        for r in self.conn.execute("SELECT * FROM quotes ORDER BY ticker"):
            self.quote_tree.insert("","end",values=(r["ticker"],r["provider_ticker"],f"{r['price']:.4f}",r["currency"],r["quote_time"]))


    def refresh_child_tabs(self):
        """Odświeża zakładki, które przechowują własne widoki danych."""
        for tab_name in ("Automatyzacja", "Centrum raportów", "Centrum alertów", "Asystent decyzji", "Symulator portfela", "Backtest", "Skaner rynku", "Fundamenty", "IKE", "System 2.5", "Profil", "Ustawienia"):
            tab = self.tabs.get(tab_name)
            if tab is None:
                continue
            refresh_method = getattr(tab, "refresh", None)
            if callable(refresh_method):
                try:
                    refresh_method()
                except Exception as exc:
                    log_exception(f"Odświeżanie zakładki {tab_name}", exc)

    def show_diagnostics(self):
        window = tk.Toplevel(self)
        window.title("Diagnostyka Inwestora 1.4.1")
        window.geometry("820x520")

        info = tk.Text(window, wrap="word")
        info.pack(fill="both", expand=True, padx=10, pady=10)

        try:
            self.conn.execute("SELECT 1").fetchone()
            database_status = "Połączenie z bazą: AKTYWNE"
        except Exception as exc:
            database_status = f"Połączenie z bazą: BŁĄD — {exc}"
            log_exception("Diagnostyka bazy", exc)

        info.insert(
            "end",
            "INWESTOR 1.4.1 — DIAGNOSTYKA\\n\\n"
            f"{database_status}\\n"
            f"Plik logu: {LOG_PATH}\\n\\n",
        )

        if LOG_PATH.exists():
            try:
                content = LOG_PATH.read_text(encoding="utf-8", errors="replace")
                tail = content[-15000:] if content else "Log jest pusty."
                info.insert("end", "OSTATNIE WPISY LOGU:\\n\\n" + tail)
            except Exception as exc:
                info.insert("end", f"Nie udało się odczytać logu: {exc}")
        else:
            info.insert("end", "Plik logu jeszcze nie został utworzony.")

        info.configure(state="disabled")

    def close(self):
        self.conn.close(); self.destroy()

def run_app():
    MainWindow().mainloop()
