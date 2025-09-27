# bank_gui.py
import tkinter as tk
from tkinter import messagebox, ttk, simpledialog
import os, json, sys, traceback

# --- storage setup (accounts stored in ./accounts) ---
try:
    BASE_DIR = os.path.dirname(_file_)
except NameError:
    BASE_DIR = os.getcwd()
DATA_DIR = os.path.join(BASE_DIR, "accounts")
os.makedirs(DATA_DIR, exist_ok=True)

def account_json_path(acc_num):
    return os.path.join(DATA_DIR, f"{acc_num}.json")

def account_txt_path(acc_num):
    return os.path.join(BASE_DIR, f"{acc_num}.txt")  # legacy

# --- model ---
class BankAccount:
    def _init_(self, name, account_number, balance=0.0, transactions=None):
        self.name = name
        self.account_number = account_number
        self.balance = float(balance)
        self.transactions = transactions if transactions else []

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.balance += amount
        self.transactions.append({"type": "Deposit", "amount": amount})

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        if amount > self.balance:
            raise ValueError("Insufficient funds")
        self.balance -= amount
        self.transactions.append({"type": "Withdraw", "amount": amount})

    def to_dict(self):
        return {"name": self.name, "account_number": self.account_number, "balance": self.balance, "transactions": self.transactions}

    @staticmethod
    def from_dict(d):
        return BankAccount(d.get("name"), d.get("account_number"), d.get("balance", 0.0), d.get("transactions", []))

# --- persistence ---
def save_account(account):
    p = account_json_path(account.account_number)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(account.to_dict(), f, indent=2)

def load_account(acc_num):
    # prefer json in accounts dir
    p = account_json_path(acc_num)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return BankAccount.from_dict(json.load(f))
        except Exception:
            return None
    # fallback to legacy txt in script dir
    t = account_txt_path(acc_num)
    if os.path.exists(t):
        try:
            with open(t, "r", encoding="utf-8") as f:
                parts = f.read().split(",")
                name = parts[0].strip()
                acc = parts[1].strip() if len(parts) > 1 else acc_num
                bal = float(parts[2]) if len(parts) > 2 else 0.0
                return BankAccount(name, acc, bal)
        except Exception:
            return None
    return None

def delete_account_files(acc_num):
    deleted = False
    p = account_json_path(acc_num)
    if os.path.exists(p):
        os.remove(p); deleted = True
    t = account_txt_path(acc_num)
    if os.path.exists(t):
        os.remove(t); deleted = True
    return deleted

def list_accounts():
    """
    Returns list of tuples: (acc_num, name, balance)
    Checks JSON files in DATA_DIR and legacy .txt in BASE_DIR.
    """
    results = []
    # JSON files
    for fname in os.listdir(DATA_DIR):
        if fname.endswith(".json"):
            try:
                with open(os.path.join(DATA_DIR, fname), "r", encoding="utf-8") as f:
                    d = json.load(f)
                    acc = d.get("account_number", fname[:-5])
                    name = d.get("name", "-")
                    bal = d.get("balance", 0.0)
                    results.append((acc, name, bal))
            except Exception:
                continue
    # legacy txt files in BASE_DIR
    for fname in os.listdir(BASE_DIR):
        if fname.endswith(".txt"):
            try:
                with open(os.path.join(BASE_DIR, fname), "r", encoding="utf-8") as f:
                    parts = f.read().split(",")
                    if len(parts) >= 2:
                        name = parts[0].strip()
                        acc = parts[1].strip()
                        bal = float(parts[2]) if len(parts) > 2 else 0.0
                        if not any(r[0] == acc for r in results):
                            results.append((acc, name, bal))
            except Exception:
                continue
    results.sort(key=lambda x: x[0])
    return results

