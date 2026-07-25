import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox


from app.core.services.account_type import AccountType
from app.core.services.order_side import OrderSide
from app.core.services.order_status import (
    OrderStatus,
    is_active_order,
    is_finished_order,
)
from app.portfolio.cash import cash_summary


class OrdersCenterTab(ttk.Frame):
    """Centrum zarządzania zleceniami oczekującymi."""

    def __init__(self, parent, conn, on_orders_changed=None):
        super().__init__(parent, padding=10)

        self.conn = conn
        self.on_orders_changed = on_orders_changed

        self.active_count_var = tk.StringVar(value="0")
        self.reserved_total_var = tk.StringVar(value="0,00 PLN")

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        title_frame = ttk.Frame(self)
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        title_frame.columnconfigure(0, weight=1)

        ttk.Label(
            title_frame,
            text="Centrum Zleceń",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Button(
            title_frame,
            text="Odśwież",
            command=self.refresh,
        ).grid(row=0, column=1, sticky="e")

        summary_frame = ttk.Frame(self)
        summary_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        active_box = ttk.LabelFrame(
            summary_frame,
            text="Aktywne zlecenia",
            padding=10,
        )
        active_box.pack(side="left", fill="x", expand=True, padx=(0, 5))

        ttk.Label(
            active_box,
            textvariable=self.active_count_var,
            font=("Sans", 14, "bold"),
        ).pack(anchor="w")

        reserved_box = ttk.LabelFrame(
            summary_frame,
            text="Łączna rezerwacja",
            padding=10,
        )
        reserved_box.pack(side="left", fill="x", expand=True, padx=(5, 0))

        ttk.Label(
            reserved_box,
            textvariable=self.reserved_total_var,
            font=("Sans", 14, "bold"),
        ).pack(anchor="w")

        table_frame = ttk.Frame(self)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        columns = (
            "account",
            "account_type",
            "ticker",
            "side",
            "quantity",
            "limit_price",
            "reserved",
            "status",
            "note",
        )

        self.orders_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        headings = {
            "account": "Numer rachunku",
            "account_type": "Typ konta",
            "ticker": "Ticker",
            "side": "Typ",
            "quantity": "Ilość",
            "limit_price": "Cena limit",
            "reserved": "Rezerwacja",
            "status": "Status",
            "note": "Notatka",
        }

        widths = {
            "account": 120,
            "account_type": 90,
            "ticker": 90,
            "side": 70,
            "quantity": 90,
            "limit_price": 100,
            "reserved": 110,
            "status": 100,
            "note": 260,
        }

        for column in columns:
            self.orders_tree.heading(
                column,
                text=headings[column],
            )
            self.orders_tree.column(
                column,
                width=widths[column],
                anchor="center" if column != "note" else "w",
            )

        self.orders_tree.tag_configure(
            OrderStatus.ACTIVE,
            background="#d9f2d0",
            foreground="#174d17",
            font=("Sans", 10, "bold"),
        )
        self.orders_tree.tag_configure(
            OrderStatus.CANCELLED,
            background="#f8cccc",
            foreground="#8b1a1a",
            font=("Sans", 10, "bold"),
        )
        self.orders_tree.tag_configure(
            OrderStatus.EXECUTED,
            background="#c9e0f8",
            foreground="#124c80",
            font=("Sans", 10, "bold"),
        )

        self.orders_tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.orders_tree.yview,
        )
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.orders_tree.configure(
            yscrollcommand=scrollbar.set,
        )

        actions_frame = ttk.Frame(self)
        actions_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))

        ttk.Button(
            actions_frame,
            text="Dodaj zlecenie",
            command=self._open_add_dialog,
        ).pack(side="left")

        ttk.Button(
            actions_frame,
            text="Edytuj",
            command=self._open_edit_dialog,
        ).pack(side="left", padx=5)

        ttk.Button(
            actions_frame,
            text="Zrealizowano",
            command=self._execute_selected_order,
        ).pack(side="left", padx=5)

        ttk.Button(
            actions_frame,
            text="Anulowano",
            command=self._cancel_selected_order,
        ).pack(side="left", padx=5)

        ttk.Button(
            actions_frame,
            text="Usuń",
            command=self._delete_selected_order,
        ).pack(side="left", padx=5)

    def refresh(self):
        self.orders_tree.delete(
            *self.orders_tree.get_children()
        )

        rows = self.conn.execute(
            """
            SELECT
                id,
                account_number,
                account_type,
                ticker,
                side,
                quantity,
                limit_price,
                reserved_amount,
                status,
                note
            FROM pending_orders
            ORDER BY
                CASE WHEN status = ? THEN 0 ELSE 1 END,
                account_type,
                ticker,
                id DESC
            """,
            (OrderStatus.ACTIVE,),
        ).fetchall()

        active_count = 0
        reserved_total = 0.0

        for row in rows:
            status = str(row["status"] or "")

            if is_active_order(status):
                active_count += 1

                if str(row["side"] or "").upper() == OrderSide.BUY:
                    reserved_total += float(
                        row["reserved_amount"] or 0.0
                    )

            self.orders_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["account_number"],
                    row["account_type"],
                    row["ticker"] or "—",
                    row["side"],
                    self._format_number(row["quantity"]),
                    self._format_number(row["limit_price"]),
                    self._format_money(row["reserved_amount"]),
                    status,
                    row["note"],
                ),
                tags=(status,),
            )

        self.active_count_var.set(str(active_count))
        self.reserved_total_var.set(
            self._format_money(reserved_total)
        )

    @staticmethod
    def _format_number(value):
        number = float(value or 0.0)

        if number.is_integer():
            return str(int(number))

        return f"{number:.4f}".rstrip("0").rstrip(",")

    @staticmethod
    def _format_money(value):
        number = float(value or 0.0)

        return (
            f"{number:,.2f} PLN"
            .replace(",", " ")
            .replace(".", ",")
        )

    def _open_add_dialog(self):
        dialog = tk.Toplevel(self)
        dialog.title("Dodaj zlecenie")
        dialog.geometry("480x500")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        form = ttk.Frame(dialog, padding=20)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)

        account_number_var = tk.StringVar()
        account_type_var = tk.StringVar(value=AccountType.ORDINARY)
        ticker_var = tk.StringVar()
        side_var = tk.StringVar(value=OrderSide.BUY)
        quantity_var = tk.StringVar()
        limit_price_var = tk.StringVar()
        currency_var = tk.StringVar(value="PLN")
        note_var = tk.StringVar()

        accounts = self._load_account_numbers()

        fields = [
            ("Numer rachunku:", account_number_var),
            ("Typ konta:", account_type_var),
            ("Ticker:", ticker_var),
            ("Strona:", side_var),
            ("Ilość:", quantity_var),
            ("Cena limit:", limit_price_var),
            ("Waluta:", currency_var),
            ("Notatka:", note_var),
        ]

        for row_number, (label, variable) in enumerate(fields):
            ttk.Label(
                form,
                text=label,
            ).grid(
                row=row_number,
                column=0,
                sticky="w",
                padx=(0, 12),
                pady=7,
            )

            if label == "Numer rachunku:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=accounts,
                )
            elif label == "Typ konta:":
                widget = ttk.Entry(
                    form,
                    textvariable=variable,
                    state="readonly",
                )
            elif label == "Strona:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=(OrderSide.BUY, OrderSide.SELL),
                    state="readonly",
                )
            elif label == "Waluta:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=("PLN", "EUR", "USD"),
                    state="readonly",
                )
            else:
                widget = ttk.Entry(
                    form,
                    textvariable=variable,
                )

            widget.grid(
                row=row_number,
                column=1,
                sticky="ew",
                pady=7,
            )

            if label == "Ticker:":
                widget.focus_set()

        if accounts:
            account_number_var.set(accounts[0])
            self._set_account_type_for_number(
                account_number_var,
                account_type_var,
            )

        def on_account_changed(event=None):
            self._set_account_type_for_number(
                account_number_var,
                account_type_var,
            )
            update_preview()

        account_widget = form.grid_slaves(
            row=0,
            column=1,
        )[0]
        account_widget.bind(
            "<<ComboboxSelected>>",
            on_account_changed,
        )

        reserved_preview_var = tk.StringVar(
            value="Rezerwacja: 0,00 PLN"
        )
        cash_preview_var = tk.StringVar(
            value=(
                "Gotówka: —\n"
                "Istniejące rezerwacje: —\n"
                "Dostępne: —\n"
                "Po nowym zleceniu: —"
            )
        )

        ttk.Label(
            form,
            textvariable=reserved_preview_var,
            style="Muted.TLabel",
        ).grid(
            row=len(fields),
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 5),
        )
        ttk.Label(
            form,
            textvariable=cash_preview_var,
            justify="left",
        ).grid(
            row=len(fields) + 1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(5, 10),
        )

        def update_preview(*args):
            account_number = account_number_var.get().strip()

            summary = cash_summary(self.conn)

            account_cash = summary.by_account.get(
                account_number,
                0.0,
            )
            account_reserved = summary.reserved_by_account.get(
                account_number,
                0.0,
            )
            account_available = summary.available_by_account.get(
                account_number,
                0.0,
            )

            new_reservation = 0.0

            try:
                quantity = self._parse_number(
                    quantity_var.get()
                )
                limit_price = self._parse_number(
                    limit_price_var.get()
                )

                if side_var.get() == OrderSide.BUY:
                    new_reservation = quantity * limit_price
            except ValueError:
                new_reservation = 0.0

            remaining = account_available - new_reservation

            reserved_preview_var.set(
                "Rezerwacja nowego zlecenia: "
                + self._format_money(new_reservation)
            )

            cash_preview_var.set(
                "Gotówka na rachunku: "
                + self._format_money(account_cash)
                + "\nIstniejące rezerwacje: "
                + self._format_money(account_reserved)
                + "\nDostępne środki: "
                + self._format_money(account_available)
                + "\nPo nowym zleceniu: "
                + self._format_money(remaining)
            )

        quantity_var.trace_add("write", update_preview)
        limit_price_var.trace_add("write", update_preview)
        side_var.trace_add("write", update_preview)
        update_preview()

        buttons = ttk.Frame(form)
        buttons.grid(
            row=len(fields) + 2,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(20, 0),
        )

        ttk.Button(
            buttons,
            text="Anuluj",
            command=dialog.destroy,
        ).pack(side="right")

        ttk.Button(
            buttons,
            text="Zapisz",
            command=lambda: self._save_new_order(
                dialog=dialog,
                account_number=account_number_var.get(),
                account_type=account_type_var.get(),
                ticker=ticker_var.get(),
                side=side_var.get(),
                quantity_text=quantity_var.get(),
                limit_price_text=limit_price_var.get(),
                currency=currency_var.get(),
                note=note_var.get(),
            ),
        ).pack(side="right", padx=(0, 8))

    def _load_account_numbers(self):
        rows = self.conn.execute(
            """
            SELECT DISTINCT account_number
            FROM (
                SELECT account_number
                FROM cash_operations

                UNION

                SELECT account_number
                FROM pending_orders
            )
            WHERE account_number IS NOT NULL
              AND TRIM(account_number) <> ''
            ORDER BY account_number
            """
        ).fetchall()

        return [
            str(row[0])
            for row in rows
        ]

    def _set_account_type_for_number(
        self,
        account_number_var,
        account_type_var,
    ):
        account_number = account_number_var.get().strip()

        if not account_number:
            return

        row = self.conn.execute(
            """
            SELECT account_type
            FROM (
                SELECT account_type, account_number
                FROM cash_operations

                UNION ALL

                SELECT account_type, account_number
                FROM pending_orders
            )
            WHERE account_number = ?
              AND account_type IS NOT NULL
              AND TRIM(account_type) <> ''
            LIMIT 1
            """,
            (account_number,),
        ).fetchone()

        if row:
            account_type_var.set(
                str(row[0]).upper()
            )

    def _save_new_order(
        self,
        dialog,
        account_number,
        account_type,
        ticker,
        side,
        quantity_text,
        limit_price_text,
        currency,
        note,
    ):
        account_number = account_number.strip()
        account_type = account_type.strip().upper()
        ticker = ticker.strip().upper()
        side = side.strip().upper()
        currency = currency.strip().upper()
        note = note.strip()

        if not account_number:
            messagebox.showerror(
                "Brak rachunku",
                "Wpisz numer rachunku.",
                parent=dialog,
            )
            return

        if not ticker:
            messagebox.showerror(
                "Brak tickera",
                "Wpisz ticker spółki.",
                parent=dialog,
            )
            return

        try:
            quantity = self._parse_number(quantity_text)
            limit_price = self._parse_number(limit_price_text)
        except ValueError:
            messagebox.showerror(
                "Nieprawidłowe dane",
                "Ilość i cena muszą być liczbami.",
                parent=dialog,
            )
            return

        if quantity <= 0:
            messagebox.showerror(
                "Nieprawidłowa ilość",
                "Ilość musi być większa od zera.",
                parent=dialog,
            )
            return

        if limit_price <= 0:
            messagebox.showerror(
                "Nieprawidłowa cena",
                "Cena limit musi być większa od zera.",
                parent=dialog,
            )
            return

        reserved_amount = (
            quantity * limit_price
            if side == OrderSide.BUY
            else 0.0
        )
        if side == OrderSide.BUY and currency == "PLN":
            summary = cash_summary(self.conn)

            available_cash = summary.available_by_account.get(
                account_number,
                0.0,
            )

            if reserved_amount > available_cash:
                messagebox.showerror(
                    "Brak wystarczających środków",
                    (
                        "Wartość zlecenia przekracza dostępne "
                        "środki na wybranym rachunku.\n\n"
                        f"Dostępne: "
                        f"{self._format_money(available_cash)}\n"
                        f"Zlecenie: "
                        f"{self._format_money(reserved_amount)}\n"
                        f"Brakuje: "
                        f"{self._format_money(
                            reserved_amount - available_cash
                        )}"
                    ),
                    parent=dialog,
                )
                return
        try:
            self.conn.execute(
                """
                INSERT INTO pending_orders (
                    created_at,
                    account_number,
                    account_type,
                    ticker,
                    side,
                    quantity,
                    limit_price,
                    reserved_amount,
                    currency,
                    status,
                    source,
                    note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().isoformat(
                        timespec="seconds"
                    ),
                    account_number,
                    account_type,
                    ticker,
                    side,
                    quantity,
                    limit_price,
                    reserved_amount,
                    currency,
                    OrderStatus.ACTIVE,
                    "MANUAL",
                    note,
                ),
            )
            self.conn.commit()
        except Exception as exc:
            self.conn.rollback()

            messagebox.showerror(
                "Błąd zapisu",
                f"Nie udało się zapisać zlecenia:\n{exc}",
                parent=dialog,
            )
            return

        dialog.destroy()
        self.refresh()

        if callable(self.on_orders_changed):
            self.on_orders_changed()

        messagebox.showinfo(
            "Zapisano",
            (
                f"Dodano zlecenie {side} {ticker}.\n"
                f"Rezerwacja: "
                f"{self._format_money(reserved_amount)}"
            ),
            parent=self,
        )

    def _get_selected_order_id(self):
        """Zwraca identyfikator zaznaczonego zlecenia."""

        selection = self.orders_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Brak zaznaczenia",
                "Najpierw zaznacz zlecenie w tabeli.",
                parent=self,
            )
            return None

        try:
            return int(selection[0])
        except (TypeError, ValueError):
            messagebox.showerror(
                "Błąd zaznaczenia",
                "Nie udało się odczytać wybranego zlecenia.",
                parent=self,
            )
            return None

    def _execute_selected_order(self):
        """Oznacza zaznaczone aktywne zlecenie jako zrealizowane."""

        order_id = self._get_selected_order_id()

        if order_id is None:
            return

        row = self.conn.execute(
            """
            SELECT ticker, side, quantity, status
            FROM pending_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            messagebox.showerror(
                "Brak zlecenia",
                "Wybrane zlecenie nie istnieje.",
                parent=self,
            )
            self.refresh()
            return

        if not is_active_order(row["status"]):
            messagebox.showwarning(
                "Realizacja niemożliwa",
                "Można zrealizować tylko aktywne zlecenia.",
                parent=self,
            )
            return

        ticker = str(row["ticker"] or "")
        side = str(row["side"] or "")
        quantity = float(row["quantity"] or 0.0)

        confirmed = messagebox.askyesno(
            "Oznaczyć jako zrealizowane?",
            (
                f"Czy oznaczyć zlecenie jako zrealizowane?\n\n"
                f"{side} {ticker}\n"
                f"Ilość: {self._format_number(quantity)}\n\n"
                f"Zablokowane środki zostaną zwolnione."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            cursor = self.conn.execute(
                """
                UPDATE pending_orders
                SET status = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    OrderStatus.EXECUTED,
                    order_id,
                    OrderStatus.ACTIVE,
                ),
            )

            if cursor.rowcount != 1:
                self.conn.rollback()

                messagebox.showwarning(
                    "Nie zrealizowano",
                    (
                        "Zlecenie nie istnieje albo nie jest "
                        "już aktywne."
                    ),
                    parent=self,
                )
                self.refresh()
                return

            self.conn.commit()

        except Exception as exc:
            self.conn.rollback()

            messagebox.showerror(
                "Błąd realizacji",
                f"Nie udało się oznaczyć zlecenia jako zrealizowane:\n{exc}",
                parent=self,
            )
            return

        self.refresh()

        if callable(self.on_orders_changed):
            self.on_orders_changed()

        messagebox.showinfo(
            "Zrealizowano",
            f"Zlecenie {side} {ticker} oznaczono jako zrealizowane.",
            parent=self,
        )

    def _cancel_selected_order(self):
        """Anuluje zaznaczone aktywne zlecenie."""

        order_id = self._get_selected_order_id()

        if order_id is None:
            return

        row = self.conn.execute(
            """
            SELECT ticker, side, quantity, status
            FROM pending_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            messagebox.showerror(
                "Brak zlecenia",
                "Wybrane zlecenie nie istnieje.",
                parent=self,
            )
            self.refresh()
            return

        if not is_active_order(row["status"]):
            messagebox.showwarning(
                "Anulowanie niemożliwe",
                "Można anulować tylko aktywne zlecenia.",
                parent=self,
            )
            return

        ticker = str(row["ticker"] or "")
        side = str(row["side"] or "")
        quantity = float(row["quantity"] or 0.0)

        confirmed = messagebox.askyesno(
            "Anulować zlecenie?",
            (
                f"Czy na pewno anulować zlecenie?\n\n"
                f"{side} {ticker}\n"
                f"Ilość: {self._format_number(quantity)}\n\n"
                f"Zablokowane środki zostaną zwolnione."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            cursor = self.conn.execute(
                """
                UPDATE pending_orders
                SET status = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    OrderStatus.CANCELLED,
                    order_id,
                    OrderStatus.ACTIVE,
                ),
            )

            if cursor.rowcount != 1:
                self.conn.rollback()

                messagebox.showwarning(
                    "Nie anulowano",
                    (
                        "Zlecenie nie istnieje albo nie jest "
                        "już aktywne."
                    ),
                    parent=self,
                )
                self.refresh()
                return

            self.conn.commit()

        except Exception as exc:
            self.conn.rollback()

            messagebox.showerror(
                "Błąd anulowania",
                f"Nie udało się anulować zlecenia:\n{exc}",
                parent=self,
            )
            return

        self.refresh()

        if callable(self.on_orders_changed):
            self.on_orders_changed()

        messagebox.showinfo(
            "Anulowano",
            f"Zlecenie {side} {ticker} zostało anulowane.",
            parent=self,
        )

    def _delete_selected_order(self):
        """Usuwa zakończone albo anulowane zlecenie."""

        order_id = self._get_selected_order_id()

        if order_id is None:
            return

        row = self.conn.execute(
            """
            SELECT ticker, side, quantity, status
            FROM pending_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            messagebox.showerror(
                "Brak zlecenia",
                "Wybrane zlecenie nie istnieje.",
                parent=self,
            )
            self.refresh()
            return

        status = str(row["status"] or "").upper()

        if is_active_order(status):
            messagebox.showwarning(
                "Usunięcie niemożliwe",
                (
                    "Nie można usunąć aktywnego zlecenia.\n"
                    "Najpierw oznacz je jako anulowane "
                    "albo zrealizowane."
                ),
                parent=self,
            )
            return

        if not is_finished_order(status):
            messagebox.showwarning(
                "Usunięcie niemożliwe",
                (
                    "Można usuwać tylko zlecenia "
                    "zrealizowane albo anulowane."
                ),
                parent=self,
            )
            return

        ticker = str(row["ticker"] or "")
        side = str(row["side"] or "")
        quantity = float(row["quantity"] or 0.0)

        confirmed = messagebox.askyesno(
            "Usunąć zlecenie?",
            (
                "Czy na pewno trwale usunąć zlecenie?\n\n"
                f"{side} {ticker}\n"
                f"Ilość: {self._format_number(quantity)}\n"
                f"Status: {status}\n\n"
                "Tej operacji nie można cofnąć."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            cursor = self.conn.execute(
                """
                DELETE FROM pending_orders
                WHERE id = ?
                  AND status IN (?, ?)
                """,
                (
                    order_id,
                    OrderStatus.EXECUTED,
                    OrderStatus.CANCELLED,
                ),
            )

            if cursor.rowcount != 1:
                self.conn.rollback()

                messagebox.showwarning(
                    "Nie usunięto",
                    (
                        "Zlecenie nie istnieje albo jego "
                        "status uległ zmianie."
                    ),
                    parent=self,
                )
                self.refresh()
                return

            self.conn.commit()

        except Exception as exc:
            self.conn.rollback()

            messagebox.showerror(
                "Błąd usuwania",
                f"Nie udało się usunąć zlecenia:\n{exc}",
                parent=self,
            )
            return

        self.refresh()

        if callable(self.on_orders_changed):
            self.on_orders_changed()

        messagebox.showinfo(
            "Usunięto",
            f"Zlecenie {side} {ticker} zostało usunięte.",
            parent=self,
        )

    def _open_edit_dialog(self):
        """Otwiera formularz edycji aktywnego zlecenia."""

        order_id = self._get_selected_order_id()

        if order_id is None:
            return

        row = self.conn.execute(
            """
            SELECT
                id,
                account_number,
                account_type,
                ticker,
                side,
                quantity,
                limit_price,
                reserved_amount,
                currency,
                status,
                note
            FROM pending_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            messagebox.showerror(
                "Brak zlecenia",
                "Wybrane zlecenie nie istnieje.",
                parent=self,
            )
            self.refresh()
            return

        if not is_active_order(row["status"]):
            messagebox.showwarning(
                "Edycja niemożliwa",
                "Można edytować tylko aktywne zlecenia.",
                parent=self,
            )
            return

        dialog = tk.Toplevel(self)
        dialog.title("Edytuj zlecenie")
        dialog.geometry("480x520")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        form = ttk.Frame(dialog, padding=20)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)

        account_number_var = tk.StringVar(
            value=str(row["account_number"] or "")
        )
        account_type_var = tk.StringVar(
            value=str(row["account_type"] or AccountType.ORDINARY)
        )
        ticker_var = tk.StringVar(
            value=str(row["ticker"] or "")
        )
        side_var = tk.StringVar(
            value=str(row["side"] or OrderSide.BUY).upper()
        )
        quantity_var = tk.StringVar(
            value=self._format_number(row["quantity"])
        )
        limit_price_var = tk.StringVar(
            value=self._format_number(row["limit_price"])
        )
        currency_var = tk.StringVar(
            value=str(row["currency"] or "PLN").upper()
        )
        note_var = tk.StringVar(
            value=str(row["note"] or "")
        )

        old_account_number = str(
            row["account_number"] or ""
        )
        old_reserved_amount = float(
            row["reserved_amount"] or 0.0
        )

        accounts = self._load_account_numbers()

        if account_number_var.get() not in accounts:
            accounts.append(account_number_var.get())
            accounts.sort()

        fields = [
            ("Numer rachunku:", account_number_var),
            ("Typ konta:", account_type_var),
            ("Ticker:", ticker_var),
            ("Strona:", side_var),
            ("Ilość:", quantity_var),
            ("Cena limit:", limit_price_var),
            ("Waluta:", currency_var),
            ("Notatka:", note_var),
        ]

        account_widget = None

        for row_number, (label, variable) in enumerate(fields):
            ttk.Label(
                form,
                text=label,
            ).grid(
                row=row_number,
                column=0,
                sticky="w",
                padx=(0, 12),
                pady=7,
            )

            if label == "Numer rachunku:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=accounts,
                )
                account_widget = widget
            elif label == "Typ konta:":
                widget = ttk.Entry(
                    form,
                    textvariable=variable,
                    state="readonly",
                )
            elif label == "Strona:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=(OrderSide.BUY, OrderSide.SELL),
                    state="readonly",
                )
            elif label == "Waluta:":
                widget = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=("PLN", "EUR", "USD"),
                    state="readonly",
                )
            else:
                widget = ttk.Entry(
                    form,
                    textvariable=variable,
                )

            widget.grid(
                row=row_number,
                column=1,
                sticky="ew",
                pady=7,
            )

        reserved_preview_var = tk.StringVar()
        cash_preview_var = tk.StringVar()

        ttk.Label(
            form,
            textvariable=reserved_preview_var,
            style="Muted.TLabel",
        ).grid(
            row=len(fields),
            column=0,
            columnspan=2,
            sticky="w",
            pady=(12, 5),
        )

        ttk.Label(
            form,
            textvariable=cash_preview_var,
            justify="left",
        ).grid(
            row=len(fields) + 1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(5, 10),
        )

        def update_preview(*_args):
            account_number = account_number_var.get().strip()
            summary = cash_summary(self.conn)

            account_cash = summary.by_account.get(
                account_number,
                0.0,
            )
            account_reserved = summary.reserved_by_account.get(
                account_number,
                0.0,
            )
            account_available = summary.available_by_account.get(
                account_number,
                0.0,
            )

            reusable_reservation = (
                old_reserved_amount
                if account_number == old_account_number
                else 0.0
            )

            available_for_edit = (
                account_available + reusable_reservation
            )

            new_reservation = 0.0

            try:
                quantity = self._parse_number(
                    quantity_var.get()
                )
                limit_price = self._parse_number(
                    limit_price_var.get()
                )

                if (
                    side_var.get().upper() == OrderSide.BUY
                    and currency_var.get().upper() == "PLN"
                ):
                    new_reservation = quantity * limit_price
            except ValueError:
                new_reservation = 0.0

            remaining = available_for_edit - new_reservation

            reserved_preview_var.set(
                "Nowa rezerwacja: "
                + self._format_money(new_reservation)
            )

            cash_preview_var.set(
                "Gotówka na rachunku: "
                + self._format_money(account_cash)
                + "\nPozostałe rezerwacje: "
                + self._format_money(
                    max(
                        0.0,
                        account_reserved - reusable_reservation,
                    )
                )
                + "\nDostępne do edycji: "
                + self._format_money(available_for_edit)
                + "\nPo zapisaniu zmian: "
                + self._format_money(remaining)
            )

        def on_account_changed(_event=None):
            self._set_account_type_for_number(
                account_number_var,
                account_type_var,
            )
            update_preview()

        if account_widget is not None:
            account_widget.bind(
                "<<ComboboxSelected>>",
                on_account_changed,
            )

        quantity_var.trace_add("write", update_preview)
        limit_price_var.trace_add("write", update_preview)
        side_var.trace_add("write", update_preview)
        currency_var.trace_add("write", update_preview)

        update_preview()

        buttons = ttk.Frame(form)
        buttons.grid(
            row=len(fields) + 2,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(20, 0),
        )

        ttk.Button(
            buttons,
            text="Anuluj",
            command=dialog.destroy,
        ).pack(side="right")

        ttk.Button(
            buttons,
            text="Zapisz zmiany",
            command=lambda: self._save_edited_order(
                dialog=dialog,
                order_id=order_id,
                old_account_number=old_account_number,
                old_reserved_amount=old_reserved_amount,
                account_number=account_number_var.get(),
                account_type=account_type_var.get(),
                ticker=ticker_var.get(),
                side=side_var.get(),
                quantity_text=quantity_var.get(),
                limit_price_text=limit_price_var.get(),
                currency=currency_var.get(),
                note=note_var.get(),
            ),
        ).pack(side="right", padx=(0, 8))

    def _save_edited_order(
        self,
        dialog,
        order_id,
        old_account_number,
        old_reserved_amount,
        account_number,
        account_type,
        ticker,
        side,
        quantity_text,
        limit_price_text,
        currency,
        note,
    ):
        """Sprawdza i zapisuje zmiany aktywnego zlecenia."""

        account_number = account_number.strip()
        account_type = account_type.strip().upper()
        ticker = ticker.strip().upper()
        side = side.strip().upper()
        currency = currency.strip().upper()
        note = note.strip()

        if not account_number:
            messagebox.showerror(
                "Brak rachunku",
                "Wpisz numer rachunku.",
                parent=dialog,
            )
            return

        if not ticker:
            messagebox.showerror(
                "Brak tickera",
                "Wpisz ticker spółki.",
                parent=dialog,
            )
            return

        try:
            quantity = self._parse_number(quantity_text)
            limit_price = self._parse_number(limit_price_text)
        except ValueError:
            messagebox.showerror(
                "Nieprawidłowe dane",
                "Ilość i cena muszą być liczbami.",
                parent=dialog,
            )
            return

        if quantity <= 0:
            messagebox.showerror(
                "Nieprawidłowa ilość",
                "Ilość musi być większa od zera.",
                parent=dialog,
            )
            return

        if limit_price <= 0:
            messagebox.showerror(
                "Nieprawidłowa cena",
                "Cena limit musi być większa od zera.",
                parent=dialog,
            )
            return

        reserved_amount = (
            quantity * limit_price
            if side == OrderSide.BUY
            else 0.0
        )

        if side == OrderSide.BUY and currency == "PLN":
            summary = cash_summary(self.conn)

            available_cash = summary.available_by_account.get(
                account_number,
                0.0,
            )

            if account_number == old_account_number:
                available_cash += old_reserved_amount

            if reserved_amount > available_cash:
                missing = reserved_amount - available_cash

                messagebox.showerror(
                    "Brak wystarczających środków",
                    (
                        "Wartość zlecenia przekracza dostępne "
                        "środki na wybranym rachunku.\n\n"
                        f"Dostępne do edycji: "
                        f"{self._format_money(available_cash)}\n"
                        f"Nowe zlecenie: "
                        f"{self._format_money(reserved_amount)}\n"
                        f"Brakuje: "
                        f"{self._format_money(missing)}"
                    ),
                    parent=dialog,
                )
                return

        try:
            cursor = self.conn.execute(
                """
                UPDATE pending_orders
                SET
                    account_number = ?,
                    account_type = ?,
                    ticker = ?,
                    side = ?,
                    quantity = ?,
                    limit_price = ?,
                    reserved_amount = ?,
                    currency = ?,
                    note = ?
                WHERE id = ?
                  AND status = ?
                """,
                (
                    account_number,
                    account_type,
                    ticker,
                    side,
                    quantity,
                    limit_price,
                    reserved_amount,
                    currency,
                    note,
                    order_id,
                    OrderStatus.ACTIVE,
                ),
            )

            if cursor.rowcount != 1:
                self.conn.rollback()

                messagebox.showwarning(
                    "Nie zapisano",
                    (
                        "Zlecenie nie istnieje albo nie jest "
                        "już aktywne."
                    ),
                    parent=dialog,
                )
                self.refresh()
                return

            self.conn.commit()

        except Exception as exc:
            self.conn.rollback()

            messagebox.showerror(
                "Błąd zapisu",
                f"Nie udało się zapisać zmian:\n{exc}",
                parent=dialog,
            )
            return

        dialog.destroy()
        self.refresh()

        if callable(self.on_orders_changed):
            self.on_orders_changed()

        messagebox.showinfo(
            "Zapisano",
            (
                f"Zaktualizowano zlecenie {side} {ticker}.\n"
                f"Rezerwacja: "
                f"{self._format_money(reserved_amount)}"
            ),
            parent=self,
        )

    @staticmethod
    def _parse_number(value):
        cleaned = str(value).strip()
        cleaned = cleaned.replace(" ", "")
        cleaned = cleaned.replace(",", ".")

        if not cleaned:
            raise ValueError("Brak wartości")

        return float(cleaned)

    @staticmethod
    def _not_implemented():
        # Obsługę przycisków dodamy w następnym etapie.
        return
