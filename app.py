import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List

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


class DataManager:
    def __init__(self, path: str):
        self.path = path
        self.accounts: Dict[str, Account] = {}
        self.goals: Dict[str, Goal] = {}
        self.free_items: List[FreeItem] = []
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
        self.goals = {
            name: Goal(**goal) for name, goal in data.get("goals", {}).items()
        }
        self.free_items = [FreeItem(**item) for item in data.get("free_items", [])]

    def save(self) -> None:
        payload = {
            "accounts": {name: acct.__dict__ for name, acct in self.accounts.items()},
            "goals": {name: goal.__dict__ for name, goal in self.goals.items()},
            "free_items": [item.__dict__ for item in self.free_items],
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

    def calculate_goal_total(self, goal: Goal) -> float:
        return sum(self.accounts[name].balance for name in goal.account_names if name in self.accounts)

    def total_balance(self) -> float:
        return sum(acct.balance for acct in self.accounts.values())

    def free_item_total(self) -> float:
        return sum(item.value for item in self.free_items)


def compound_growth(principal: float, monthly_contrib: float, annual_rate: float, years: int) -> float:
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
        self.geometry("920x650")
        self.resizable(False, False)
        self.data_manager = data_manager
        self._build_ui()

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.configure("TButton", padding=6)
        style.configure("TLabel", padding=4)
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self._build_accounts_tab(notebook)
        self._build_compound_tab(notebook)
        self._build_free_items_tab(notebook)

    def _build_accounts_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Accounts & Goals")

        ttk.Label(frame, text="Create Account", style="Header.TLabel").grid(row=0, column=0, sticky="w", pady=(5, 0))
        ttk.Label(frame, text="Name").grid(row=1, column=0, sticky="w")
        ttk.Label(frame, text="Type").grid(row=1, column=1, sticky="w")
        ttk.Label(frame, text="Balance ($)").grid(row=1, column=2, sticky="w")

        self.account_name = ttk.Entry(frame, width=20)
        self.account_type = ttk.Combobox(frame, values=["FHSA", "RRSP", "TFSA", "Debt", "Savings", "Other"], width=17)
        self.account_balance = ttk.Entry(frame, width=18)

        self.account_name.grid(row=2, column=0, padx=5, pady=3, sticky="w")
        self.account_type.grid(row=2, column=1, padx=5, pady=3, sticky="w")
        self.account_balance.grid(row=2, column=2, padx=5, pady=3, sticky="w")

        add_btn = ttk.Button(frame, text="Add/Update Account", command=self.add_account)
        add_btn.grid(row=2, column=3, padx=10, pady=3, sticky="w")
        del_btn = ttk.Button(frame, text="Delete Selected", command=self.delete_account)
        del_btn.grid(row=2, column=4, padx=5, pady=3, sticky="w")

        self.account_tree = ttk.Treeview(frame, columns=("name", "type", "balance"), show="headings", height=8)
        self.account_tree.heading("name", text="Account")
        self.account_tree.heading("type", text="Type")
        self.account_tree.heading("balance", text="Balance ($)")
        self.account_tree.column("name", width=160)
        self.account_tree.column("type", width=120)
        self.account_tree.column("balance", width=120)
        self.account_tree.grid(row=3, column=0, columnspan=5, sticky="nsew", padx=5, pady=5)

        ttk.Label(frame, text="Create Goal", style="Header.TLabel").grid(row=4, column=0, sticky="w", pady=(10, 0))
        ttk.Label(frame, text="Goal Name").grid(row=5, column=0, sticky="w")
        ttk.Label(frame, text="Target ($)").grid(row=5, column=1, sticky="w")
        ttk.Label(frame, text="Link Accounts").grid(row=5, column=2, sticky="w")

        self.goal_name = ttk.Entry(frame, width=20)
        self.goal_target = ttk.Entry(frame, width=18)
        self.goal_accounts = tk.Listbox(frame, selectmode=tk.MULTIPLE, height=5, exportselection=False)

        self.goal_name.grid(row=6, column=0, padx=5, pady=3, sticky="w")
        self.goal_target.grid(row=6, column=1, padx=5, pady=3, sticky="w")
        self.goal_accounts.grid(row=6, column=2, padx=5, pady=3, sticky="w")

        goal_btn = ttk.Button(frame, text="Save Goal", command=self.add_goal)
        goal_btn.grid(row=6, column=3, padx=10, pady=3, sticky="w")
        del_goal_btn = ttk.Button(frame, text="Delete Selected", command=self.delete_goal)
        del_goal_btn.grid(row=6, column=4, padx=5, pady=3, sticky="w")

        self.goal_tree = ttk.Treeview(
            frame, columns=("name", "target", "balance", "progress"), show="headings", height=8
        )
        self.goal_tree.heading("name", text="Goal")
        self.goal_tree.heading("target", text="Target ($)")
        self.goal_tree.heading("balance", text="Linked Balance ($)")
        self.goal_tree.heading("progress", text="Progress")
        self.goal_tree.column("name", width=160)
        self.goal_tree.column("target", width=120)
        self.goal_tree.column("balance", width=160)
        self.goal_tree.column("progress", width=150)
        self.goal_tree.grid(row=7, column=0, columnspan=5, sticky="nsew", padx=5, pady=5)

        self._refresh_accounts()
        self._refresh_goals()

    def _build_compound_tab(self, notebook: ttk.Notebook) -> None:
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Compound Growth")

        ttk.Label(frame, text="Compound to Age 65 (2065)", style="Header.TLabel").pack(anchor="w", padx=10, pady=(10, 0))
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
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="Free Finds")

        ttk.Label(frame, text="Track Free Items", style="Header.TLabel").grid(row=0, column=0, sticky="w", padx=10, pady=(10, 0))
        ttk.Label(frame, text="Description").grid(row=1, column=0, sticky="w", padx=10)
        ttk.Label(frame, text="Estimated Value ($)").grid(row=1, column=1, sticky="w", padx=10)

        self.free_desc = ttk.Entry(frame, width=30)
        self.free_value = ttk.Entry(frame, width=15)
        self.free_desc.grid(row=2, column=0, padx=10, pady=2, sticky="w")
        self.free_value.grid(row=2, column=1, padx=10, pady=2, sticky="w")

        add_btn = ttk.Button(frame, text="Add Free Item", command=self.add_free_item)
        add_btn.grid(row=2, column=2, padx=10, pady=2, sticky="w")
        del_btn = ttk.Button(frame, text="Delete Selected", command=self.delete_free_item)
        del_btn.grid(row=2, column=3, padx=5, pady=2, sticky="w")

        self.free_tree = ttk.Treeview(frame, columns=("item", "value"), show="headings", height=10)
        self.free_tree.heading("item", text="Item")
        self.free_tree.heading("value", text="Value ($)")
        self.free_tree.column("item", width=240)
        self.free_tree.column("value", width=120)
        self.free_tree.grid(row=3, column=0, columnspan=4, sticky="nsew", padx=10, pady=10)

        self.free_total_label = ttk.Label(frame, text="Total saved: $0.00", font=("Segoe UI", 11, "bold"))
        self.free_total_label.grid(row=4, column=0, sticky="w", padx=10, pady=(0, 10))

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
        self.goal_name.delete(0, tk.END)
        self.goal_target.delete(0, tk.END)

    def add_free_item(self) -> None:
        desc = self.free_desc.get().strip()
        value_text = self.free_value.get().strip()
        if not desc or not value_text:
            messagebox.showwarning("Missing info", "Enter a description and value.")
            return
        try:
            value = float(value_text)
        except ValueError:
            messagebox.showerror("Invalid value", "Value must be a number.")
            return
        self.data_manager.add_free_item(FreeItem(description=desc, value=value))
        self.free_desc.delete(0, tk.END)
        self.free_value.delete(0, tk.END)
        self._refresh_free_items()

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

    def delete_free_item(self) -> None:
        selection = self.free_tree.selection()
        if not selection:
            messagebox.showinfo("No selection", "Select a free item to delete.")
            return
        idx = self.free_tree.index(selection[0])
        description = self.free_tree.item(selection[0], "text")
        if messagebox.askyesno("Delete", f"Remove '{description}' from free items?"):
            self.data_manager.remove_free_item(idx)
            self._refresh_free_items()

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
            progress = "0%"
            if goal.target > 0:
                progress = f"{min(balance / goal.target * 100, 999):.1f}%"
            linked = ", ".join(goal.account_names) if goal.account_names else "None"
            self.goal_tree.insert(
                "",
                tk.END,
                iid=name,
                values=(name, f"{goal.target:,.2f}", f"{balance:,.2f}", f"{progress} ({linked})"),
            )

    def _refresh_free_items(self) -> None:
        for item in self.free_tree.get_children():
            self.free_tree.delete(item)
        for entry in self.data_manager.free_items:
            self.free_tree.insert("", tk.END, values=(entry.description, f"{entry.value:,.2f}"))
        total = self.data_manager.free_item_total()
        self.free_total_label.config(text=f"Total saved: ${total:,.2f}")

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
            text=f"By 2065 (age 65): ${future_value:,.2f} with 8% annual returns"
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
