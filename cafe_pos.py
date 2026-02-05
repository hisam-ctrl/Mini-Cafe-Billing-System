"""
Mini Cafe Delivery POS - Pro Edition
=====================================
A complete Point of Sale system for cafes with delivery tracking.
Currency: Rs. (Pakistani Rupees)

Features:
- Customer auto-suggest from previous orders
- Customer order history tracking
- Individual bill files (HTML)
- CSV exports and reports
- Permanent data storage

Folder Structure:
- /data       → Database (cafe.db)
- /bills      → Individual bill files (HTML)
- /exports    → CSV exports
- /receipts   → Printed receipts
- /reports    → Sales reports
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import os
import sys
import csv
import webbrowser

# ---------------- PATH CONFIGURATION ----------------
def get_app_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

APP_PATH = get_app_path()

FOLDERS = {
    "data": os.path.join(APP_PATH, "data"),
    "bills": os.path.join(APP_PATH, "bills"),
    "exports": os.path.join(APP_PATH, "exports"),
    "receipts": os.path.join(APP_PATH, "receipts"),
    "reports": os.path.join(APP_PATH, "reports")
}

for folder_name, folder_path in FOLDERS.items():
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

DB_PATH = os.path.join(FOLDERS["data"], "cafe.db")

# ---------------- DATABASE ----------------
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

c.execute("""CREATE TABLE IF NOT EXISTS menu (
    id INTEGER PRIMARY KEY,
    name TEXT,
    price REAL
)""")

c.execute("""CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE,
    contact TEXT,
    created_date TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY,
    total REAL,
    discount REAL,
    location TEXT,
    date TEXT,
    file_path TEXT,
    customer_name TEXT,
    customer_contact TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS bill_items (
    id INTEGER PRIMARY KEY,
    bill_id INTEGER,
    item_name TEXT,
    qty INTEGER,
    price REAL
)""")
conn.commit()

# Add columns if they don't exist (for existing databases)
for col in ['customer_name', 'customer_contact']:
    try:
        c.execute(f"ALTER TABLE bills ADD COLUMN {col} TEXT")
        conn.commit()
    except:
        pass

# ---------------- CURRENCY FORMATTING ----------------
def format_rs(amount):
    return f"Rs. {amount:,.2f}"

def format_rs_short(amount):
    return f"Rs.{amount:.2f}"

# ---------------- MODERN STYLING ----------------
COLORS = {
    "bg_dark": "#0d1117",
    "bg_medium": "#161b22",
    "bg_light": "#21262d",
    "accent": "#e94560",
    "accent_hover": "#ff6b6b",
    "success": "#2ea043",
    "success_light": "#3fb950",
    "warning": "#d29922",
    "info": "#58a6ff",
    "text_light": "#f0f6fc",
    "text_muted": "#8b949e",
    "card_bg": "#1c2128",
    "input_bg": "#0d1117",
    "border": "#30363d"
}

class ModernButton(tk.Button):
    def __init__(self, parent, text, command=None, style="primary", width=None, **kwargs):
        colors = {
            "primary": (COLORS["accent"], COLORS["accent_hover"], COLORS["text_light"]),
            "success": (COLORS["success"], COLORS["success_light"], COLORS["text_light"]),
            "warning": (COLORS["warning"], "#e3b341", "#000"),
            "secondary": (COLORS["bg_light"], COLORS["border"], COLORS["text_light"]),
            "info": (COLORS["info"], "#79c0ff", "#000")
        }
        bg, hover, fg = colors.get(style, colors["primary"])
        
        super().__init__(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 10, "bold"),
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=8,
            width=width,
            **kwargs
        )
        self.default_bg = bg
        self.hover_bg = hover
        self.bind("<Enter>", lambda e: self.config(bg=self.hover_bg))
        self.bind("<Leave>", lambda e: self.config(bg=self.default_bg))


class AutocompleteEntry(tk.Entry):
    """Entry widget with autocomplete functionality"""
    def __init__(self, parent, suggestions_callback, **kwargs):
        super().__init__(parent, **kwargs)
        self.suggestions_callback = suggestions_callback
        self.listbox = None
        self.listbox_window = None
        
        self.bind("<KeyRelease>", self.on_key_release)
        self.bind("<FocusOut>", self.hide_listbox)
        self.bind("<Down>", self.on_down)
        self.bind("<Return>", self.on_select)
        
    def on_key_release(self, event):
        if event.keysym in ('Down', 'Up', 'Return', 'Escape'):
            return
            
        value = self.get()
        if len(value) < 1:
            self.hide_listbox()
            return
            
        suggestions = self.suggestions_callback(value)
        if suggestions:
            self.show_listbox(suggestions)
        else:
            self.hide_listbox()
    
    def show_listbox(self, suggestions):
        if self.listbox_window:
            self.listbox_window.destroy()
            
        self.listbox_window = tk.Toplevel(self)
        self.listbox_window.wm_overrideredirect(True)
        
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        self.listbox_window.geometry(f"+{x}+{y}")
        
        self.listbox = tk.Listbox(
            self.listbox_window,
            font=("Segoe UI", 11),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"],
            selectbackground=COLORS["accent"],
            selectforeground=COLORS["text_light"],
            relief="flat",
            highlightthickness=1,
            highlightcolor=COLORS["border"],
            width=30,
            height=min(5, len(suggestions))
        )
        self.listbox.pack()
        
        for item in suggestions[:5]:
            self.listbox.insert(tk.END, item)
            
        self.listbox.bind("<ButtonRelease-1>", self.on_listbox_select)
        self.listbox.bind("<Return>", self.on_listbox_select)
    
    def hide_listbox(self, event=None):
        if self.listbox_window:
            self.listbox_window.destroy()
            self.listbox_window = None
            self.listbox = None
    
    def on_down(self, event):
        if self.listbox:
            self.listbox.focus_set()
            self.listbox.selection_set(0)
    
    def on_select(self, event):
        if self.listbox and self.listbox.curselection():
            self.on_listbox_select(event)
    
    def on_listbox_select(self, event):
        if self.listbox and self.listbox.curselection():
            selected = self.listbox.get(self.listbox.curselection())
            self.delete(0, tk.END)
            self.insert(0, selected)
            self.hide_listbox()
            self.event_generate("<<AutocompleteSelected>>")


class CafePOS:
    def __init__(self, root):
        self.root = root
        root.title("☕ Mini Cafe POS - Pro Edition")
        root.geometry("1450x900")
        root.configure(bg=COLORS["bg_dark"])
        root.minsize(1200, 700)
        
        self.app_path = APP_PATH
        self.bills_path = FOLDERS["bills"]
        self.exports_path = FOLDERS["exports"]
        self.receipts_path = FOLDERS["receipts"]
        self.reports_path = FOLDERS["reports"]
        
        self.setup_styles()
        self.items = []

        # Main container
        main_container = tk.Frame(root, bg=COLORS["bg_dark"])
        main_container.pack(fill="both", expand=True, padx=20, pady=15)

        # Header
        self.create_header(main_container)

        # Notebook
        notebook = ttk.Notebook(main_container, style="Custom.TNotebook")
        notebook.pack(fill="both", expand=True, pady=(15, 0))

        self.billing_tab = tk.Frame(notebook, bg=COLORS["bg_dark"])
        self.menu_tab = tk.Frame(notebook, bg=COLORS["bg_dark"])
        self.admin_tab = tk.Frame(notebook, bg=COLORS["bg_dark"])
        self.customers_tab = tk.Frame(notebook, bg=COLORS["bg_dark"])

        notebook.add(self.billing_tab, text="  🛒 Billing  ")
        notebook.add(self.menu_tab, text="  📋 Menu  ")
        notebook.add(self.customers_tab, text="  👥 Customers  ")
        notebook.add(self.admin_tab, text="  📊 Reports  ")

        self.build_billing()
        self.build_menu_admin()
        self.build_customers_panel()
        self.build_admin_panel()

    def create_header(self, parent):
        header = tk.Frame(parent, bg=COLORS["bg_dark"])
        header.pack(fill="x")
        
        # Left side - Logo
        left = tk.Frame(header, bg=COLORS["bg_dark"])
        left.pack(side="left")
        
        tk.Label(
            left, 
            text="☕", 
            font=("Segoe UI", 32),
            bg=COLORS["bg_dark"],
            fg=COLORS["accent"]
        ).pack(side="left")
        
        title_frame = tk.Frame(left, bg=COLORS["bg_dark"])
        title_frame.pack(side="left", padx=10)
        
        tk.Label(
            title_frame, 
            text="MINI CAFE POS", 
            font=("Segoe UI", 22, "bold"),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_light"]
        ).pack(anchor="w")
        
        tk.Label(
            title_frame, 
            text="Point of Sale System", 
            font=("Segoe UI", 10),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_muted"]
        ).pack(anchor="w")
        
        # Right side - Date
        right = tk.Frame(header, bg=COLORS["bg_dark"])
        right.pack(side="right")
        
        tk.Label(
            right, 
            text=datetime.now().strftime("%A"),
            font=("Segoe UI", 14, "bold"),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_light"]
        ).pack(anchor="e")
        
        tk.Label(
            right, 
            text=datetime.now().strftime("%d %B %Y"),
            font=("Segoe UI", 11),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_muted"]
        ).pack(anchor="e")

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        style.configure("Custom.TNotebook", background=COLORS["bg_dark"], borderwidth=0)
        style.configure("Custom.TNotebook.Tab", 
                       background=COLORS["bg_medium"],
                       foreground=COLORS["text_light"],
                       padding=[25, 12],
                       font=("Segoe UI", 11, "bold"))
        style.map("Custom.TNotebook.Tab",
                 background=[("selected", COLORS["accent"])],
                 foreground=[("selected", COLORS["text_light"])])
        
        style.configure("Custom.Treeview",
                       background=COLORS["card_bg"],
                       foreground=COLORS["text_light"],
                       fieldbackground=COLORS["card_bg"],
                       borderwidth=0,
                       font=("Segoe UI", 10),
                       rowheight=35)
        style.configure("Custom.Treeview.Heading",
                       background=COLORS["bg_light"],
                       foreground=COLORS["text_light"],
                       font=("Segoe UI", 10, "bold"),
                       padding=8)
        style.map("Custom.Treeview",
                 background=[("selected", COLORS["accent"])],
                 foreground=[("selected", COLORS["text_light"])])

    def get_customer_suggestions(self, text):
        """Get customer name suggestions from database"""
        results = c.execute(
            "SELECT DISTINCT name FROM customers WHERE name LIKE ? ORDER BY name LIMIT 10",
            (f"%{text}%",)
        ).fetchall()
        return [r[0] for r in results]
    
    def get_contact_suggestions(self, text):
        """Get contact suggestions from database"""
        results = c.execute(
            "SELECT DISTINCT contact FROM customers WHERE contact LIKE ? AND contact != '' ORDER BY contact LIMIT 10",
            (f"%{text}%",)
        ).fetchall()
        return [r[0] for r in results]

    def on_customer_selected(self, event=None):
        """When a customer is selected, auto-fill contact"""
        name = self.customer_name_entry.get()
        if name:
            result = c.execute(
                "SELECT contact FROM customers WHERE name = ?",
                (name,)
            ).fetchone()
            if result and result[0]:
                self.customer_contact_entry.delete(0, tk.END)
                self.customer_contact_entry.insert(0, result[0])

    # ---------------- BILLING ----------------
    def build_billing(self):
        frame = self.billing_tab

        # Left panel - Order items
        left = tk.Frame(frame, bg=COLORS["card_bg"])
        left.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)
        
        # Left header
        left_header = tk.Frame(left, bg=COLORS["card_bg"])
        left_header.pack(fill="x", padx=20, pady=(20, 15))
        
        tk.Label(
            left_header,
            text="🧾 Current Order",
            font=("Segoe UI", 16, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"]
        ).pack(side="left")

        # Bill treeview
        tree_container = tk.Frame(left, bg=COLORS["card_bg"])
        tree_container.pack(fill="both", expand=True, padx=20, pady=(0, 15))
        
        self.bill_tree = ttk.Treeview(
            tree_container, 
            columns=("Item", "Qty", "Price", "Total"), 
            show="headings",
            style="Custom.Treeview"
        )
        
        self.bill_tree.heading("Item", text="Item")
        self.bill_tree.heading("Qty", text="Qty")
        self.bill_tree.heading("Price", text="Price")
        self.bill_tree.heading("Total", text="Total")
        
        self.bill_tree.column("Item", width=180)
        self.bill_tree.column("Qty", width=60, anchor="center")
        self.bill_tree.column("Price", width=100, anchor="e")
        self.bill_tree.column("Total", width=100, anchor="e")
        
        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.bill_tree.yview)
        self.bill_tree.configure(yscrollcommand=scrollbar.set)
        
        self.bill_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Add item controls
        controls = tk.Frame(left, bg=COLORS["bg_light"])
        controls.pack(fill="x", padx=20, pady=(0, 20))
        
        controls_inner = tk.Frame(controls, bg=COLORS["bg_light"])
        controls_inner.pack(fill="x", padx=15, pady=15)
        
        # Item selection row
        item_row = tk.Frame(controls_inner, bg=COLORS["bg_light"])
        item_row.pack(fill="x", pady=(0, 10))
        
        tk.Label(
            item_row,
            text="Item:",
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["bg_light"],
            fg=COLORS["text_light"],
            width=8,
            anchor="w"
        ).pack(side="left")

        self.item_cb = ttk.Combobox(item_row, width=25, font=("Segoe UI", 11))
        self.item_cb.pack(side="left", padx=(0, 15))

        tk.Label(
            item_row,
            text="Qty:",
            font=("Segoe UI", 11),
            bg=COLORS["bg_light"],
            fg=COLORS["text_light"]
        ).pack(side="left", padx=(0, 5))

        self.qty_entry = tk.Entry(
            item_row, 
            width=5, 
            font=("Segoe UI", 12),
            bg=COLORS["input_bg"],
            fg=COLORS["text_light"],
            insertbackground=COLORS["text_light"],
            relief="flat",
            justify="center"
        )
        self.qty_entry.insert(0, "1")
        self.qty_entry.pack(side="left", ipady=5)

        ModernButton(item_row, text="➕ Add", command=self.add_to_bill, style="success", width=10).pack(side="left", padx=(15, 5))
        ModernButton(item_row, text="🗑️ Remove", command=self.remove_bill_item, style="secondary", width=10).pack(side="left")

        # Right panel - Customer & Payment
        right = tk.Frame(frame, bg=COLORS["card_bg"], width=420)
        right.pack(side="right", fill="y", pady=10)
        right.pack_propagate(False)

        # Scrollable right panel
        right_canvas = tk.Canvas(right, bg=COLORS["card_bg"], highlightthickness=0)
        right_scrollbar = ttk.Scrollbar(right, orient="vertical", command=right_canvas.yview)
        right_inner = tk.Frame(right_canvas, bg=COLORS["card_bg"])
        
        right_inner.bind("<Configure>", lambda e: right_canvas.configure(scrollregion=right_canvas.bbox("all")))
        right_canvas.create_window((0, 0), window=right_inner, anchor="nw", width=400)
        right_canvas.configure(yscrollcommand=right_scrollbar.set)
        
        right_canvas.pack(side="left", fill="both", expand=True)
        right_scrollbar.pack(side="right", fill="y")

        # Customer Information Section
        cust_section = tk.LabelFrame(
            right_inner, 
            text=" 👤 Customer Information ", 
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"],
            padx=15,
            pady=10
        )
        cust_section.pack(fill="x", padx=15, pady=(15, 10))
        
        # Customer Name with autocomplete
        tk.Label(
            cust_section,
            text="Customer Name",
            font=("Segoe UI", 10),
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"]
        ).pack(anchor="w", pady=(5, 2))
        
        self.customer_name_entry = AutocompleteEntry(
            cust_section,
            self.get_customer_suggestions,
            font=("Segoe UI", 12),
            bg=COLORS["input_bg"],
            fg=COLORS["text_light"],
            insertbackground=COLORS["text_light"],
            relief="flat",
            width=30
        )
        self.customer_name_entry.pack(fill="x", ipady=8)
        self.customer_name_entry.bind("<<AutocompleteSelected>>", self.on_customer_selected)

        # Contact Number
        tk.Label(
            cust_section,
            text="Contact Number",
            font=("Segoe UI", 10),
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"]
        ).pack(anchor="w", pady=(10, 2))
        
        self.customer_contact_entry = AutocompleteEntry(
            cust_section,
            self.get_contact_suggestions,
            font=("Segoe UI", 12),
            bg=COLORS["input_bg"],
            fg=COLORS["text_light"],
            insertbackground=COLORS["text_light"],
            relief="flat",
            width=30
        )
        self.customer_contact_entry.pack(fill="x", ipady=8)

        # Delivery Location
        tk.Label(
            cust_section,
            text="Delivery Location",
            font=("Segoe UI", 10),
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"]
        ).pack(anchor="w", pady=(10, 2))
        
        self.location_entry = tk.Entry(
            cust_section, 
            font=("Segoe UI", 12),
            bg=COLORS["input_bg"],
            fg=COLORS["success_light"],
            insertbackground=COLORS["text_light"],
            relief="flat",
            width=30
        )
        self.location_entry.pack(fill="x", ipady=8, pady=(0, 5))

        # Payment Section
        payment_section = tk.LabelFrame(
            right_inner, 
            text=" 💰 Payment Details ", 
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"],
            padx=15,
            pady=10
        )
        payment_section.pack(fill="x", padx=15, pady=10)

        # Discount row
        disc_row = tk.Frame(payment_section, bg=COLORS["card_bg"])
        disc_row.pack(fill="x", pady=5)
        
        tk.Label(
            disc_row,
            text="Discount",
            font=("Segoe UI", 11),
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"]
        ).pack(side="left")
        
        disc_input_frame = tk.Frame(disc_row, bg=COLORS["card_bg"])
        disc_input_frame.pack(side="right")
        
        self.discount_entry = tk.Entry(
            disc_input_frame, 
            width=6,
            font=("Segoe UI", 14, "bold"),
            bg=COLORS["input_bg"],
            fg=COLORS["warning"],
            insertbackground=COLORS["text_light"],
            relief="flat",
            justify="center"
        )
        self.discount_entry.insert(0, "0")
        self.discount_entry.pack(side="left", ipady=3)
        self.discount_entry.bind("<KeyRelease>", lambda e: self.update_totals())
        
        tk.Label(
            disc_input_frame,
            text=" %",
            font=("Segoe UI", 14, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["warning"]
        ).pack(side="left")

        # Divider
        tk.Frame(payment_section, bg=COLORS["border"], height=1).pack(fill="x", pady=15)

        # Subtotal
        sub_row = tk.Frame(payment_section, bg=COLORS["card_bg"])
        sub_row.pack(fill="x", pady=3)
        tk.Label(sub_row, text="Subtotal", font=("Segoe UI", 11), bg=COLORS["card_bg"], fg=COLORS["text_muted"]).pack(side="left")
        self.subtotal_var = tk.StringVar(value="Rs. 0.00")
        tk.Label(sub_row, textvariable=self.subtotal_var, font=("Segoe UI", 13), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="right")

        # Discount display
        disc_display_row = tk.Frame(payment_section, bg=COLORS["card_bg"])
        disc_display_row.pack(fill="x", pady=3)
        tk.Label(disc_display_row, text="Discount", font=("Segoe UI", 11), bg=COLORS["card_bg"], fg=COLORS["text_muted"]).pack(side="left")
        self.discount_display = tk.StringVar(value="-Rs. 0.00")
        tk.Label(disc_display_row, textvariable=self.discount_display, font=("Segoe UI", 13), bg=COLORS["card_bg"], fg=COLORS["warning"]).pack(side="right")

        # Final Total - HIGHLIGHTED
        total_frame = tk.Frame(payment_section, bg=COLORS["accent"])
        total_frame.pack(fill="x", pady=(15, 5))
        
        total_inner = tk.Frame(total_frame, bg=COLORS["accent"])
        total_inner.pack(fill="x", padx=15, pady=12)
        
        tk.Label(total_inner, text="TOTAL", font=("Segoe UI", 12, "bold"), bg=COLORS["accent"], fg=COLORS["text_light"]).pack(side="left")
        self.final_var = tk.StringVar(value="Rs. 0.00")
        tk.Label(total_inner, textvariable=self.final_var, font=("Segoe UI", 22, "bold"), bg=COLORS["accent"], fg=COLORS["text_light"]).pack(side="right")

        # Action Buttons Section
        actions_section = tk.LabelFrame(
            right_inner, 
            text=" ⚡ Actions ", 
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"],
            padx=15,
            pady=10
        )
        actions_section.pack(fill="x", padx=15, pady=10)
        
        ModernButton(actions_section, text="👁️  Preview Bill", command=self.preview_bill, style="info").pack(fill="x", pady=3)
        ModernButton(actions_section, text="💾  Save & Generate Bill", command=self.save_bill, style="success").pack(fill="x", pady=3)
        ModernButton(actions_section, text="🖨️  Print Receipt", command=self.print_bill, style="primary").pack(fill="x", pady=3)
        ModernButton(actions_section, text="🔄  Clear All", command=self.clear_bill, style="warning").pack(fill="x", pady=3)

        # Quick Access Section
        quick_section = tk.LabelFrame(
            right_inner, 
            text=" 📂 Quick Access ", 
            font=("Segoe UI", 11, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"],
            padx=15,
            pady=10
        )
        quick_section.pack(fill="x", padx=15, pady=(10, 20))
        
        quick_btns = tk.Frame(quick_section, bg=COLORS["card_bg"])
        quick_btns.pack(fill="x")
        
        for name, folder in [("📄 Bills", "bills"), ("🧾 Receipts", "receipts"), ("📊 Reports", "reports")]:
            tk.Button(
                quick_btns, text=name, command=lambda f=folder: self.open_folder(f),
                font=("Segoe UI", 9), bg=COLORS["bg_light"], fg=COLORS["text_light"],
                relief="flat", cursor="hand2", padx=12, pady=5
            ).pack(side="left", padx=2, expand=True, fill="x")

        self.load_menu()

    # ---------------- MENU ADMIN ----------------
    def build_menu_admin(self):
        frame = self.menu_tab

        # Header
        header = tk.Frame(frame, bg=COLORS["bg_dark"])
        header.pack(fill="x", padx=20, pady=20)
        
        tk.Label(
            header,
            text="📋 Menu Management",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_light"]
        ).pack(side="left")

        # Form card
        form_card = tk.Frame(frame, bg=COLORS["card_bg"])
        form_card.pack(fill="x", padx=20, pady=(0, 15))
        
        form = tk.Frame(form_card, bg=COLORS["card_bg"])
        form.pack(pady=20, padx=25)

        # Row 1 - Item Name and Price
        row1 = tk.Frame(form, bg=COLORS["card_bg"])
        row1.pack(fill="x", pady=5)
        
        tk.Label(row1, text="Item Name:", font=("Segoe UI", 11, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"], width=12, anchor="e").pack(side="left", padx=(0, 10))
        
        self.menu_name = tk.Entry(row1, font=("Segoe UI", 12), width=25, bg=COLORS["input_bg"], fg=COLORS["text_light"], insertbackground=COLORS["text_light"], relief="flat")
        self.menu_name.pack(side="left", ipady=8, padx=(0, 20))

        tk.Label(row1, text="Price (Rs.):", font=("Segoe UI", 11, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="left", padx=(0, 10))
        
        self.menu_price = tk.Entry(row1, font=("Segoe UI", 12), width=12, bg=COLORS["input_bg"], fg=COLORS["success_light"], insertbackground=COLORS["text_light"], relief="flat")
        self.menu_price.pack(side="left", ipady=8)

        # Buttons row
        btn_row = tk.Frame(form, bg=COLORS["card_bg"])
        btn_row.pack(fill="x", pady=(15, 5))
        
        ModernButton(btn_row, text="➕ Add Item", command=self.add_menu, style="success", width=12).pack(side="left", padx=5)
        ModernButton(btn_row, text="✏️ Update", command=self.update_menu, style="info", width=12).pack(side="left", padx=5)
        ModernButton(btn_row, text="🗑️ Delete", command=self.delete_menu, style="secondary", width=12).pack(side="left", padx=5)

        # Menu list
        list_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        self.menu_tree = ttk.Treeview(
            list_frame, 
            columns=("ID", "Name", "Price"), 
            show="headings",
            style="Custom.Treeview"
        )
        
        self.menu_tree.heading("ID", text="ID")
        self.menu_tree.heading("Name", text="Item Name")
        self.menu_tree.heading("Price", text="Price")
        
        self.menu_tree.column("ID", width=60, anchor="center")
        self.menu_tree.column("Name", width=300)
        self.menu_tree.column("Price", width=120, anchor="e")
        
        self.menu_tree.pack(fill="both", expand=True, padx=15, pady=15)
        self.menu_tree.bind("<<TreeviewSelect>>", self.fill_menu_form)
        self.load_menu_admin()

    # ---------------- CUSTOMERS PANEL ----------------
    def build_customers_panel(self):
        frame = self.customers_tab

        # Header
        header = tk.Frame(frame, bg=COLORS["bg_dark"])
        header.pack(fill="x", padx=20, pady=20)
        
        tk.Label(
            header,
            text="👥 Customer History",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_light"]
        ).pack(side="left")
        
        ModernButton(header, text="🔄 Refresh", command=self.load_customers, style="secondary", width=10).pack(side="right")

        # Summary stats
        stats_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        stats_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        stats_inner = tk.Frame(stats_frame, bg=COLORS["card_bg"])
        stats_inner.pack(fill="x", padx=20, pady=15)
        
        # Get stats
        total_customers = c.execute("SELECT COUNT(DISTINCT customer_name) FROM bills WHERE customer_name IS NOT NULL AND customer_name != ''").fetchone()[0]
        repeat_customers = c.execute("SELECT COUNT(*) FROM (SELECT customer_name FROM bills WHERE customer_name IS NOT NULL AND customer_name != '' GROUP BY customer_name HAVING COUNT(*) > 1)").fetchone()[0]
        
        for label, value, color in [
            ("Total Customers", total_customers, COLORS["info"]),
            ("Repeat Customers", repeat_customers, COLORS["success"]),
        ]:
            stat_box = tk.Frame(stats_inner, bg=COLORS["bg_light"], padx=20, pady=10)
            stat_box.pack(side="left", padx=10)
            tk.Label(stat_box, text=str(value), font=("Segoe UI", 24, "bold"), bg=COLORS["bg_light"], fg=color).pack()
            tk.Label(stat_box, text=label, font=("Segoe UI", 10), bg=COLORS["bg_light"], fg=COLORS["text_muted"]).pack()

        # Customer list
        list_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        tk.Label(
            list_frame,
            text="Customer Order History (sorted by total orders)",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"]
        ).pack(anchor="w", padx=15, pady=(15, 10))

        self.customers_tree = ttk.Treeview(
            list_frame, 
            columns=("Name", "Contact", "Orders", "TotalSpent", "LastOrder", "Items"), 
            show="headings",
            style="Custom.Treeview"
        )
        
        self.customers_tree.heading("Name", text="Customer Name")
        self.customers_tree.heading("Contact", text="Contact")
        self.customers_tree.heading("Orders", text="Orders")
        self.customers_tree.heading("TotalSpent", text="Total Spent")
        self.customers_tree.heading("LastOrder", text="Last Order")
        self.customers_tree.heading("Items", text="Frequently Ordered")
        
        self.customers_tree.column("Name", width=150)
        self.customers_tree.column("Contact", width=120)
        self.customers_tree.column("Orders", width=70, anchor="center")
        self.customers_tree.column("TotalSpent", width=120, anchor="e")
        self.customers_tree.column("LastOrder", width=100)
        self.customers_tree.column("Items", width=250)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.customers_tree.yview)
        self.customers_tree.configure(yscrollcommand=scrollbar.set)
        
        self.customers_tree.pack(side="left", fill="both", expand=True, padx=(15, 0), pady=(0, 15))
        scrollbar.pack(side="right", fill="y", pady=(0, 15), padx=(0, 15))
        
        self.load_customers()

    def load_customers(self):
        """Load customer history with order counts and items"""
        self.customers_tree.delete(*self.customers_tree.get_children())
        
        # Get customer order summary
        customers = c.execute("""
            SELECT 
                customer_name,
                customer_contact,
                COUNT(*) as order_count,
                SUM(total) as total_spent,
                MAX(date) as last_order
            FROM bills 
            WHERE customer_name IS NOT NULL AND customer_name != ''
            GROUP BY customer_name
            ORDER BY order_count DESC, total_spent DESC
        """).fetchall()
        
        for cust in customers:
            name, contact, orders, spent, last_order = cust
            
            # Get frequently ordered items for this customer
            items = c.execute("""
                SELECT bi.item_name, SUM(bi.qty) as total_qty
                FROM bill_items bi
                JOIN bills b ON bi.bill_id = b.id
                WHERE b.customer_name = ?
                GROUP BY bi.item_name
                ORDER BY total_qty DESC
                LIMIT 3
            """, (name,)).fetchall()
            
            items_str = ", ".join([f"{i[0]}({i[1]})" for i in items])
            
            last_date = last_order.split(" ")[0] if last_order else "N/A"
            
            self.customers_tree.insert("", "end", values=(
                name,
                contact or "N/A",
                orders,
                format_rs(spent),
                last_date,
                items_str or "N/A"
            ))

    # ---------------- ADMIN PANEL ----------------
    def build_admin_panel(self):
        frame = self.admin_tab

        # Header
        header = tk.Frame(frame, bg=COLORS["bg_dark"])
        header.pack(fill="x", padx=20, pady=20)
        
        tk.Label(
            header,
            text="📊 Sales Reports & Exports",
            font=("Segoe UI", 18, "bold"),
            bg=COLORS["bg_dark"],
            fg=COLORS["text_light"]
        ).pack(side="left")

        # Folder buttons
        folder_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        folder_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        folder_inner = tk.Frame(folder_frame, bg=COLORS["card_bg"])
        folder_inner.pack(fill="x", padx=15, pady=12)
        
        tk.Label(folder_inner, text="📁 Open Folders:", font=("Segoe UI", 10, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="left", padx=(0, 15))
        
        for name, path in [("Data", "data"), ("Bills", "bills"), ("Reports", "reports"), ("Exports", "exports"), ("Receipts", "receipts")]:
            tk.Button(
                folder_inner, text=name, command=lambda p=path: self.open_folder(p),
                font=("Segoe UI", 9), bg=COLORS["success"], fg="#000",
                relief="flat", cursor="hand2", padx=15, pady=4
            ).pack(side="left", padx=3)

        # Export buttons
        export_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        export_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        export_inner = tk.Frame(export_frame, bg=COLORS["card_bg"])
        export_inner.pack(fill="x", padx=15, pady=12)
        
        tk.Label(export_inner, text="📤 Generate:", font=("Segoe UI", 10, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="left", padx=(0, 15))
        
        ModernButton(export_inner, text="📋 Menu CSV", command=self.export_menu_csv, style="success", width=12).pack(side="left", padx=3)
        ModernButton(export_inner, text="🧾 Bills CSV", command=self.export_bills_csv, style="success", width=12).pack(side="left", padx=3)
        ModernButton(export_inner, text="📊 Sales Report", command=self.generate_sales_report, style="info", width=14).pack(side="left", padx=3)
        ModernButton(export_inner, text="📈 Daily Report", command=self.generate_daily_report, style="info", width=14).pack(side="left", padx=3)
        ModernButton(export_inner, text="🔄 Refresh", command=self.load_admin, style="secondary", width=10).pack(side="left", padx=3)

        # Bills list
        list_frame = tk.Frame(frame, bg=COLORS["card_bg"])
        list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        tk.Label(
            list_frame,
            text="📜 Recent Bills (Double-click to open)",
            font=("Segoe UI", 12, "bold"),
            bg=COLORS["card_bg"],
            fg=COLORS["text_light"]
        ).pack(anchor="w", padx=15, pady=(15, 10))

        self.admin_tree = ttk.Treeview(
            list_frame, 
            columns=("ID", "Customer", "Contact", "Location", "Total", "Date"), 
            show="headings",
            style="Custom.Treeview"
        )
        
        self.admin_tree.heading("ID", text="Bill #")
        self.admin_tree.heading("Customer", text="Customer")
        self.admin_tree.heading("Contact", text="Contact")
        self.admin_tree.heading("Location", text="Location")
        self.admin_tree.heading("Total", text="Total")
        self.admin_tree.heading("Date", text="Date")
        
        self.admin_tree.column("ID", width=60, anchor="center")
        self.admin_tree.column("Customer", width=140)
        self.admin_tree.column("Contact", width=110)
        self.admin_tree.column("Location", width=140)
        self.admin_tree.column("Total", width=100, anchor="e")
        self.admin_tree.column("Date", width=140)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.admin_tree.yview)
        self.admin_tree.configure(yscrollcommand=scrollbar.set)
        
        self.admin_tree.pack(side="left", fill="both", expand=True, padx=(15, 0), pady=(0, 15))
        scrollbar.pack(side="right", fill="y", pady=(0, 15), padx=(0, 15))
        
        self.admin_tree.bind("<Double-1>", self.open_bill_file)
        self.load_admin()

    # ---------------- HELPER FUNCTIONS ----------------
    def open_folder(self, folder_name):
        folder_path = FOLDERS.get(folder_name)
        if folder_path and os.path.exists(folder_path):
            os.startfile(folder_path)

    def open_bill_file(self, event):
        selected = self.admin_tree.selection()
        if selected:
            bill_id = self.admin_tree.item(selected[0])["values"][0]
            bill_id = str(bill_id).replace("#", "")
            
            result = c.execute("SELECT file_path FROM bills WHERE id=?", (bill_id,)).fetchone()
            if result and result[0] and os.path.exists(result[0]):
                webbrowser.open(result[0])
            else:
                for file in os.listdir(self.bills_path):
                    if f"bill_{bill_id}_" in file:
                        webbrowser.open(os.path.join(self.bills_path, file))
                        return
                messagebox.showinfo("Info", "Bill file not found.")

    def save_customer(self, name, contact):
        """Save or update customer in database"""
        if not name:
            return
        try:
            c.execute("INSERT OR REPLACE INTO customers (name, contact, created_date) VALUES (?, ?, ?)",
                     (name, contact, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            conn.commit()
        except:
            pass

    # ---------------- BILLING LOGIC ----------------
    def load_menu(self):
        items = [row[0] for row in c.execute("SELECT name FROM menu")]
        self.item_cb["values"] = items

    def add_to_bill(self):
        item = self.item_cb.get()
        if not item:
            messagebox.showwarning("Warning", "Please select an item!")
            return
        try:
            qty = int(self.qty_entry.get())
            if qty <= 0:
                raise ValueError
        except:
            messagebox.showwarning("Warning", "Please enter a valid quantity!")
            return
            
        result = c.execute("SELECT price FROM menu WHERE name=?", (item,)).fetchone()
        if not result:
            messagebox.showwarning("Warning", "Item not found in menu!")
            return
            
        price = result[0]
        total = qty * price
        self.bill_tree.insert("", "end", values=(item, qty, format_rs_short(price), format_rs_short(total)))
        self.items.append((item, qty, price))
        self.update_totals()
        self.qty_entry.delete(0, tk.END)
        self.qty_entry.insert(0, "1")

    def remove_bill_item(self):
        selected = self.bill_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select an item to remove!")
            return
        for sel in selected:
            self.bill_tree.delete(sel)
        self.items = []
        for row in self.bill_tree.get_children():
            vals = self.bill_tree.item(row)["values"]
            price = float(str(vals[2]).replace("Rs.", "").replace(",", ""))
            self.items.append((vals[0], int(vals[1]), price))
        self.update_totals()

    def update_totals(self):
        subtotal = sum(q * p for _, q, p in self.items)
        self.subtotal_var.set(format_rs(subtotal))
        try:
            discount = float(self.discount_entry.get())
        except:
            discount = 0
        discount_amount = subtotal * discount / 100
        self.discount_display.set(f"-{format_rs(discount_amount)}")
        final = subtotal - discount_amount
        self.final_var.set(format_rs(final))

    def generate_bill_html(self, bill_id, items, subtotal, discount_pct, discount_amt, final_total, location, date_str, customer_name, customer_contact):
        items_html = ""
        for item, qty, price in items:
            items_html += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{item}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: center;">{qty}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: right;">Rs. {price:,.2f}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: right; font-weight: bold;">Rs. {qty*price:,.2f}</td>
            </tr>
            """
        
        customer_html = ""
        if customer_name or customer_contact:
            customer_html = f"""
            <div style="background: #e3f2fd; padding: 15px; border-radius: 8px; margin: 15px 0;">
                <p style="margin: 5px 0;"><strong>👤 Customer:</strong> {customer_name or 'N/A'}</p>
                <p style="margin: 5px 0;"><strong>📞 Contact:</strong> {customer_contact or 'N/A'}</p>
            </div>
            """
        
        location_html = ""
        if location:
            location_html = f"""
            <div style="background: #e8f5e9; padding: 15px; border-radius: 8px; margin: 15px 0;">
                <strong>📍 Delivery:</strong> {location}
            </div>
            """
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Bill #{bill_id}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; background: #f5f5f5; }}
        .bill {{ background: white; padding: 30px; border-radius: 15px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; border-bottom: 3px solid #e94560; padding-bottom: 20px; margin-bottom: 20px; }}
        .header h1 {{ color: #e94560; margin: 0; font-size: 28px; }}
        .info {{ background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 15px; }}
        .info p {{ margin: 5px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th {{ background: #1a1a2e; color: white; padding: 12px; text-align: left; }}
        th:nth-child(2) {{ text-align: center; }}
        th:nth-child(3), th:nth-child(4) {{ text-align: right; }}
        .totals {{ padding: 20px; background: #f8f9fa; border-radius: 8px; }}
        .total-row {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #eee; }}
        .final {{ background: #e94560; color: white; padding: 15px; margin: 15px -20px -20px; border-radius: 0 0 8px 8px; font-size: 20px; font-weight: bold; }}
        .footer {{ text-align: center; margin-top: 30px; padding-top: 20px; border-top: 2px dashed #ddd; color: #666; }}
    </style>
</head>
<body>
    <div class="bill">
        <div class="header"><h1>☕ MINI CAFE</h1><p>Your Favorite Spot</p></div>
        <div class="info"><p><strong>📄 Bill #:</strong> {bill_id}</p><p><strong>📅 Date:</strong> {date_str}</p></div>
        {customer_html}{location_html}
        <table><thead><tr><th>Item</th><th>Qty</th><th>Price</th><th>Total</th></tr></thead><tbody>{items_html}</tbody></table>
        <div class="totals">
            <div class="total-row"><span>Subtotal:</span><span>Rs. {subtotal:,.2f}</span></div>
            <div class="total-row" style="color:#d29922;"><span>Discount ({discount_pct}%):</span><span>-Rs. {discount_amt:,.2f}</span></div>
            <div class="total-row final"><span>TOTAL:</span><span>Rs. {final_total:,.2f}</span></div>
        </div>
        <div class="footer"><p>🙏 Thank you!</p><p style="font-size:11px;color:#999;">Mini Cafe POS</p></div>
    </div>
</body>
</html>"""

    def preview_bill(self):
        if not self.items:
            messagebox.showwarning("Warning", "No items in the bill!")
            return
            
        self.update_totals()
        
        preview = tk.Toplevel(self.root)
        preview.title("Bill Preview")
        preview.geometry("420x650")
        preview.configure(bg=COLORS["bg_dark"])
        preview.resizable(False, False)
        preview.transient(self.root)
        preview.grab_set()
        
        canvas = tk.Canvas(preview, bg=COLORS["card_bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(preview, orient="vertical", command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=COLORS["card_bg"])
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw", width=400)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y")
        
        # Header
        tk.Label(scrollable, text="☕ MINI CAFE", font=("Segoe UI", 22, "bold"), bg=COLORS["card_bg"], fg=COLORS["accent"]).pack(pady=(20, 5))
        tk.Label(scrollable, text=datetime.now().strftime("%d %b %Y • %I:%M %p"), font=("Segoe UI", 10), bg=COLORS["card_bg"], fg=COLORS["text_muted"]).pack(pady=(0, 10))
        
        # Customer info
        if self.customer_name_entry.get() or self.customer_contact_entry.get():
            cust_frame = tk.Frame(scrollable, bg=COLORS["bg_light"])
            cust_frame.pack(fill="x", padx=20, pady=5)
            cust_inner = tk.Frame(cust_frame, bg=COLORS["bg_light"])
            cust_inner.pack(fill="x", padx=10, pady=8)
            if self.customer_name_entry.get():
                tk.Label(cust_inner, text=f"👤 {self.customer_name_entry.get()}", font=("Segoe UI", 11, "bold"), bg=COLORS["bg_light"], fg=COLORS["text_light"]).pack(anchor="w")
            if self.customer_contact_entry.get():
                tk.Label(cust_inner, text=f"📞 {self.customer_contact_entry.get()}", font=("Segoe UI", 10), bg=COLORS["bg_light"], fg=COLORS["text_light"]).pack(anchor="w")
        
        tk.Frame(scrollable, bg=COLORS["border"], height=1).pack(fill="x", padx=20, pady=10)
        
        # Items
        for item, qty, price in self.items:
            row = tk.Frame(scrollable, bg=COLORS["card_bg"])
            row.pack(fill="x", padx=25, pady=3)
            tk.Label(row, text=f"{item} x{qty}", font=("Segoe UI", 11), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="left")
            tk.Label(row, text=format_rs(qty * price), font=("Segoe UI", 11, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(side="right")
        
        tk.Frame(scrollable, bg=COLORS["border"], height=1).pack(fill="x", padx=20, pady=10)
        
        # Totals
        for label, var in [("Subtotal", self.subtotal_var), ("Discount", self.discount_display)]:
            row = tk.Frame(scrollable, bg=COLORS["card_bg"])
            row.pack(fill="x", padx=25, pady=2)
            tk.Label(row, text=label, font=("Segoe UI", 11), bg=COLORS["card_bg"], fg=COLORS["text_muted"]).pack(side="left")
            color = COLORS["warning"] if "Discount" in label else COLORS["text_light"]
            tk.Label(row, text=var.get(), font=("Segoe UI", 11), bg=COLORS["card_bg"], fg=color).pack(side="right")
        
        # Final total
        total_frame = tk.Frame(scrollable, bg=COLORS["accent"])
        total_frame.pack(fill="x", padx=15, pady=15)
        total_inner = tk.Frame(total_frame, bg=COLORS["accent"])
        total_inner.pack(fill="x", padx=15, pady=12)
        tk.Label(total_inner, text="TOTAL", font=("Segoe UI", 13, "bold"), bg=COLORS["accent"], fg=COLORS["text_light"]).pack(side="left")
        tk.Label(total_inner, text=self.final_var.get(), font=("Segoe UI", 18, "bold"), bg=COLORS["accent"], fg=COLORS["text_light"]).pack(side="right")
        
        # Location
        if self.location_entry.get():
            loc_frame = tk.Frame(scrollable, bg=COLORS["success"])
            loc_frame.pack(fill="x", padx=15, pady=(0, 10))
            tk.Label(loc_frame, text=f"📍 {self.location_entry.get()}", font=("Segoe UI", 11, "bold"), bg=COLORS["success"], fg="#000").pack(pady=10)
        
        tk.Label(scrollable, text="Thank you! 🙏", font=("Segoe UI", 12, "bold"), bg=COLORS["card_bg"], fg=COLORS["text_light"]).pack(pady=(10, 20))

    def save_bill(self):
        if not self.items:
            messagebox.showwarning("Warning", "No items in the bill!")
            return
            
        self.update_totals()
        
        subtotal = sum(q * p for _, q, p in self.items)
        try:
            discount_pct = float(self.discount_entry.get() or 0)
        except:
            discount_pct = 0
        discount_amt = subtotal * discount_pct / 100
        final_total = subtotal - discount_amt
        location = self.location_entry.get()
        customer_name = self.customer_name_entry.get().strip()
        customer_contact = self.customer_contact_entry.get().strip()
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Save customer
        self.save_customer(customer_name, customer_contact)
        
        c.execute("""INSERT INTO bills (total, discount, location, date, file_path, customer_name, customer_contact) 
                     VALUES (?,?,?,?,?,?,?)""",
                  (final_total, discount_pct, location, date_str, "", customer_name, customer_contact))
        bill_id = c.lastrowid

        for item, qty, price in self.items:
            c.execute("INSERT INTO bill_items (bill_id,item_name,qty,price) VALUES (?,?,?,?)",
                      (bill_id, item, qty, price))
        
        html_content = self.generate_bill_html(
            bill_id, self.items, subtotal, discount_pct, discount_amt, 
            final_total, location, datetime.now().strftime("%d %B %Y, %I:%M %p"),
            customer_name, customer_contact
        )
        
        bill_filename = f"bill_{bill_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        bill_filepath = os.path.join(self.bills_path, bill_filename)
        
        with open(bill_filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        
        c.execute("UPDATE bills SET file_path=? WHERE id=?", (bill_filepath, bill_id))
        conn.commit()

        messagebox.showinfo("Success", f"✅ Bill #{bill_id} Saved!\n\nTotal: {format_rs(final_total)}")
        
        if messagebox.askyesno("Open Bill?", "Open the bill file?"):
            webbrowser.open(bill_filepath)
        
        self.clear_bill()
        self.load_admin()
        self.load_customers()

    def print_bill(self):
        if not self.items:
            messagebox.showwarning("Warning", "No items to print!")
            return
        
        subtotal = sum(q * p for _, q, p in self.items)
        try:
            discount_pct = float(self.discount_entry.get() or 0)
        except:
            discount_pct = 0
        discount_amt = subtotal * discount_pct / 100
        final_total = subtotal - discount_amt
            
        receipt = "=" * 42 + "\n"
        receipt += "            MINI CAFE\n"
        receipt += "=" * 42 + "\n"
        receipt += f"Date: {datetime.now().strftime('%d %b %Y %I:%M %p')}\n"
        
        if self.customer_name_entry.get():
            receipt += f"Customer: {self.customer_name_entry.get()}\n"
        if self.customer_contact_entry.get():
            receipt += f"Contact: {self.customer_contact_entry.get()}\n"
        
        receipt += "-" * 42 + "\n\n"
        
        for item, qty, price in self.items:
            receipt += f"{item}\n  {qty} x Rs.{price:,.2f} = Rs.{qty*price:,.2f}\n"
        
        receipt += "\n" + "-" * 42 + "\n"
        receipt += f"Subtotal:           Rs.{subtotal:>12,.2f}\n"
        receipt += f"Discount ({discount_pct}%):     -Rs.{discount_amt:>11,.2f}\n"
        receipt += "=" * 42 + "\n"
        receipt += f"TOTAL:              Rs.{final_total:>12,.2f}\n"
        receipt += "=" * 42 + "\n"
        
        if self.location_entry.get():
            receipt += f"\nDeliver to: {self.location_entry.get()}\n"
        
        receipt += "\n        Thank you!\n"
        receipt += "=" * 42 + "\n"

        receipt_file = os.path.join(self.receipts_path, f"receipt_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        
        with open(receipt_file, "w", encoding="utf-8") as f:
            f.write(receipt)
        
        os.startfile(receipt_file, "print")
        messagebox.showinfo("Printed", f"Receipt saved to:\n{receipt_file}")

    def clear_bill(self):
        self.bill_tree.delete(*self.bill_tree.get_children())
        self.items = []
        self.customer_name_entry.delete(0, tk.END)
        self.customer_contact_entry.delete(0, tk.END)
        self.location_entry.delete(0, tk.END)
        self.discount_entry.delete(0, tk.END)
        self.discount_entry.insert(0, "0")
        self.update_totals()

    # -------- MENU ADMIN LOGIC --------
    def add_menu(self):
        name = self.menu_name.get().strip()
        price = self.menu_price.get().strip()
        
        if not name or not price:
            messagebox.showwarning("Warning", "Please fill all fields!")
            return
        
        try:
            price = float(price)
        except:
            messagebox.showwarning("Warning", "Invalid price!")
            return
            
        c.execute("INSERT INTO menu (name,price) VALUES (?,?)", (name, price))
        conn.commit()
        messagebox.showinfo("Success", f"✅ '{name}' added!")
        self.menu_name.delete(0, tk.END)
        self.menu_price.delete(0, tk.END)
        self.load_menu()
        self.load_menu_admin()

    def fill_menu_form(self, e):
        sel = self.menu_tree.selection()
        if sel:
            vals = self.menu_tree.item(sel[0])["values"]
            self.menu_name.delete(0, tk.END)
            self.menu_price.delete(0, tk.END)
            self.menu_name.insert(0, vals[1])
            price_str = str(vals[2]).replace("Rs.", "").replace(",", "").strip()
            self.menu_price.insert(0, price_str)

    def update_menu(self):
        sel = self.menu_tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Select an item first!")
            return
            
        item_id = self.menu_tree.item(sel[0])["values"][0]
        name = self.menu_name.get().strip()
        price = self.menu_price.get().strip()
        
        if not name or not price:
            messagebox.showwarning("Warning", "Please fill all fields!")
            return
            
        c.execute("UPDATE menu SET name=?, price=? WHERE id=?", (name, float(price), item_id))
        conn.commit()
        messagebox.showinfo("Success", "✅ Updated!")
        self.load_menu()
        self.load_menu_admin()

    def delete_menu(self):
        sel = self.menu_tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Select an item first!")
            return
            
        item_id = self.menu_tree.item(sel[0])["values"][0]
        item_name = self.menu_tree.item(sel[0])["values"][1]
        
        if messagebox.askyesno("Confirm", f"Delete '{item_name}'?"):
            c.execute("DELETE FROM menu WHERE id=?", (item_id,))
            conn.commit()
            messagebox.showinfo("Deleted", f"'{item_name}' removed!")
            self.menu_name.delete(0, tk.END)
            self.menu_price.delete(0, tk.END)
            self.load_menu()
            self.load_menu_admin()

    def load_menu_admin(self):
        self.menu_tree.delete(*self.menu_tree.get_children())
        for row in c.execute("SELECT * FROM menu"):
            self.menu_tree.insert("", "end", values=(row[0], row[1], format_rs(row[2])))

    # -------- ADMIN PANEL --------
    def load_admin(self):
        self.admin_tree.delete(*self.admin_tree.get_children())
        for row in c.execute("SELECT id, total, discount, location, date, customer_name, customer_contact FROM bills ORDER BY id DESC"):
            self.admin_tree.insert("", "end", values=(
                f"#{row[0]}",
                row[5] or "N/A",
                row[6] or "N/A",
                row[3] or "N/A",
                format_rs(row[1]),
                row[4]
            ))

    # -------- EXPORT FUNCTIONS --------
    def export_menu_csv(self):
        filename = f"menu_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = os.path.join(self.exports_path, filename)
        
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Item Name", "Price (Rs.)"])
            for row in c.execute("SELECT * FROM menu"):
                writer.writerow([row[0], row[1], f"Rs. {row[2]:,.2f}"])
        
        messagebox.showinfo("Success", f"✅ Menu exported!\n\n{filename}")
        if messagebox.askyesno("Open?", "Open file?"):
            os.startfile(file_path)

    def export_bills_csv(self):
        filename = f"bills_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = os.path.join(self.exports_path, filename)
        
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Bill ID", "Date", "Customer", "Contact", "Location", "Discount %", "Total (Rs.)", "Items"])
            for row in c.execute("SELECT id, date, customer_name, customer_contact, location, discount, total FROM bills ORDER BY id DESC"):
                items = c.execute("SELECT item_name, qty FROM bill_items WHERE bill_id=?", (row[0],)).fetchall()
                items_str = "; ".join([f"{i[0]} x{i[1]}" for i in items])
                writer.writerow([row[0], row[1], row[2] or "", row[3] or "", row[4] or "", f"{row[5]}%", f"Rs. {row[6]:,.2f}", items_str])
        
        messagebox.showinfo("Success", f"✅ Bills exported!\n\n{filename}")
        if messagebox.askyesno("Open?", "Open file?"):
            os.startfile(file_path)

    def generate_sales_report(self):
        filename = f"sales_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = os.path.join(self.reports_path, filename)
        
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            
            writer.writerow(["MINI CAFE - SALES REPORT"])
            writer.writerow(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
            writer.writerow([])
            
            total_sales = c.execute("SELECT SUM(total), COUNT(*), AVG(total) FROM bills").fetchone()
            writer.writerow(["=== SUMMARY ==="])
            writer.writerow(["Total Revenue", f"Rs. {total_sales[0] or 0:,.2f}"])
            writer.writerow(["Total Orders", total_sales[1] or 0])
            writer.writerow(["Average Order", f"Rs. {total_sales[2] or 0:,.2f}"])
            writer.writerow([])
            
            writer.writerow(["=== TOP ITEMS ==="])
            writer.writerow(["Item", "Qty Sold", "Revenue"])
            for row in c.execute("SELECT item_name, SUM(qty), SUM(qty * price) FROM bill_items GROUP BY item_name ORDER BY SUM(qty) DESC"):
                writer.writerow([row[0], row[1], f"Rs. {row[2]:,.2f}"])
            
            writer.writerow([])
            writer.writerow(["=== TOP CUSTOMERS ==="])
            writer.writerow(["Customer", "Orders", "Total Spent"])
            for row in c.execute("SELECT customer_name, COUNT(*), SUM(total) FROM bills WHERE customer_name != '' GROUP BY customer_name ORDER BY SUM(total) DESC LIMIT 10"):
                writer.writerow([row[0], row[1], f"Rs. {row[2]:,.2f}"])
        
        messagebox.showinfo("Success", f"✅ Sales report created!\n\n{filename}")
        if messagebox.askyesno("Open?", "Open file?"):
            os.startfile(file_path)

    def generate_daily_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        filename = f"daily_{today}_{datetime.now().strftime('%H%M%S')}.csv"
        file_path = os.path.join(self.reports_path, filename)
        
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            
            writer.writerow(["MINI CAFE - DAILY REPORT"])
            writer.writerow([f"Date: {datetime.now().strftime('%d %B %Y')}"])
            writer.writerow([])
            
            stats = c.execute("SELECT SUM(total), COUNT(*), AVG(total) FROM bills WHERE DATE(date) = DATE('now', 'localtime')").fetchone()
            
            writer.writerow(["=== TODAY'S SUMMARY ==="])
            writer.writerow(["Total Sales", f"Rs. {stats[0] or 0:,.2f}"])
            writer.writerow(["Orders", stats[1] or 0])
            writer.writerow(["Average", f"Rs. {stats[2] or 0:,.2f}"])
            writer.writerow([])
            
            writer.writerow(["=== TODAY'S ORDERS ==="])
            writer.writerow(["Bill #", "Time", "Customer", "Total"])
            for row in c.execute("SELECT id, TIME(date), customer_name, total FROM bills WHERE DATE(date) = DATE('now', 'localtime') ORDER BY date DESC"):
                writer.writerow([row[0], row[1], row[2] or "N/A", f"Rs. {row[3]:,.2f}"])
        
        messagebox.showinfo("Success", f"✅ Daily report created!\n\n{filename}")
        if messagebox.askyesno("Open?", "Open file?"):
            os.startfile(file_path)


# ---------------- MAIN ----------------
if __name__ == "__main__":
    root = tk.Tk()
    app = CafePOS(root)
    root.mainloop()
    conn.close()
