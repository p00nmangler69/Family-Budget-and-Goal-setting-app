import json
import math
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Tuple

import tkinter as tk
from tkinter import ttk, messagebox


data_file = "data.json"


@dataclass
class Account:
    name: str
    category: str
    balance: float
    growth_rate: float = 0.08


@dataclass
class Goal:
    name: str
    target: float = 0.0
    account_names: List[str] = field(default_factory=list)


@dataclass
class FreeItem:
    description: str
    value: float
    category: str = "Other"


@dataclass
class Debt:
    name: str
    balance: float
    rate: float = 0.0


@dataclass
class BudgetItem:
    category: str
    amount: float


class DataManager:
    def __init__(self, path: str):
        self.path = path
        self.accounts: Dict[str, Account] = {}
        self.goals: Dict[str, Goal] = {}
        self.free_items: List[FreeItem] = []
        self.debts: Dict[str, Debt] = {}
        self.budget: Dict[str, BudgetItem] = {}
        self.load()

    def load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, TypeError) as exc:
            print(f"Warning: Could not read data file: {exc}")
            return
        self.accounts = {
            name: Account(**acct) for name, acct in data.get("accounts", {}).items()
        }
        self.goals = {name: Goal(**goal) for name, goal in data.get("goals", {}).items()}
        self.free_items = [
            FreeItem(**item)
            for item in data.get("free_items", [])
            if isinstance(item, dict)
        ]
        self.debts = {name: Debt(**debt) for name, debt in data.get("debts", {}).items()}
        self.budget = {
            name: BudgetItem(**entry) for name, entry in data.get("budget", {}).items()
        }

    def save(self) -> None:
        payload = {
            "accounts": {name: acct.__dict__ for name, acct in self.accounts.items()},
            "goals": {name: goal.__dict__ for name, goal in self.goals.items()},
            "free_items": [item.__dict__ for item in self.free_items],
            "debts": {name: debt.__dict__ for name, debt in self.debts.items()},
            "budget": {name: item.__dict__ for name, item in self.budget.items()},
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def add_account(self, account: Account) -> None:
        self.accounts[account.name] = account
        self.save()

    def remove_account(self, name: str) -> None:
        if name in self.accounts:
            del self.accounts[name]
            for goal in self.goals.values():
                if name in goal.account_names:
                    goal.account_names = [acct for acct in goal.account_names if acct != name]
            self.save()

    def add_goal(self, goal: Goal) -> None:
        self.goals[goal.name] = goal
        self.save()

    def remove_goal(self, name: str) -> None:
        if name in self.goals:
            del self.goals[name]
            self.save()

    def add_free_item(self, item: FreeItem) -> None:
        self.free_items.append(item)
        self.save()

    def remove_free_item(self, index: int) -> None:
        if 0 <= index < len(self.free_items):
            self.free_items.pop(index)
            self.save()

    def add_debt(self, debt: Debt) -> None:
        self.debts[debt.name] = debt
        self.save()

    def remove_debt(self, name: str) -> None:
        if name in self.debts:
            del self.debts[name]
            self.save()

    def add_budget_item(self, item: BudgetItem) -> None:
        self.budget[item.category] = item
        self.save()

    def remove_budget_item(self, category: str) -> None:
        if category in self.budget:
            del self.budget[category]
            self.save()

    def calculate_goal_total(self, goal: Goal) -> float:
        return sum(
            self.accounts[name].balance
            for name in goal.account_names
            if name in self.accounts
        )

    def total_balance(self) -> float:
        return sum(acct.balance for acct in self.accounts.values())

    def total_debt(self) -> float:
        return sum(debt.balance for debt in self.debts.values())

    def net_worth(self) -> float:
        return self.total_balance() - self.total_debt()

    def free_item_total(self) -> float:
        return sum(item.value for item in self.free_items)


def compound_growth(
    principal: float, monthly_contrib: float, annual_rate: float, years: int
) -> float:
    monthly_rate = annual_rate / 12
    months = years * 12
    future_value = principal * ((1 + monthly_rate) ** months)
    if monthly_contrib:
        future_value += monthly_contrib * (((1 + monthly_rate) ** months - 1) / monthly_rate)
    return future_value


class FinanceApp(tk.Tk):
    def __init__(self, data_manager: DataManager):
        super().__init__()
        self.title("Family Finance Dashboard")
        self.geometry("1100x780")
        self.resizable(True, True)
        self.data_manager = data_manager
        self._build_ui()

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.configure("TButton", padding=6)
        style.configure("TLabel", padding=4)
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure(
            "Goal.Horizontal.TProgressbar",
            troughcolor="#e6f4ea",
            bordercolor="#e6f4ea",
            background="#2e8b57",
            lightcolor="#2e8b57",
            darkcolor="#2e8b57",
        )
        style.configure(
            "Debt.Horizontal.TProgressbar",
            troughcolor="#ffecec",
            bordercolor="#ffecec",
            background="#c0392b",
            lightcolor="#c0392b",
            darkcolor="#c0392b",
        )

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self._build_dashboard_tab(notebook)
        self._build_accounts_tab(notebook)
        self._build_debt_tab(notebook)
        self._build_budget_tab(notebook)
        self._build_compound_tab(notebook)
        self._build_free_items_tab(notebook)

    def _scrollable(self, master: tk.Widget) -> Tuple[ttk.Frame, ttk.Frame]:
        container = ttk.Frame(master)
        canvas = tk.Canvas(container, borderwidth=0, highlightthickness=0)
        vsb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        frame = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=frame, anchor="nw")

        def _on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        frame.bind("<Configure>", _on_frame_configure)
        return container, frame

    def _build_dashboard_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Dashboard")

        top = ttk.Frame(frame)
        top.pack(fill=tk.X, padx=10, pady=10)

        self.net_worth_label = ttk.Label(top, text="Net worth: $0", style="Header.TLabel")
        self.net_worth_label.pack(side=tk.LEFT, padx=(0, 20))
        self.asset_label = ttk.Label(top, text="Assets: $0")
        self.asset_label.pack(side=tk.LEFT, padx=10)
        self.debt_label = ttk.Label(top, text="Debt: $0")
        self.debt_label.pack(side=tk.LEFT, padx=10)
        self.free_total_dash = ttk.Label(top, text="Free finds: $0")
        self.free_total_dash.pack(side=tk.LEFT, padx=10)

        goals_box = ttk.LabelFrame(frame, text="Goals at a glance")
        goals_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.goal_progress_container = ttk.Frame(goals_box)
        self.goal_progress_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        debt_box = ttk.LabelFrame(frame, text="Debts snapshot")
        debt_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.debt_snapshot_container = ttk.Frame(debt_box)
        self.debt_snapshot_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self._refresh_dashboard()

    def _build_accounts_tab(self, notebook: ttk.Notebook) -> None:
        scroll, frame = self._scrollable(notebook)
        notebook.add(scroll, text="Accounts & Goals")
        form = ttk.LabelFrame(frame, text="Create/Update Account")
        form.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        form.columnconfigure(2, weight=1)

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Type").grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Balance ($)").grid(row=0, column=2, sticky="w")

        self.account_name = ttk.Entry(form)
        self.account_type = ttk.Combobox(
            form,
            values=["FHSA", "RRSP", "TFSA", "Savings", "Chequing", "Investment", "Other"],
            state="readonly",
        )
        self.account_balance = ttk.Entry(form)

        self.account_name.grid(row=1, column=0, padx=5, pady=3, sticky="ew")
        self.account_type.grid(row=1, column=1, padx=5, pady=3, sticky="ew")
        self.account_balance.grid(row=1, column=2, padx=5, pady=3, sticky="ew")

        ttk.Button(form, text="Add/Update", command=self.add_account).grid(row=1, column=3, padx=10, pady=3)
        ttk.Button(form, text="Delete Selected", command=self.delete_account).grid(row=1, column=4, padx=5, pady=3)

        self.account_tree = ttk.Treeview(
            frame, columns=("name", "type", "balance"), show="headings", height=8
        )
        for col, heading, width in (
            ("name", "Account", 200),
            ("type", "Type", 160),
            ("balance", "Balance ($)", 140),
        ):
            self.account_tree.heading(col, text=heading)
            self.account_tree.column(col, width=width, anchor="w")
        self.account_tree.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)

        goal_form = ttk.LabelFrame(frame, text="Goals")
        goal_form.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        goal_form.columnconfigure(0, weight=1)
        goal_form.columnconfigure(1, weight=1)
        goal_form.columnconfigure(2, weight=1)

        ttk.Label(goal_form, text="Goal Name").grid(row=0, column=0, sticky="w")
        ttk.Label(goal_form, text="Target ($)").grid(row=0, column=1, sticky="w")
        ttk.Label(goal_form, text="Link Accounts").grid(row=0, column=2, sticky="w")

        self.goal_name = ttk.Entry(goal_form)
        self.goal_target = ttk.Entry(goal_form)
        self.goal_accounts = tk.Listbox(goal_form, selectmode=tk.MULTIPLE, height=5, exportselection=False)

        self.goal_name.grid(row=1, column=0, padx=5, pady=3, sticky="ew")
        self.goal_target.grid(row=1, column=1, padx=5, pady=3, sticky="ew")
        self.goal_accounts.grid(row=1, column=2, padx=5, pady=3, sticky="ew")

        ttk.Button(goal_form, text="Save Goal", command=self.add_goal).grid(row=1, column=3, padx=10, pady=3)
        ttk.Button(goal_form, text="Delete Selected", command=self.delete_goal).grid(row=1, column=4, padx=5, pady=3)

        self.goal_tree = ttk.Treeview(
            frame, columns=("name", "target", "balance", "progress"), show="headings", height=8
        )
        for col, heading, width in (
            ("name", "Goal", 200),
            ("target", "Target ($)", 140),
            ("balance", "Linked Balance ($)", 160),
            ("progress", "Progress", 200),
        ):
            self.goal_tree.heading(col, text=heading)
            self.goal_tree.column(col, width=width, anchor="w")
        self.goal_tree.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self._refresh_accounts()
        self._refresh_goals()

    def _build_debt_tab(self, notebook: ttk.Notebook) -> None:
        scroll, frame = self._scrollable(notebook)
        notebook.add(scroll, text="Debt")

        form = ttk.LabelFrame(frame, text="Add Debt")
        form.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Balance ($)").grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Rate (%)").grid(row=0, column=2, sticky="w")

        self.debt_name = ttk.Entry(form)
        self.debt_balance = ttk.Entry(form)
        self.debt_rate = ttk.Entry(form)

        self.debt_name.grid(row=1, column=0, padx=5, pady=3, sticky="ew")
        self.debt_balance.grid(row=1, column=1, padx=5, pady=3, sticky="ew")
        self.debt_rate.grid(row=1, column=2, padx=5, pady=3, sticky="ew")

        ttk.Button(form, text="Add/Update", command=self.add_debt).grid(row=1, column=3, padx=10, pady=3)
        ttk.Button(form, text="Delete Selected", command=self.delete_debt).grid(row=1, column=4, padx=5, pady=3)

        self.debt_tree = ttk.Treeview(
            frame, columns=("name", "balance", "rate"), show="headings", height=10
        )
        for col, heading, width in (
            ("name", "Debt", 240),
            ("balance", "Balance ($)", 140),
            ("rate", "Rate (%)", 100),
        ):
            self.debt_tree.heading(col, text=heading)
            self.debt_tree.column(col, width=width, anchor="w")
        self.debt_tree.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)

        self.debt_total_label = ttk.Label(frame, text="Total debt: $0.00", font=("Segoe UI", 11, "bold"))
        self.debt_total_label.grid(row=2, column=0, sticky="w", padx=10, pady=(0, 10))

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self._refresh_debts()

    def _build_budget_tab(self, notebook: ttk.Notebook) -> None:
        scroll, frame = self._scrollable(notebook)
        notebook.add(scroll, text="Budget")

        form = ttk.LabelFrame(frame, text="Monthly Budget")
        form.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 5))

        ttk.Label(form, text="Category").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Amount ($)").grid(row=0, column=1, sticky="w")

        default_categories = [
            "Rent/Mortgage",
            "Utilities",
            "Internet",
            "Phones",
            "Groceries",
            "Transportation",
            "Insurance",
            "Subscriptions",
            "Childcare",
            "Fun Money",
            "Other",
        ]
        self.budget_category = ttk.Combobox(form, values=default_categories, state="readonly")
        self.budget_amount = ttk.Entry(form)
        self.budget_category.grid(row=1, column=0, padx=5, pady=3, sticky="ew")
        self.budget_amount.grid(row=1, column=1, padx=5, pady=3, sticky="ew")

        ttk.Button(form, text="Add/Update", command=self.add_budget_item).grid(row=1, column=2, padx=10, pady=3)
        ttk.Button(form, text="Delete Selected", command=self.delete_budget_item).grid(row=1, column=3, padx=5, pady=3)

        self.budget_tree = ttk.Treeview(frame, columns=("category", "amount"), show="headings", height=10)
        self.budget_tree.heading("category", text="Category")
        self.budget_tree.heading("amount", text="Monthly Amount ($)")
        self.budget_tree.column("category", width=240, anchor="w")
        self.budget_tree.column("amount", width=160, anchor="w")
        self.budget_tree.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)

        self.budget_total_label = ttk.Label(frame, text="Total budget: $0.00", font=("Segoe UI", 11, "bold"))
        self.budget_total_label.grid(row=2, column=0, sticky="w", padx=10, pady=(0, 10))

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self._refresh_budget()

    def _build_compound_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Compound Growth")

        ttk.Label(frame, text="Compound to Age 65 (2065)", style="Header.TLabel").pack(
            anchor="w", padx=10, pady=(10, 0)
        )
        ttk.Label(frame, text="Starting Balance").pack(anchor="w", padx=10)
        self.principal_entry = ttk.Entry(frame, width=25)
        self.principal_entry.pack(anchor="w", padx=10, pady=2)

        ttk.Label(frame, text="Monthly Contribution").pack(anchor="w", padx=10)
        self.contribution_entry = ttk.Entry(frame, width=25)
        self.contribution_entry.pack(anchor="w", padx=10, pady=2)

        calc_btn = ttk.Button(frame, text="Calculate @ 8%", command=self.calculate_compound)
        calc_btn.pack(anchor="w", padx=10, pady=6)

        self.compound_result = ttk.Label(frame, text="", font=("Segoe UI", 12, "bold"))
        self.compound_result.pack(anchor="w", padx=10, pady=4)

        self.current_total_label = ttk.Label(frame, text="")
        self.current_total_label.pack(anchor="w", padx=10, pady=2)
        self._update_principal_hint()

    def _build_free_items_tab(self, notebook: ttk.Notebook) -> None:
        scroll, frame = self._scrollable(notebook)
        notebook.add(scroll, text="Free Finds")

        ttk.Label(frame, text="Track Free Items", style="Header.TLabel").grid(
            row=0, column=0, sticky="w", padx=10, pady=(10, 0)
        )
        ttk.Label(frame, text="Description").grid(row=1, column=0, sticky="w", padx=10)
        ttk.Label(frame, text="Estimated Value ($)").grid(row=1, column=1, sticky="w", padx=10)
        ttk.Label(frame, text="Category").grid(row=1, column=2, sticky="w", padx=10)

        categories = ["Furniture", "Food", "Clothes", "Toys", "Entertainment", "Other"]
        self.free_desc = ttk.Entry(frame, width=30)
        self.free_value = ttk.Entry(frame, width=15)
        self.free_category = ttk.Combobox(frame, values=categories, state="readonly", width=18)
        self.free_desc.grid(row=2, column=0, padx=10, pady=2, sticky="w")
        self.free_value.grid(row=2, column=1, padx=10, pady=2, sticky="w")
        self.free_category.grid(row=2, column=2, padx=10, pady=2, sticky="w")

        add_btn = ttk.Button(frame, text="Add Free Item", command=self.add_free_item)
        add_btn.grid(row=2, column=3, padx=10, pady=2, sticky="w")
        del_btn = ttk.Button(frame, text="Delete Selected", command=self.delete_free_item)
        del_btn.grid(row=2, column=4, padx=5, pady=2, sticky="w")

        self.free_tree = ttk.Treeview(
            frame, columns=("item", "value", "category"), show="headings", height=10
        )
        self.free_tree.heading("item", text="Item")
        self.free_tree.heading("value", text="Value ($)")
        self.free_tree.heading("category", text="Category")
        self.free_tree.column("item", width=240)
        self.free_tree.column("value", width=120)
        self.free_tree.column("category", width=140)
        self.free_tree.grid(row=3, column=0, columnspan=5, sticky="nsew", padx=10, pady=10)

        self.free_total_label = ttk.Label(frame, text="Total saved: $0.00", font=("Segoe UI", 11, "bold"))
        self.free_total_label.grid(row=4, column=0, sticky="w", padx=10, pady=(0, 10))

        self.free_chart = tk.Canvas(
            frame, width=320, height=320, bg="white", highlightthickness=1, highlightbackground="#ddd"
        )
        self.free_chart.grid(row=5, column=0, columnspan=2, padx=10, pady=10, sticky="w")

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self._refresh_free_items()

    def add_account(self) -> None:
        name = self.account_name.get().strip()
        category = self.account_type.get().strip() or "Other"
        balance_text = self.account_balance.get().strip()
        if not name or not balance_text:
            messagebox.showwarning("Missing info", "Please provide a name and balance for the account.")
            return
        try:
            balance = float(balance_text)
        except ValueError:
            messagebox.showerror("Invalid balance", "Balance must be a number.")
            return
        account = Account(name=name, category=category, balance=balance)
        self.data_manager.add_account(account)
        self._refresh_accounts()
        self._refresh_dashboard()
        self._update_principal_hint()
        self.account_name.delete(0, tk.END)
        self.account_balance.delete(0, tk.END)

    def add_goal(self) -> None:
        name = self.goal_name.get().strip()
        target_text = self.goal_target.get().strip()
        selection = [self.goal_accounts.get(i) for i in self.goal_accounts.curselection()]
        if not name:
            messagebox.showwarning("Missing info", "Please give the goal a name.")
            return
        target = 0.0
        if target_text:
            try:
                target = float(target_text)
            except ValueError:
                messagebox.showerror("Invalid target", "Target must be a number.")
                return
        goal = Goal(name=name, target=target, account_names=selection)
        self.data_manager.add_goal(goal)
        self._refresh_goals()
        self._refresh_dashboard()
        self.goal_name.delete(0, tk.END)
        self.goal_target.delete(0, tk.END)

    def add_free_item(self) -> None:
        desc = self.free_desc.get().strip()
        value_text = self.free_value.get().strip()
        category = self.free_category.get().strip() or "Other"
        if not desc or not value_text:
            messagebox.showwarning("Missing info", "Enter a description and value.")
            return
        try:
            value = float(value_text)
        except ValueError:
            messagebox.showerror("Invalid value", "Value must be a number.")
            return
        self.data_manager.add_free_item(FreeItem(description=desc, value=value, category=category))
        self.free_desc.delete(0, tk.END)
        self.free_value.delete(0, tk.END)
        self.free_category.set("")
        self._refresh_free_items()
        self._refresh_dashboard()

    def add_debt(self) -> None:
        name = self.debt_name.get().strip()
        balance_text = self.debt_balance.get().strip()
        rate_text = self.debt_rate.get().strip() or "0"
        if not name or not balance_text:
            messagebox.showwarning("Missing info", "Enter a name and balance for the debt.")
            return
        try:
            balance = float(balance_text)
            rate = float(rate_text)
        except ValueError:
            messagebox.showerror("Invalid number", "Balance and rate must be numbers.")
            return
        debt = Debt(name=name, balance=balance, rate=rate)
        self.data_manager.add_debt(debt)
        self._refresh_debts()
        self._refresh_dashboard()
        self.debt_name.delete(0, tk.END)
        self.debt_balance.delete(0, tk.END)
        self.debt_rate.delete(0, tk.END)

    def add_budget_item(self) -> None:
        category = self.budget_category.get().strip() or "Other"
        amount_text = self.budget_amount.get().strip()
        if not amount_text:
            messagebox.showwarning("Missing info", "Enter an amount for the category.")
            return
        try:
            amount = float(amount_text)
        except ValueError:
            messagebox.showerror("Invalid number", "Amount must be a number.")
            return
        self.data_manager.add_budget_item(BudgetItem(category=category, amount=amount))
        self._refresh_budget()
        self.budget_amount.delete(0, tk.END)

    def delete_account(self) -> None:
        selection = self.account_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select an account to delete.")
            return
        account_name = self.account_tree.set(selection[0], "name")
        if messagebox.askyesno("Delete", f"Remove account '{account_name}'?"):
            self.data_manager.remove_account(account_name)
            self._refresh_accounts()
            self._refresh_goals()
            self._refresh_dashboard()
            self._update_principal_hint()

    def delete_goal(self) -> None:
        selection = self.goal_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a goal to delete.")
            return
        goal_name = self.goal_tree.set(selection[0], "name")
        if messagebox.askyesno("Delete", f"Remove goal '{goal_name}'?"):
            self.data_manager.remove_goal(goal_name)
            self._refresh_goals()
            self._refresh_dashboard()

    def delete_debt(self) -> None:
        selection = self.debt_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a debt to delete.")
            return
        debt_name = self.debt_tree.set(selection[0], "name")
        if messagebox.askyesno("Delete", f"Remove debt '{debt_name}'?"):
            self.data_manager.remove_debt(debt_name)
            self._refresh_debts()
            self._refresh_dashboard()

    def delete_budget_item(self) -> None:
        selection = self.budget_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a budget line to delete.")
            return
        category = self.budget_tree.set(selection[0], "category")
        if messagebox.askyesno("Delete", f"Remove category '{category}'?"):
            self.data_manager.remove_budget_item(category)
            self._refresh_budget()

    def delete_free_item(self) -> None:
        selection = self.free_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a free item to delete.")
            return
        idx = self.free_tree.index(selection[0])
        description = self.free_tree.set(selection[0], "item")
        if messagebox.askyesno("Delete", f"Remove '{description}' from free items?"):
            self.data_manager.remove_free_item(idx)
            self._refresh_free_items()
            self._refresh_dashboard()

    def _refresh_accounts(self) -> None:
        for item in self.account_tree.get_children():
            self.account_tree.delete(item)
        for name, account in self.data_manager.accounts.items():
            self.account_tree.insert(
                "",
                tk.END,
                iid=name,
                values=(name, account.category, f"{account.balance:,.2f}"),
            )

        self.goal_accounts.delete(0, tk.END)
        for name in self.data_manager.accounts.keys():
            self.goal_accounts.insert(tk.END, name)

    def _refresh_goals(self) -> None:
        for item in self.goal_tree.get_children():
            self.goal_tree.delete(item)
        for name, goal in self.data_manager.goals.items():
            balance = self.data_manager.calculate_goal_total(goal)
            progress_pct = 0
            if goal.target > 0:
                progress_pct = min(balance / goal.target * 100, 999)
            linked = ", ".join(goal.account_names) if goal.account_names else "None"
            progress_text = f"{progress_pct:.1f}% ({linked})"
            self.goal_tree.insert(
                "",
                tk.END,
                iid=name,
                values=(name, f"{goal.target:,.2f}", f"{balance:,.2f}", progress_text),
            )
        self._refresh_dashboard()

    def _refresh_debts(self) -> None:
        for item in self.debt_tree.get_children():
            self.debt_tree.delete(item)
        for name, debt in self.data_manager.debts.items():
            self.debt_tree.insert(
                "",
                tk.END,
                iid=name,
                values=(name, f"{debt.balance:,.2f}", f"{debt.rate:.2f}"),
            )
        self.debt_total_label.config(text=f"Total debt: ${self.data_manager.total_debt():,.2f}")

    def _refresh_budget(self) -> None:
        for item in self.budget_tree.get_children():
            self.budget_tree.delete(item)
        for category, entry in self.data_manager.budget.items():
            self.budget_tree.insert("", tk.END, iid=category, values=(category, f"{entry.amount:,.2f}"))
        total = sum(item.amount for item in self.data_manager.budget.values())
        self.budget_total_label.config(text=f"Total budget: ${total:,.2f}")

    def _refresh_free_items(self) -> None:
        for item in self.free_tree.get_children():
            self.free_tree.delete(item)
        for entry in self.data_manager.free_items:
            self.free_tree.insert(
                "",
                tk.END,
                values=(entry.description, f"{entry.value:,.2f}", entry.category),
            )
        total = self.data_manager.free_item_total()
        self.free_total_label.config(text=f"Total saved: ${total:,.2f}")
        self._draw_free_chart()

    def _refresh_dashboard(self) -> None:
        self.asset_label.config(text=f"Assets: ${self.data_manager.total_balance():,.2f}")
        self.debt_label.config(text=f"Debt: ${self.data_manager.total_debt():,.2f}")
        self.net_worth_label.config(text=f"Net worth: ${self.data_manager.net_worth():,.2f}")
        self.free_total_dash.config(text=f"Free finds: ${self.data_manager.free_item_total():,.2f}")

        for widget in self.goal_progress_container.winfo_children():
            widget.destroy()
        for goal in self.data_manager.goals.values():
            balance = self.data_manager.calculate_goal_total(goal)
            pct = 0
            if goal.target > 0:
                pct = min(balance / goal.target * 100, 999)
            row = ttk.Frame(self.goal_progress_container)
            row.pack(fill=tk.X, pady=4)
            ttk.Label(row, text=goal.name, width=22).pack(side=tk.LEFT)
            bar = ttk.Progressbar(
                row, style="Goal.Horizontal.TProgressbar", maximum=100, value=pct
            )
            bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
            ttk.Label(row, text=f"{pct:.1f}% of ${goal.target:,.0f}").pack(side=tk.LEFT, padx=6)

        for widget in self.debt_snapshot_container.winfo_children():
            widget.destroy()
        total_debt = self.data_manager.total_debt() or 1
        for debt in self.data_manager.debts.values():
            share = debt.balance / total_debt * 100
            row = ttk.Frame(self.debt_snapshot_container)
            row.pack(fill=tk.X, pady=4)
            ttk.Label(row, text=debt.name, width=22).pack(side=tk.LEFT)
            bar = ttk.Progressbar(
                row, style="Debt.Horizontal.TProgressbar", maximum=100, value=share
            )
            bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
            ttk.Label(row, text=f"${debt.balance:,.0f} @ {debt.rate:.1f}%").pack(
                side=tk.LEFT, padx=6
            )

    def _draw_free_chart(self) -> None:
        self.free_chart.delete("all")
        totals: Dict[str, float] = {}
        for item in self.data_manager.free_items:
            totals[item.category] = totals.get(item.category, 0) + item.value
        if not totals:
            self.free_chart.create_text(
                160, 160, text="Add free items to see a breakdown", fill="#666"
            )
            return
        total_value = sum(totals.values())
        start_angle = 0
        colors = ["#6ab04c", "#22a6b3", "#be2edd", "#f0932b", "#eb4d4b", "#535c68"]
        for idx, (category, value) in enumerate(totals.items()):
            extent = value / total_value * 360
            color = colors[idx % len(colors)]
            self.free_chart.create_arc(
                10,
                10,
                310,
                310,
                start=start_angle,
                extent=extent,
                fill=color,
                outline="#f9f9f9",
            )
            mid_angle = math.radians(start_angle + extent / 2)
            label_x = 160 + 110 * math.cos(mid_angle)
            label_y = 160 + 110 * math.sin(mid_angle)
            self.free_chart.create_text(
                label_x,
                label_y,
                text=f"{category}\n{value:,.0f}",
                fill="white",
                font=("Segoe UI", 9, "bold"),
            )
            start_angle += extent

    def calculate_compound(self) -> None:
        principal_text = self.principal_entry.get().strip() or "0"
        contribution_text = self.contribution_entry.get().strip() or "0"
        try:
            principal = float(principal_text)
            contribution = float(contribution_text)
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter numeric values.")
            return
        current_year = datetime.now().year
        years = max(0, 2065 - current_year)
        future_value = compound_growth(principal, contribution, 0.08, years)
        self.compound_result.config(
            text=f"By 2065 (age 65): ${future_value:,.2f} with 8% annual returns",
        )

    def _update_principal_hint(self) -> None:
        total = self.data_manager.total_balance()
        self.current_total_label.config(text=f"Current total across accounts: ${total:,.2f}")
        if total > 0:
            self.principal_entry.delete(0, tk.END)
            self.principal_entry.insert(0, f"{total:.2f}")


def main() -> None:
    data_manager = DataManager(data_file)
    app = FinanceApp(data_manager)
    app.mainloop()


if __name__ == "__main__":
    main()
