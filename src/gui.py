import contextlib
import io
import os
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import main

MODES = ["Term", "Phrase", "AND", "AND NOT"]

BG = "#f4f6f9"
ACCENT = "#2f6fdf"
HEADER_BG = "#1f2a44"
MONO = ("DejaVu Sans Mono", 10)


def capture(fn, *args):
    # the engine prints its results, so grab stdout
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


class OutputTab(ttk.Frame):
    """Read-only text area with scrollbars that colors the headings the engine prints."""

    def __init__(self, parent):
        super().__init__(parent)
        self.text = tk.Text(self, font=MONO, wrap="none", relief="flat", padx=10, pady=8,
                            bg="white", fg="#1d1d1d", state="disabled")
        ys = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        xs = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.config(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        bold = MONO + ("bold",)
        self.text.tag_config("table", foreground=ACCENT, font=bold)
        self.text.tag_config("query", foreground="white", background=HEADER_BG, font=bold)
        self.text.tag_config("ranking", foreground="#0a7d32", font=bold)
        self.text.tag_config("empty", foreground="#c0392b", font=bold)

    def set(self, content):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        for line in content.splitlines():
            if line.startswith("==="):
                tag = "table"
            elif line.startswith("###"):
                tag = "query"
            elif line.startswith("Ranking:"):
                tag = "ranking"
            elif line.startswith("No matching"):
                tag = "empty"
            else:
                tag = ()
            self.text.insert("end", line + "\n", tag)
        self.text.config(state="disabled")
        self.text.yview_moveto(0)


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("PySpark Information Retrieval")
        self.geometry("1150x780")
        self.minsize(900, 550)
        self.configure(bg=BG)
        self.engine = None  # (index, stats, vs, qp) once built
        self.setup_style()

        header = tk.Frame(self, bg=HEADER_BG)
        header.pack(fill="x")
        tk.Label(header, text="Information Retrieval", bg=HEADER_BG, fg="white",
                 font=("DejaVu Sans", 16, "bold")).pack(side="left", padx=14, pady=(10, 0))
        tk.Label(header, text="Positional index with PySpark, TF-IDF and cosine ranking",
                 bg=HEADER_BG, fg="#aab4c8").pack(side="left", padx=4, pady=(14, 4))

        data = ttk.LabelFrame(self, text="Dataset", padding=8)
        data.pack(fill="x", padx=10, pady=(10, 4))
        self.folder = tk.StringVar()
        # editable: pick a domain under data/, or type a path / URL
        domains = sorted(os.path.join("data", d) for d in os.listdir("data")
                                    if os.path.isdir(os.path.join("data", d))
                                    and any(f.endswith(".txt") for f in os.listdir(os.path.join("data", d))))
        self.box = box = ttk.Combobox(data, textvariable=self.folder, values=domains)
        box.pack(side="left", fill="x", expand=True)
        box.bind("<<ComboboxSelected>>", lambda e: self.build())
        ttk.Button(data, text="Browse...", command=self.browse).pack(side="left", padx=6)
        self.build_btn = ttk.Button(data, text="Import & Build Index", style="Accent.TButton",
                                    command=self.build)
        self.build_btn.pack(side="left")

        query = ttk.LabelFrame(self, text="Query", padding=8)
        query.pack(fill="x", padx=10, pady=4)
        self.mode = tk.StringVar(value="Phrase")
        for m in MODES:
            ttk.Radiobutton(query, text=m, value=m, variable=self.mode,
                            command=self.update_mode).pack(side="left", padx=(0, 6))
        self.q1 = ttk.Entry(query, width=26)
        self.q1.pack(side="left", padx=(10, 4), fill="x", expand=True)
        self.op = ttk.Label(query, text="", width=8, anchor="center", style="Op.TLabel")
        self.op.pack(side="left")
        self.q2 = ttk.Entry(query, width=26)
        self.q2.pack(side="left", padx=4, fill="x", expand=True)
        self.search_btn = ttk.Button(query, text="Search", style="Accent.TButton",
                                     command=self.search, state="disabled")
        self.search_btn.pack(side="left", padx=(4, 0))
        self.q1.bind("<Return>", lambda e: self.search())
        self.q2.bind("<Return>", lambda e: self.search())

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=6)
        self.index_tab = OutputTab(self.tabs)
        self.tf_tab = OutputTab(self.tabs)
        self.tfidf_tab = OutputTab(self.tabs)
        self.query_tab = OutputTab(self.tabs)
        self.tabs.add(self.index_tab, text="Positional Index")
        self.tabs.add(self.tf_tab, text="TF / DF / IDF")
        self.tabs.add(self.tfidf_tab, text="TF-IDF / Lengths")
        self.tabs.add(self.query_tab, text="Query Results")

        bar = ttk.Frame(self, style="Status.TFrame", padding=(10, 4))
        bar.pack(fill="x", side="bottom")
        self.status = tk.StringVar(value="Pick a domain from the Dataset list, or browse / paste a .zip or GitHub folder URL and press Import & Build Index.")
        ttk.Label(bar, textvariable=self.status, style="Status.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=160)

        self.update_mode()

    def setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=BG, font=("DejaVu Sans", 10))
        style.configure("TLabelframe.Label", foreground=HEADER_BG, font=("DejaVu Sans", 10, "bold"))
        style.configure("TButton", padding=(10, 4))
        style.configure("TEntry", padding=(6, 4))  # same height as the buttons beside it
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton",
                  background=[("disabled", "#9db5e6"), ("active", "#2559b8")],
                  foreground=[("disabled", "#eef2fa")])
        style.configure("Op.TLabel", foreground=ACCENT, font=("DejaVu Sans", 10, "bold"))
        style.configure("TNotebook.Tab", padding=(14, 5))
        style.map("TNotebook.Tab", background=[("selected", "white")])
        style.configure("Status.TFrame", background="#e3e7ee")
        style.configure("Status.TLabel", background="#e3e7ee", foreground="#333")

    def browse(self):
        if folder := filedialog.askdirectory(initialdir=self.folder.get() or "."):
            self.folder.set(folder)

    def update_mode(self):
        # the second box and the operator only exist in AND / AND NOT mode
        if self.mode.get() in ("AND", "AND NOT"):
            self.op.config(text=self.mode.get())
            self.op.pack(side="left", before=self.search_btn)
            self.q2.pack(side="left", padx=4, fill="x", expand=True, before=self.search_btn)
        else:
            self.op.pack_forget()
            self.q2.pack_forget()

    def busy(self, on):
        if on:
            self.progress.pack(side="right")
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()
        self.build_btn.config(state="disabled" if on else "normal")
        self.box.config(state="disabled" if on else "normal")

    def build(self):
        folder = self.folder.get().strip()
        if not folder:
            self.status.set("Pick a domain from the Dataset list first.")
            return
        self.status.set(f"Building positional index of {folder} with PySpark...")
        self.busy(True)

        # Spark is slow to start, run it in a thread so the window does not freeze
        def work():
            try:
                engine = main.load(folder)
                self.after(0, self.built, engine, folder)
            except Exception as e:
                self.after(0, self.failed, e)

        threading.Thread(target=work, daemon=True).start()

    def built(self, engine, folder):
        self.engine = engine
        index, stats, vs, _ = engine
        self.busy(False)
        self.search_btn.config(state="normal")
        self.status.set(f"{folder}: {len(stats.doc_ids)} documents, {len(index)} terms. Enter a query.")

        self.index_tab.set(capture(main.positional_index.show, index))
        self.tf_tab.set(capture(stats.print_tf) + capture(stats.print_weighted_tf)
                        + capture(stats.print_df_idf))
        self.tfidf_tab.set(capture(vs.print_tf_idf) + capture(vs.print_lengths)
                           + capture(vs.print_normalized))
        self.query_tab.set("")
        self.tabs.select(self.index_tab)
        self.q1.focus_set()

    def failed(self, error):
        self.busy(False)
        self.status.set(f"Error: {error}")

    def search(self):
        if not self.engine:
            return
        qp, mode = self.engine[3], self.mode.get()
        p1, p2 = self.q1.get().strip(), self.q2.get().strip()
        if not p1 or (mode in ("AND", "AND NOT") and not p2):
            self.status.set("Enter the query text first.")
            return
        if mode == "Term" and len(p1.split()) > 1:
            self.status.set("Term mode takes one word. Use Phrase for several words.")
            return
        if mode == "AND":
            text = capture(qp.run_and, p1, p2)
        elif mode == "AND NOT":
            text = capture(qp.run_and_not, p1, p2)
        else:
            text = capture(qp.run_phrase, p1)
        self.query_tab.set(text.lstrip("\n"))
        self.tabs.select(self.query_tab)
        ranking = [line for line in text.splitlines() if line.startswith("Ranking:")]
        self.status.set(ranking[0] if ranking else "No matching documents.")


if __name__ == "__main__":
    App().mainloop()
