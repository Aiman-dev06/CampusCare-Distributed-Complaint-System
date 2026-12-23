import tkinter as tk
from tkinter import ttk, messagebox
import uuid
import psycopg

from config import DATABASES, get_connection_string
from auth import login_user, create_user
from database import add_complaint
from distributed_queries import (
    get_all_distributed_complaints,
    get_campus_complaint_counts,
    get_status_wise_counts,
    get_pending_events,
)

# -------------------- THEME --------------------
BG = "#F4F7FA"
WHITE = "#FFFFFF"
NAVY = "#15263D"
BLUE = "#087E8B"
BLUE_DARK = "#066570"
TEXT = "#263746"
MUTED = "#71808F"
BORDER = "#E1E8EE"
GREEN = "#21865B"


class ComplaintApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CampusCare | University Complaint Management")
        self.root.geometry("1100x720")
        self.root.minsize(940, 620)
        self.root.configure(bg=BG)
        self.user = None
        self.complaints = []

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(
            "Treeview", background=WHITE, foreground=TEXT,
            rowheight=34, fieldbackground=WHITE, borderwidth=0,
            font=("Segoe UI", 10)
        )
        self.style.configure(
            "Treeview.Heading", background="#E8EEF7", foreground=NAVY,
            font=("Segoe UI", 10, "bold"), padding=(8, 10), relief="flat"
        )
        self.style.map(
            "Treeview", background=[("selected", "#DCE9FA")],
            foreground=[("selected", NAVY)]
        )
        self.style.configure("TCombobox", padding=7, font=("Segoe UI", 10))
        self.show_login()

    # -------------------- COMMON UI --------------------
    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def connect_main(self):
        return psycopg.connect(get_connection_string(DATABASES["MAIN"]))

    def make_button(self, parent, text, command, primary=True, width=None):
        return tk.Button(
            parent, text=text, command=command,
            font=("Segoe UI", 10, "bold"),
            bg=BLUE if primary else "#E9EEF5",
            fg=WHITE if primary else NAVY,
            activebackground=BLUE_DARK if primary else "#DCE5F0",
            activeforeground=WHITE if primary else NAVY,
            relief="flat", bd=0, cursor="hand2",
            padx=18, pady=11, width=width
        )

    def content_card(self, parent, padx=28, pady=24):
        return tk.Frame(
            parent, bg=WHITE, highlightbackground=BORDER,
            highlightthickness=1, padx=padx, pady=pady
        )

    def dashboard_shell(self, title, subtitle):
        self.clear()
        top = tk.Frame(self.root, bg=WHITE, height=76)
        top.pack(fill="x")
        top.pack_propagate(False)

        left = tk.Frame(top, bg=WHITE)
        left.pack(side="left", padx=30, pady=13)
        tk.Label(left, text="CAMPUSCARE", font=("Segoe UI", 10, "bold"),
                 fg=BLUE, bg=WHITE).pack(anchor="w")
        tk.Label(left, text=title, font=("Segoe UI", 20, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")

        right = tk.Frame(top, bg=WHITE)
        right.pack(side="right", padx=28)
        tk.Label(right, text=self.user["full_name"],
                 font=("Segoe UI", 10, "bold"), fg=TEXT, bg=WHITE).pack(anchor="e")
        tk.Label(right, text=f'{self.user["role"].title()}  •  {self.user["campus"]}',
                 font=("Segoe UI", 9), fg=MUTED, bg=WHITE).pack(anchor="e")

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True, padx=34, pady=28)
        tk.Label(body, text=subtitle, font=("Segoe UI", 11),
                 fg=MUTED, bg=BG).pack(anchor="w", pady=(0, 18))
        return body

    def logout_button(self, parent):
        self.make_button(parent, "Logout", self.show_login, primary=False).pack(
            side="bottom", pady=22
        )

    def field_label(self, parent, text):
        tk.Label(parent, text=text, font=("Segoe UI", 10, "bold"),
                 fg=TEXT, bg=WHITE).pack(anchor="w", pady=(12, 5))

    def make_entry(self, parent, show=None):
        entry = tk.Entry(
            parent, font=("Segoe UI", 11), relief="flat",
            bg="#F7F9FC", fg=TEXT, insertbackground=TEXT,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=BLUE, show=show
        )
        entry.pack(fill="x", ipady=10)
        return entry

    def open_table_window(self, title, geometry="900x500"):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry(geometry)
        window.minsize(760, 380)
        window.configure(bg=BG)
        return window

    def make_tree(self, parent, columns, headings, widths):
        wrapper = tk.Frame(parent, bg=WHITE)
        wrapper.pack(fill="both", expand=True, padx=18, pady=12)
        tree = ttk.Treeview(wrapper, columns=columns, show="headings")
        for col, heading, width in zip(columns, headings, widths):
            tree.heading(col, text=heading)
            tree.column(col, width=width, minwidth=65, anchor="w")
        yscroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(wrapper, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        wrapper.rowconfigure(0, weight=1)
        wrapper.columnconfigure(0, weight=1)
        return tree

    # -------------------- LOGIN / REGISTRATION --------------------
    def show_login(self):
        self.user = None
        self.clear()
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True)

        left = tk.Frame(outer, bg=NAVY, width=470)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        brand_row = tk.Frame(left, bg=NAVY)
        brand_row.pack(anchor="w", padx=48, pady=(42, 0))
        logo = tk.Canvas(brand_row, width=46, height=46, bg=NAVY, highlightthickness=0)
        logo.pack(side="left")
        logo.create_oval(3, 3, 43, 43, fill=BLUE, outline=BLUE)
        logo.create_text(23, 23, text="C", fill=WHITE, font=("Segoe UI", 19, "bold"))
        tk.Label(brand_row, text="CAMPUSCARE", font=("Segoe UI", 14, "bold"),
                 fg=WHITE, bg=NAVY).pack(side="left", padx=12)

        tk.Label(left, text="A better way\nto be heard.",
                 font=("Segoe UI", 31, "bold"), fg=WHITE, bg=NAVY,
                 justify="left", anchor="w").pack(anchor="w", padx=48, pady=(92, 12))
        tk.Label(left,
                 text="One place to raise concerns, follow progress,\nand stay connected with your university.",
                 font=("Segoe UI", 11), fg="#C5D2E0", bg=NAVY,
                 justify="left", anchor="w").pack(anchor="w", padx=50)

        feature_box = tk.Frame(left, bg=NAVY)
        feature_box.pack(anchor="w", padx=48, pady=(55, 0))
        for number, label in [
            ("01", "Submit complaints easily"),
            ("02", "Track every update"),
            ("03", "Get support from your campus team"),
        ]:
            line = tk.Frame(feature_box, bg=NAVY)
            line.pack(anchor="w", pady=9)
            tk.Label(line, text=number, font=("Segoe UI", 9, "bold"),
                     fg="#75D0D0", bg="#203B56", padx=9, pady=6).pack(side="left")
            tk.Label(line, text=label, font=("Segoe UI", 10, "bold"),
                     fg="#E2EAF2", bg=NAVY).pack(side="left", padx=13)

        tk.Label(left, text="DISTRIBUTED UNIVERSITY COMPLAINT SYSTEM",
                 font=("Segoe UI", 8, "bold"), fg="#91A8BE",
                 bg=NAVY).pack(side="bottom", anchor="w", padx=48, pady=32)

        right = tk.Frame(outer, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="STUDENT  /  STAFF  /  ADMIN",
                 font=("Segoe UI", 9, "bold"), fg=MUTED, bg=BG).pack(
                     anchor="e", padx=35, pady=(25, 0)
                 )

        card = tk.Frame(right, bg=WHITE, padx=42, pady=30,
                        highlightbackground=BORDER, highlightthickness=1)
        card.place(relx=0.5, rely=0.49, anchor="center", width=490, height=560)

        tk.Label(card, text="Welcome back", font=("Segoe UI", 26, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card, text="Enter your account details to sign in.",
                 font=("Segoe UI", 10), fg=MUTED, bg=WHITE).pack(
                     anchor="w", pady=(7, 22)
                 )

        self.field_label(card, "USERNAME")
        self.username = tk.Entry(
            card, font=("Segoe UI", 11), relief="flat", bg="#F5F8FA",
            fg=TEXT, insertbackground=TEXT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BLUE
        )
        self.username.pack(fill="x", ipady=12)

        self.field_label(card, "PASSWORD")
        self.password = tk.Entry(
            card, font=("Segoe UI", 11), relief="flat", bg="#F5F8FA",
            fg=TEXT, insertbackground=TEXT, highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=BLUE, show="●"
        )
        self.password.pack(fill="x", ipady=12)
        self.username.bind("<Return>", lambda event: self.password.focus_set())
        self.password.bind("<Return>", lambda event: self.login())

        self.make_button(card, "SIGN IN  →", self.login).pack(
            fill="x", pady=(28, 16), ipady=3
        )
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x", pady=(5, 16))
        tk.Label(card, text="New to CampusCare?", font=("Segoe UI", 10),
                 fg=MUTED, bg=WHITE).pack()

        register_button = tk.Button(
            card, text="CREATE A STUDENT ACCOUNT", command=self.register_student,
            font=("Segoe UI", 10, "bold"), bg="#EAF5F6", fg=BLUE,
            activebackground="#D8EEEE", activeforeground=BLUE_DARK,
            relief="flat", bd=0, cursor="hand2", padx=15, pady=12
        )
        register_button.pack(fill="x", pady=(12, 0))
        register_button.bind("<Enter>", lambda event: register_button.configure(bg="#D8EEEE"))
        register_button.bind("<Leave>", lambda event: register_button.configure(bg="#EAF5F6"))
        tk.Label(right, text="CampusCare  •  Your concerns matter",
                 font=("Segoe UI", 9), fg=MUTED, bg=BG).pack(side="bottom", pady=18)
        self.username.focus_set()

    def login(self):
        username = self.username.get().strip()
        password = self.password.get()
        if not username or not password:
            messagebox.showwarning("Missing information", "Enter username and password.")
            return
        try:
            user = login_user(username, password)
        except Exception as error:
            messagebox.showerror("Login Error", str(error))
            return
        if not user:
            messagebox.showerror("Login Failed", "Invalid username or password.")
            return
        self.user = user
        if user["role"] == "admin":
            self.admin_dashboard()
        elif user["role"] == "student":
            self.student_dashboard()
        elif user["role"] == "staff":
            self.staff_dashboard()
        else:
            messagebox.showerror("Login Error", "Unknown user role.")

    def register_student(self):
        window = self.open_table_window("Student Registration", "520x590")
        window.transient(self.root)
        window.grab_set()
        card = tk.Frame(window, bg=WHITE, padx=32, pady=24)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(card, text="Create Student Account", font=("Segoe UI", 19, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card, text="Enter your details to register.", font=("Segoe UI", 10),
                 fg=MUTED, bg=WHITE).pack(anchor="w", pady=(4, 8))
        self.field_label(card, "Full Name")
        name = self.make_entry(card)
        self.field_label(card, "Username")
        username = self.make_entry(card)
        self.field_label(card, "Password")
        password = self.make_entry(card, show="*")
        self.field_label(card, "Campus")
        campus = ttk.Combobox(card, values=["MAIN", "SUB_A", "SUB_B"],
                              state="readonly", font=("Segoe UI", 10))
        campus.pack(fill="x", ipady=5)
        campus.set("SUB_A")

        def save():
            n, u, p, c = name.get().strip(), username.get().strip(), password.get(), campus.get()
            if not n or not u or not p:
                messagebox.showwarning("Missing information", "Please complete all fields.", parent=window)
                return
            if len(p) < 6:
                messagebox.showwarning("Password", "Password must contain at least 6 characters.", parent=window)
                return
            try:
                if create_user(n, u, p, "student", c):
                    messagebox.showinfo("Success", "Student registered successfully!", parent=window)
                    window.destroy()
                else:
                    messagebox.showerror("Registration Failed", "Username may already exist.", parent=window)
            except Exception as error:
                messagebox.showerror("Registration Error", str(error), parent=window)

        self.make_button(card, "Create Account", save).pack(fill="x", pady=(25, 8))
        self.make_button(card, "Cancel", window.destroy, primary=False).pack(fill="x")

    # -------------------- STUDENT --------------------
    def student_dashboard(self):
        body = self.dashboard_shell(
            "Student Dashboard",
            "Submit a new complaint or follow the progress of an existing one."
        )
        card = self.content_card(body, padx=30, pady=28)
        card.pack(fill="x")
        tk.Label(card, text="How can we help?", font=("Segoe UI", 18, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card, text="Choose an action below to get started.",
                 font=("Segoe UI", 10), fg=MUTED, bg=WHITE).pack(anchor="w", pady=(5, 20))
        actions = tk.Frame(card, bg=WHITE)
        actions.pack(fill="x")

        submit_card = tk.Frame(actions, bg="#F3F7FD", padx=22, pady=22)
        submit_card.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(submit_card, text="＋", font=("Segoe UI", 24, "bold"),
                 fg=BLUE, bg="#F3F7FD").pack(anchor="w")
        tk.Label(submit_card, text="Submit Complaint", font=("Segoe UI", 13, "bold"),
                 fg=NAVY, bg="#F3F7FD").pack(anchor="w")
        tk.Label(submit_card, text="Report an issue to the university.",
                 font=("Segoe UI", 9), fg=MUTED, bg="#F3F7FD").pack(anchor="w", pady=5)
        self.make_button(submit_card, "Create Complaint", self.submit_complaint_window).pack(anchor="w", pady=(12, 0))

        track_card = tk.Frame(actions, bg="#F4F8F6", padx=22, pady=22)
        track_card.pack(side="left", fill="both", expand=True, padx=(10, 0))
        tk.Label(track_card, text="◎", font=("Segoe UI", 24, "bold"),
                 fg=GREEN, bg="#F4F8F6").pack(anchor="w")
        tk.Label(track_card, text="Track Complaints", font=("Segoe UI", 13, "bold"),
                 fg=NAVY, bg="#F4F8F6").pack(anchor="w")
        tk.Label(track_card, text="Check the latest complaint status.",
                 font=("Segoe UI", 9), fg=MUTED, bg="#F4F8F6").pack(anchor="w", pady=5)
        self.make_button(track_card, "Track My Complaints", self.track_complaints,
                         primary=False).pack(anchor="w", pady=(12, 0))
        self.logout_button(body)

    def submit_complaint_window(self):
        window = self.open_table_window("Submit New Complaint", "620x570")
        window.transient(self.root)
        window.grab_set()
        card = tk.Frame(window, bg=WHITE, padx=32, pady=25)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(card, text="Submit a Complaint", font=("Segoe UI", 20, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card, text=f'Campus: {self.user["campus"]}',
                 font=("Segoe UI", 10, "bold"), fg=BLUE, bg=WHITE).pack(anchor="w", pady=(5, 10))
        self.field_label(card, "Complaint Subject")
        subject = self.make_entry(card)
        self.field_label(card, "Complaint Description")
        description = tk.Text(card, height=8, font=("Segoe UI", 10), wrap="word",
                              relief="flat", bg="#F7F9FC", fg=TEXT,
                              highlightthickness=1, highlightbackground=BORDER,
                              highlightcolor=BLUE)
        description.pack(fill="both", expand=True, pady=(0, 12))

        def submit():
            title = subject.get().strip()
            details = description.get("1.0", "end").strip()
            if not title or not details:
                messagebox.showwarning("Missing information", "Enter both subject and description.", parent=window)
                return
            complaint = {
                "complaint_id": str(uuid.uuid4()),
                "student_name": self.user["full_name"],
                "student_username": self.user["username"],
                "campus": self.user["campus"],
                "subject": title,
                "description": details
            }
            if self.user["campus"] == "MAIN":
                connection = None
                try:
                    connection = self.connect_main()
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO complaint_replica (
                                complaint_id, student_name, student_username,
                                campus, subject, description, status,
                                created_at, updated_at, replicated_at
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, 'Submitted',
                                    CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                            """,
                            (complaint["complaint_id"], complaint["student_name"],
                             complaint["student_username"], "MAIN", title, details)
                        )
                    connection.commit()
                    result = True
                except Exception as error:
                    if connection:
                        connection.rollback()
                    messagebox.showerror("Database Error", str(error), parent=window)
                    result = False
                finally:
                    if connection:
                        connection.close()
            else:
                try:
                    result = add_complaint(complaint)
                except Exception as error:
                    messagebox.showerror("Database Error", str(error), parent=window)
                    result = False

            if result:
                messagebox.showinfo("Complaint Submitted", "Your complaint has been submitted successfully.", parent=window)
                window.destroy()
            else:
                messagebox.showerror("Submission Failed", "The complaint could not be submitted.", parent=window)

        self.make_button(card, "Submit Complaint", submit).pack(fill="x", pady=(8, 0))

    def track_complaints(self):
        connection = None
        try:
            connection = self.connect_main()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT complaint_id, subject, status, campus
                    FROM complaint_replica
                    WHERE student_username = %s
                    ORDER BY created_at DESC
                    """,
                    (self.user["username"],)
                )
                rows = cursor.fetchall()

            window = self.open_table_window("My Complaints", "900x470")
            tk.Label(window, text="My Complaints", font=("Segoe UI", 18, "bold"),
                     fg=NAVY, bg=BG).pack(anchor="w", padx=22, pady=(18, 0))
            tk.Label(window, text="Select a row to view its complaint ID and current status.",
                     font=("Segoe UI", 9), fg=MUTED, bg=BG).pack(anchor="w", padx=22, pady=4)
            tree = self.make_tree(window, ("ID", "Subject", "Status", "Campus"),
                                  ("Complaint ID", "Subject", "Current Status", "Campus"),
                                  (270, 270, 140, 100))
            for row in rows:
                tree.insert("", "end", values=row)
            if not rows:
                tk.Label(window, text="No complaints submitted yet.", bg=BG,
                         fg=MUTED, font=("Segoe UI", 11)).pack(pady=8)
        except Exception as error:
            messagebox.showerror("Error", str(error))
        finally:
            if connection:
                connection.close()

    # -------------------- ADMIN --------------------
    def admin_dashboard(self):
        body = self.dashboard_shell(
            "Admin Dashboard",
            "Manage student complaints, support staff and distributed campus reports."
        )
        cards = tk.Frame(body, bg=BG)
        cards.pack(fill="x")

        card_data = [
            ("Complaint Management",
             "Review complaints, assign staff and update records.",
             self.admin_complaints, "View All Complaints"),
            ("Staff Management",
             "Register a staff member for a campus.",
             self.add_staff, "Add Staff Member"),
            ("Distributed Reports",
             "View combined complaint data from all three campus databases.",
             self.distributed_reports, "Open Distributed Reports"),
        ]

        for title, desc, action, label in card_data:
            card = self.content_card(cards, padx=18, pady=22)
            card.pack(side="left", fill="both", expand=True, padx=6)
            tk.Label(card, text=title, font=("Segoe UI", 14, "bold"),
                     fg=NAVY, bg=WHITE).pack(anchor="w")
            tk.Label(card, text=desc, font=("Segoe UI", 9), fg=MUTED,
                     bg=WHITE, wraplength=250, justify="left").pack(anchor="w", pady=12)
            self.make_button(card, label, action).pack(anchor="w", pady=(8, 0))
        self.logout_button(body)

    # -------------------- DISTRIBUTED REPORTS --------------------
    def distributed_reports(self):
        window = self.open_table_window("CampusCare | Distributed Reports", "650x470")
        tk.Label(window, text="Distributed Database Reports",
                 font=("Segoe UI", 19, "bold"), fg=NAVY, bg=BG).pack(
                     anchor="w", padx=25, pady=(22, 5)
                 )
        tk.Label(window,
                 text="Select a report to retrieve information from the campus databases.",
                 font=("Segoe UI", 10), fg=MUTED, bg=BG).pack(
                     anchor="w", padx=25, pady=(0, 15)
                 )
        reports = [
            ("All Campus Complaints", "complaints"),
            ("Campus-wise Complaint Count", "campus_count"),
            ("Status-wise Complaint Count", "status_count"),
            ("Pending Synchronization Events", "pending"),
        ]
        for label, report_type in reports:
            self.make_button(
                window, label,
                lambda selected=report_type: self.show_distributed_report(selected)
            ).pack(fill="x", padx=25, pady=7)

    def show_distributed_report(self, report_type):
        try:
            if report_type == "complaints":
                rows = get_all_distributed_complaints()
                columns = ("complaint_id", "student_name", "campus", "subject", "status", "source_database")
                headings = ("Complaint ID", "Student", "Campus", "Subject", "Status", "Source Database")
                widths = (220, 130, 80, 220, 110, 170)
                title = "All Campus Complaints"
            elif report_type == "campus_count":
                rows = get_campus_complaint_counts()
                columns = ("campus", "database", "total_complaints")
                headings = ("Campus", "Database", "Total Complaints")
                widths = (140, 260, 170)
                title = "Campus-wise Complaint Count"
            elif report_type == "status_count":
                rows = get_status_wise_counts()
                columns = ("campus", "status", "total")
                headings = ("Campus", "Status", "Total Complaints")
                widths = (160, 220, 180)
                title = "Status-wise Complaint Count"
            elif report_type == "pending":
                rows = get_pending_events()
                columns = ("campus", "event_id", "complaint_id", "event_type", "attempts", "last_error")
                headings = ("Campus", "Event ID", "Complaint ID", "Event Type", "Attempts", "Last Error")
                widths = (90, 80, 220, 120, 80, 220)
                title = "Pending Synchronization Events"
            else:
                return

            window = self.open_table_window(title, "1100x550")
            tk.Label(window, text=title, font=("Segoe UI", 19, "bold"),
                     fg=NAVY, bg=BG).pack(anchor="w", padx=22, pady=(18, 0))
            tk.Label(window, text=f"Records found: {len(rows)}",
                     font=("Segoe UI", 10), fg=MUTED, bg=BG).pack(
                         anchor="w", padx=22, pady=5
                     )
            tree = self.make_tree(window, columns, headings, widths)
            for row in rows:
                tree.insert("", "end", values=tuple(row.get(col, "") for col in columns))
            if not rows:
                tk.Label(window, text="No records found.", font=("Segoe UI", 11),
                         fg=MUTED, bg=BG).pack(pady=10)
        except Exception as error:
            messagebox.showerror("Distributed Report Error", str(error))

    def add_staff(self):
        window = self.open_table_window("Add Staff Member", "540x610")
        window.transient(self.root)
        window.grab_set()
        card = tk.Frame(window, bg=WHITE, padx=32, pady=24)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(card, text="Register Staff Member", font=("Segoe UI", 19, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card, text="Create the staff login and campus assignment.",
                 font=("Segoe UI", 10), fg=MUTED, bg=WHITE).pack(anchor="w", pady=(4, 8))
        self.field_label(card, "Full Name")
        name = self.make_entry(card)
        self.field_label(card, "Username")
        username = self.make_entry(card)
        self.field_label(card, "Password")
        password = self.make_entry(card, show="*")
        self.field_label(card, "Campus")
        campus = ttk.Combobox(card, values=["MAIN", "SUB_A", "SUB_B"],
                              state="readonly", font=("Segoe UI", 10))
        campus.pack(fill="x", ipady=5)
        campus.set("SUB_A")
        self.field_label(card, "Department")
        department = self.make_entry(card)

        def save():
            n, u, p = name.get().strip(), username.get().strip(), password.get()
            c, d = campus.get(), department.get().strip()
            if not all([n, u, p, c, d]):
                messagebox.showwarning("Missing information", "Please complete all fields.", parent=window)
                return
            if len(p) < 6:
                messagebox.showwarning("Password", "Password must contain at least 6 characters.", parent=window)
                return
            connection = None
            try:
                if not create_user(n, u, p, "staff", c):
                    messagebox.showerror("Registration Failed",
                                         "Could not create staff login. Username may already exist.",
                                         parent=window)
                    return
                connection = self.connect_main()
                with connection.cursor() as cursor:
                    cursor.execute(
                        """INSERT INTO staff (full_name, username, campus, department)
                           VALUES (%s, %s, %s, %s)""",
                        (n, u, c, d)
                    )
                connection.commit()
                messagebox.showinfo("Success", "Staff member added successfully!", parent=window)
                window.destroy()
            except Exception as error:
                if connection:
                    connection.rollback()
                messagebox.showerror("Staff Registration Error", str(error), parent=window)
            finally:
                if connection:
                    connection.close()

        self.make_button(card, "Save Staff Member", save).pack(fill="x", pady=(22, 8))
        self.make_button(card, "Cancel", window.destroy, primary=False).pack(fill="x")

    def admin_complaints(self):
        connection = None
        try:
            connection = self.connect_main()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT complaint_id, student_name, campus, subject, status, assigned_staff_id
                    FROM complaint_replica
                    ORDER BY created_at DESC
                    """
                )
                self.complaints = cursor.fetchall()
                cursor.execute("SELECT staff_id, full_name, campus FROM staff ORDER BY full_name")
                staff_rows = cursor.fetchall()

            window = self.open_table_window("Complaint Management", "1050x650")
            tk.Label(window, text="All Complaints", font=("Segoe UI", 19, "bold"),
                     fg=NAVY, bg=BG).pack(anchor="w", padx=22, pady=(16, 0))
            tk.Label(window,
                     text="Select a complaint, choose a staff member from the same campus, and set its status.",
                     font=("Segoe UI", 9), fg=MUTED, bg=BG).pack(anchor="w", padx=22, pady=4)
            tree = self.make_tree(
                window, ("ID", "Student", "Campus", "Subject", "Status", "Staff"),
                ("Complaint ID", "Student", "Campus", "Subject", "Status", "Staff ID"),
                (220, 130, 90, 240, 120, 80)
            )
            for row in self.complaints:
                tree.insert("", "end", values=row)

            controls = tk.Frame(window, bg=WHITE, padx=20, pady=15,
                                highlightbackground=BORDER, highlightthickness=1)
            controls.pack(fill="x", padx=18, pady=(0, 18))
            tk.Label(controls, text="Assign to Staff", bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 10))
            staff_options = {f"{r[0]} - {r[1]} ({r[2]})": r[0] for r in staff_rows}
            staff_combo = ttk.Combobox(controls, values=list(staff_options),
                                       state="readonly", width=34)
            staff_combo.grid(row=1, column=0, padx=(0, 18), pady=7, sticky="w")
            tk.Label(controls, text="Complaint Status", bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w")
            status_combo = ttk.Combobox(
                controls, values=["Submitted", "Assigned", "In Progress", "Resolved"],
                state="readonly", width=20
            )
            status_combo.grid(row=1, column=1, padx=(0, 18), pady=7, sticky="w")
            status_combo.set("Assigned")

            def update():
                selected = tree.selection()
                if not selected:
                    messagebox.showwarning("Select Complaint", "Please select a complaint first.", parent=window)
                    return
                values = tree.item(selected[0])["values"]
                complaint_id, campus = values[0], values[2]
                staff_id = staff_options.get(staff_combo.get()) if staff_combo.get() else None
                if staff_id is not None:
                    staff_record = next((r for r in staff_rows if r[0] == staff_id), None)
                    if not staff_record or staff_record[2] != campus:
                        messagebox.showerror("Campus Mismatch",
                                             "Select a staff member from the same campus as the complaint.",
                                             parent=window)
                        return
                new_status = status_combo.get()
                if new_status in ("Assigned", "In Progress") and not staff_id:
                    messagebox.showerror("Staff Required",
                                         "Select a staff member for this status.", parent=window)
                    return
                self.update_complaint(complaint_id, campus, staff_id, new_status)
                window.destroy()
                self.admin_complaints()

            self.make_button(controls, "Assign / Update Complaint", update).grid(row=1, column=2, padx=5)
        except Exception as error:
            messagebox.showerror("Error", str(error))
        finally:
            if connection:
                connection.close()

    def update_complaint(self, complaint_id, campus, staff_id, status):
        connection = None
        local_connection = None
        try:
            connection = self.connect_main()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE complaint_replica
                    SET status = %s, assigned_staff_id = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE complaint_id = %s
                    """,
                    (status, staff_id, complaint_id)
                )
                if cursor.rowcount == 0:
                    raise ValueError("Complaint record was not found.")
            connection.commit()

            if campus in ("SUB_A", "SUB_B"):
                local_connection = psycopg.connect(get_connection_string(DATABASES[campus]))
                with local_connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE complaints
                        SET status = %s, assigned_staff_id = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE complaint_id = %s
                        """,
                        (status, staff_id, complaint_id)
                    )
                local_connection.commit()

            messagebox.showinfo("Success", f"Complaint status updated to {status}.")
        except Exception as error:
            if connection:
                connection.rollback()
            if local_connection:
                local_connection.rollback()
            messagebox.showerror("Update Error", str(error))
        finally:
            if connection:
                connection.close()
            if local_connection:
                local_connection.close()

    # -------------------- STAFF --------------------
    def staff_dashboard(self):
        body = self.dashboard_shell(
            "Staff Dashboard",
            "Review the complaints assigned to you and update their progress."
        )
        card = self.content_card(body, padx=30, pady=30)
        card.pack(fill="x")
        tk.Label(card, text="Assigned Work", font=("Segoe UI", 17, "bold"),
                 fg=NAVY, bg=WHITE).pack(anchor="w")
        tk.Label(card,
                 text="Open your assigned complaints to view details and update their status.",
                 font=("Segoe UI", 10), fg=MUTED, bg=WHITE).pack(anchor="w", pady=(6, 18))
        self.make_button(card, "View Assigned Complaints", self.staff_complaints).pack(anchor="w")
        self.logout_button(body)

    def staff_complaints(self):
        connection = None
        try:
            connection = self.connect_main()
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT complaint_id, student_name, campus, subject, description, status
                    FROM complaint_replica
                    WHERE assigned_staff_id = (
                        SELECT staff_id FROM staff WHERE username = %s
                    )
                    ORDER BY created_at DESC
                    """,
                    (self.user["username"],)
                )
                rows = cursor.fetchall()

            window = self.open_table_window("Assigned Complaints", "1100x620")
            tk.Label(window, text="My Assigned Complaints", font=("Segoe UI", 19, "bold"),
                     fg=NAVY, bg=BG).pack(anchor="w", padx=22, pady=(16, 0))
            tk.Label(window, text="Select a complaint and choose its new status.",
                     font=("Segoe UI", 9), fg=MUTED, bg=BG).pack(anchor="w", padx=22, pady=4)
            tree = self.make_tree(
                window, ("ID", "Student", "Campus", "Subject", "Description", "Status"),
                ("Complaint ID", "Student", "Campus", "Subject", "Description", "Status"),
                (210, 120, 80, 190, 330, 110)
            )
            for row in rows:
                tree.insert("", "end", values=row)

            controls = tk.Frame(window, bg=WHITE, padx=18, pady=14,
                                highlightbackground=BORDER, highlightthickness=1)
            controls.pack(fill="x", padx=18, pady=(0, 18))
            tk.Label(controls, text="Update status to:", bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 12))
            status_combo = ttk.Combobox(controls, values=["In Progress", "Resolved"],
                                        state="readonly", width=20)
            status_combo.set("In Progress")
            status_combo.pack(side="left", padx=8)

            def update_status():
                selected = tree.selection()
                if not selected:
                    messagebox.showwarning("Select Complaint", "Please select a complaint first.", parent=window)
                    return
                values = tree.item(selected[0])["values"]
                staff_id = self.get_staff_id()
                if not staff_id:
                    messagebox.showerror("Staff Error", "Your staff record was not found.", parent=window)
                    return
                self.update_complaint(values[0], values[2], staff_id, status_combo.get())
                window.destroy()
                self.staff_complaints()

            self.make_button(controls, "Update Status", update_status).pack(side="left", padx=12)
            if not rows:
                tk.Label(window, text="No complaints are currently assigned to you.",
                         bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(pady=8)
        except Exception as error:
            messagebox.showerror("Error", str(error))
        finally:
            if connection:
                connection.close()

    def get_staff_id(self):
        connection = self.connect_main()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT staff_id FROM staff WHERE username = %s",
                               (self.user["username"],))
                result = cursor.fetchone()
            return result[0] if result else None
        finally:
            connection.close()


if __name__ == "__main__":
    root = tk.Tk()
    app = ComplaintApp(root)
    root.mainloop()
