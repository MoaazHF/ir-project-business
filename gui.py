"""GUI version of the IR application (cover sheet bonus: dataset import, query entry, mode selection).

Usage:  python gui.py
Same engine as main.py: the index is built with PySpark from the folder you choose.
"""
import contextlib
import io
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import main

MODES = ["Term", "Phrase", "AND", "AND NOT"]


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("PySpark Information Retrieval")
        self.geometry("1100x750")
        self.engine = None  # (index, stats, vs, qp) after a successful build

        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Dataset folder:").pack(side="left")
        self.folder = tk.StringVar(value="data")
        ttk.Entry(top, textvariable=self.folder, width=60).pack(side="left", padx=4)
        ttk.Button(top, text="Browse…", command=self.browse).pack(side="left")
        self.build_btn = ttk.Button(top, text="Import & Build Index", command=self.build)
        self.build_btn.pack(side="left", padx=4)
        self.tables_btn = ttk.Button(top, text="Show Tables", command=self.show_tables, state="disabled")
        self.tables_btn.pack(side="left")

        q = ttk.Frame(self, padding=(8, 0, 8, 8))
        q.pack(fill="x")
        ttk.Label(q, text="Mode:").pack(side="left")
        self.mode = tk.StringVar(value="Phrase")
        for m in MODES:
            ttk.Radiobutton(q, text=m, value=m, variable=self.mode, command=self.update_mode).pack(side="left")
        self.q1 = ttk.Entry(q, width=28)
        self.q1.pack(side="left", padx=(12, 4))
        self.op = ttk.Label(q, text="", width=8, anchor="center")
        self.op.pack(side="left")
        self.q2 = ttk.Entry(q, width=28)
        self.q2.pack(side="left", padx=4)
        self.search_btn = ttk.Button(q, text="Search", command=self.search, state="disabled")
        self.search_btn.pack(side="left", padx=4)
        self.q1.bind("<Return>", lambda e: self.search())
        self.q2.bind("<Return>", lambda e: self.search())

        self.status = tk.StringVar(value="Choose a folder of .txt files and press “Import & Build Index”.")
        ttk.Label(self, textvariable=self.status, padding=(8, 0)).pack(fill="x")
        self.out = tk.Text(self, font=("Courier", 10), wrap="none")
        self.out.pack(fill="both", expand=True, padx=8, pady=8)
        self.update_mode()

    def browse(self):
        if folder := filedialog.askdirectory(initialdir=self.folder.get() or "."):
            self.folder.set(folder)

    def update_mode(self):
        two = self.mode.get() in ("AND", "AND NOT")
        self.op.config(text=self.mode.get() if two else "")
        self.q2.config(state="normal" if two else "disabled")

    def show(self, text):
        self.out.delete("1.0", "end")
        self.out.insert("end", text)

    def capture(self, fn, *args):
        """Run a printing function and return what it printed."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fn(*args)
        return buf.getvalue()

    def build(self):
        folder = self.folder.get()
        self.status.set(f"Building positional index of {folder} with PySpark…")
        self.build_btn.config(state="disabled")

        def work():  # Spark runs in a thread so the window stays responsive
            try:
                engine = main.load(folder)
                self.after(0, self.built, engine, folder)
            except Exception as e:
                self.after(0, self.failed, e)

        threading.Thread(target=work, daemon=True).start()

    def built(self, engine, folder):
        self.engine = engine
        index, stats, _, _ = engine
        self.status.set(f"{folder}: {len(stats.doc_ids)} documents, {len(index)} terms. Enter a query.")
        self.build_btn.config(state="normal")
        self.tables_btn.config(state="normal")
        self.search_btn.config(state="normal")
        self.show_tables()

    def failed(self, error):
        self.status.set(f"Error: {error}")
        self.build_btn.config(state="normal")

    def show_tables(self):
        index, stats, vs, _ = self.engine
        self.show(self.capture(main.print_tables, index, stats, vs))

    def search(self):
        if not self.engine:
            return
        qp, mode = self.engine[3], self.mode.get()
        p1, p2 = self.q1.get().strip(), self.q2.get().strip()
        if not p1 or (mode in ("AND", "AND NOT") and not p2):
            self.status.set("Enter the query text first.")
            return
        if mode == "Term" and len(p1.split()) > 1:
            self.status.set("Term mode takes one word — use Phrase for several words.")
            return
        run = {"AND": lambda: qp.run_and(p1, p2), "AND NOT": lambda: qp.run_and_not(p1, p2)}
        self.show(self.capture(run.get(mode, lambda: qp.run_phrase(p1))))


if __name__ == "__main__":
    App().mainloop()