# --- GUI ---
class BankingApp:
    def _init_(self, root):
        self.root = root
        root.title("🏦 Simple Banking System")

        # center & size
        window_width, window_height = 640, 480
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x = int((sw - window_width) / 2); y = int((sh - window_height) / 2)
        root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        root.resizable(False, False)
        root.configure(bg="#ecf0f1")

        self.current_account = None

        # Header
        header = tk.Label(root, text="🏦 Python Bank", font=("Segoe UI", 16, "bold"), bg="#2c6ea4", fg="white", pady=10)
        header.pack(fill="x")

        # Info strip
        info_frame = tk.Frame(root, bg="#ecf0f1")
        info_frame.pack(fill="x", padx=12, pady=(8,0))
        tk.Label(info_frame, text="Loaded:", bg="#ecf0f1").grid(row=0, column=0, sticky="w")
        self.lbl_loaded = tk.Label(info_frame, text="—", bg="#ecf0f1", font=("Segoe UI", 10, "bold"))
        self.lbl_loaded.grid(row=0, column=1, sticky="w", padx=(6,20))
        tk.Label(info_frame, text="Balance:", bg="#ecf0f1").grid(row=0, column=2, sticky="w")
        self.lbl_balance = tk.Label(info_frame, text="Rs. 0.00", bg="#ecf0f1", font=("Segoe UI", 10, "bold"))
        self.lbl_balance.grid(row=0, column=3, sticky="w", padx=(6,0))

        # Form
        form = tk.Frame(root, bg="#ecf0f1")
        form.pack(padx=12, pady=12)
        tk.Label(form, text="Name:", bg="#ecf0f1").grid(row=0, column=0, sticky="e")
        self.entry_name = ttk.Entry(form, width=36); self.entry_name.grid(row=0, column=1, padx=8, pady=6)
        tk.Label(form, text="Account #:", bg="#ecf0f1").grid(row=1, column=0, sticky="e")
        self.entry_acc = ttk.Entry(form, width=36); self.entry_acc.grid(row=1, column=1, padx=8, pady=6)
        tk.Label(form, text="Amount:", bg="#ecf0f1").grid(row=2, column=0, sticky="e")
        self.entry_amount = ttk.Entry(form, width=36); self.entry_amount.grid(row=2, column=1, padx=8, pady=6)

        # Buttons
        btn_frame = tk.Frame(root, bg="#ecf0f1")
        btn_frame.pack(pady=8)
        def mkbtn(text, cmd, r, c):
            b = tk.Button(btn_frame, text=text, width=16, bg="#2980b9", fg="white", font=("Segoe UI", 10, "bold"), bd=0, command=cmd)
            b.grid(row=r, column=c, padx=6, pady=6)
            b.bind("<Enter>", lambda e: b.config(bg="#1b5f82"))
            b.bind("<Leave>", lambda e: b.config(bg="#2980b9"))
            return b

        mkbtn("Create Account", self.create_account, 0, 0)
        mkbtn("Deposit", self.deposit, 0, 1)
        mkbtn("Withdraw", self.withdraw, 0, 2)
        mkbtn("Check Balance", self.check_balance, 1, 0)
        mkbtn("Load All Accounts", self.load_all_accounts, 1, 1)
        mkbtn("Delete Account", self.delete_account, 1, 2)
        mkbtn("Exit", root.quit, 2, 1)

    def update_display(self):
        if not self.current_account:
            self.lbl_loaded.config(text="—"); self.lbl_balance.config(text="Rs. 0.00")
        else:
            self.lbl_loaded.config(text=f"{self.current_account.name} ({self.current_account.account_number})")
            self.lbl_balance.config(text=f"Rs. {self.current_account.balance:,.2f}")

    def create_account(self):
        name = self.entry_name.get().strip()
        acc = self.entry_acc.get().strip()
        if not name or not acc:
            messagebox.showwarning("Missing", "Please enter name and account number")
            return
        if load_account(acc) is not None:
            if not messagebox.askyesno("Overwrite?", f"Account {acc} already exists. Overwrite it?"):
                return
        acc_obj = BankAccount(name, acc, 0.0)
        try:
            save_account(acc_obj)
        except Exception as e:
            messagebox.showerror("Save error", str(e)); return
        self.current_account = acc_obj
        messagebox.showinfo("Created", f"Account {acc} created")
        self.update_display()

    def deposit(self):
        acc = self.entry_acc.get().strip()
        if not acc:
            messagebox.showwarning("Missing", "Enter account number or load an account first"); return
        acc_obj = load_account(acc)
        if acc_obj is None:
            messagebox.showerror("Not found", "Account not found"); return
        try:
            amt = float(self.entry_amount.get().strip())
        except Exception:
            messagebox.showwarning("Invalid", "Enter a valid amount"); return
        try:
            acc_obj.deposit(amt)
            save_account(acc_obj)
            self.current_account = acc_obj
            messagebox.showinfo("Success", f"Deposited Rs.{amt:.2f}")
            self.update_display()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def withdraw(self):
        acc = self.entry_acc.get().strip()
        if not acc:
            messagebox.showwarning("Missing", "Enter account number or load an account first"); return
        acc_obj = load_account(acc)
        if acc_obj is None:
            messagebox.showerror("Not found", "Account not found"); return
        try:
            amt = float(self.entry_amount.get().strip())
        except Exception:
            messagebox.showwarning("Invalid", "Enter a valid amount"); return
        try:
            acc_obj.withdraw(amt)
            save_account(acc_obj)
            self.current_account = acc_obj
            messagebox.showinfo("Success", f"Withdrew Rs.{amt:.2f}")
            self.update_display()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def check_balance(self):
        acc = self.entry_acc.get().strip()
        if not acc:
            if self.current_account:
                messagebox.showinfo("Balance", f"Rs. {self.current_account.balance:.2f}")
                return
            messagebox.showwarning("Missing", "Enter or load an account first")
            return
        acc_obj = load_account(acc)
        if acc_obj is None:
            messagebox.showerror("Not found", "Account not found"); return
        self.current_account = acc_obj
        messagebox.showinfo("Balance", f"Rs. {acc_obj.balance:.2f}")
        self.update_display()

    def delete_account(self):
        acc = self.entry_acc.get().strip()
        if not acc:
            messagebox.showwarning("Missing", "Enter account number to delete"); return
        if not messagebox.askyesno("Confirm", f"Delete account {acc}?"):
            return
        ok = delete_account_files(acc)
        if ok:
            messagebox.showinfo("Deleted", f"Account {acc} removed")
            if self.current_account and self.current_account.account_number == acc:
                self.current_account = None; self.update_display()
        else:
            messagebox.showwarning("Not found", "Account file not found")

    def load_all_accounts(self):
        items = list_accounts()
        if not items:
            messagebox.showinfo("No accounts", "No saved accounts found"); return

        popup = tk.Toplevel(self.root)
        popup.title("All Accounts")
        popup.geometry("480x360")
        popup.configure(bg="#ecf0f1")

        header = tk.Label(popup, text="Saved Accounts", bg="#3498db", fg="white", font=("Segoe UI", 12, "bold"), pady=8)
        header.pack(fill="x", pady=(0,6))

        frame = tk.Frame(popup, bg="#ecf0f1")
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")

        lb = tk.Listbox(frame, yscrollcommand=scrollbar.set, font=("Segoe UI", 10))
        lb.pack(fill="both", expand=True)
        scrollbar.config(command=lb.yview)

        acc_map = []
        for acc_num, name, bal in items:
            display = f"👤 {name} | 🏦 {acc_num} | 💰 Rs.{bal:,.2f}"
            lb.insert("end", display)
            acc_map.append(acc_num)

        btn_frame = tk.Frame(popup, bg="#ecf0f1")
        btn_frame.pack(pady=6)
        ttk.Button(btn_frame, text="Load Selected", command=lambda: self._load_selected_from_popup(lb, acc_map, popup)).grid(row=0, column=0, padx=6)
        ttk.Button(btn_frame, text="Delete Selected", command=lambda: self._delete_selected_from_popup(lb, acc_map)).grid(row=0, column=1, padx=6)
        ttk.Button(btn_frame, text="Close", command=popup.destroy).grid(row=0, column=2, padx=6)

    def _load_selected_from_popup(self, listbox, acc_map, popup):
        sel = listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please select an account to load"); return
        idx = sel[0]; acc_num = acc_map[idx]
        acc_obj = load_account(acc_num)
        if acc_obj:
            self.current_account = acc_obj
            self.entry_acc.delete(0, "end"); self.entry_acc.insert(0, acc_obj.account_number)
            self.entry_name.delete(0, "end"); self.entry_name.insert(0, acc_obj.name)
            self.update_display()
            messagebox.showinfo("Loaded", f"Account {acc_num} loaded")
            popup.destroy()
        else:
            messagebox.showerror("Error", "Failed to load selected account")

    def _delete_selected_from_popup(self, listbox, acc_map):
        sel = listbox.curselection()
        if not sel:
            messagebox.showwarning("Select", "Please select an account to delete"); return
        idx = sel[0]; acc_num = acc_map[idx]
        if not messagebox.askyesno("Confirm", f"Delete account {acc_num}?"): return
        ok = delete_account_files(acc_num)
        if ok:
            listbox.delete(idx); acc_map.pop(idx)
            messagebox.showinfo("Deleted", f"Account {acc_num} deleted")
            if self.current_account and self.current_account.account_number == acc_num:
                self.current_account = None; self.update_display()
        else:
            messagebox.showwarning("Not found", "Account file not found")

# --- run ---
if _name_ == "_main_":
    root = tk.Tk()
    app = BankingApp(root)
    root.mainloop()
