# Family-Budget-and-Goal-setting-app

A lightweight desktop dashboard to bundle tax-advantaged accounts, debts, savings goals, a budget, and free-item finds in one place. The app keeps everything editable (no hard-coding), tracks how multiple accounts roll into larger goals, and includes a compound-growth calculator aimed at age 65 (2065) using an 8% annual return assumption.

## Features
- Dashboard view that surfaces net worth (assets minus debts), debt totals, free-item value, and progress bars for each goal (green) and debt share (red).
- Add/update/delete any account type (FHSA, RRSP, TFSA, savings, or custom) and link them to bigger goals like a house down payment.
- Create/update/delete goals with targets and see aggregated progress from the linked accounts.
- Dedicated debt tab to list balances and rates, plus a budget tab for common expense categories.
- Track and remove free items by category (furniture, food, clothes, toys, entertainment, other) and view a pie chart of the savings mix.
A lightweight desktop dashboard to bundle tax-advantaged accounts, debts, savings goals, and free-item finds in one place. The app keeps everything editable (no hard-coding), tracks how multiple accounts roll into larger goals, and includes a compound-growth calculator aimed at age 65 (2065) using an 8% annual return assumption.

## Features
- Add/update/delete any account type (FHSA, RRSP, TFSA, debts, savings, or custom) and link them to bigger goals like a house down payment.
- Create/update/delete goals with targets and see aggregated progress from the linked accounts.
- Track and remove free items you’ve collected and watch a lifetime savings total grow.
- Compound-growth calculator with configurable starting balance and monthly contributions to project value in 2065 at 8% YoY.
- Data saved locally to `data.json` so you can tweak or reset the plan without code changes.

## Running the app
1. Make sure Python 3.11+ is installed with Tkinter (included in most desktop installs).
2. From this folder, run:
   ```bash
   python app.py
   ```
3. Interact with the tabs to add accounts, goals, free finds, and run projections. You can package it into an `.exe` later with tools like PyInstaller if desired.

## Notes
- The UI is intentionally simple, clean, and fun to keep data entry fast.
- If `data.json` ever becomes corrupted, the app will start with a clean slate and print a warning in the console so you can rebuild your entries.
- You can delete the `data.json` file at any time to start fresh.
