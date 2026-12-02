import contextlib
import io
import os
import re
import threading
import tkinter as tk
from tkinter import filedialog, ttk

import main

MODES = ["Term", "Phrase", "AND", "AND NOT"]

# neutral greys plus one ink-blue accent, used only for the primary button and the ranking
BG = "#f4f4f3"
SURFACE = "#ffffff"
BORDER = "#d9d9d6"
TEXT = "#1c1c1b"
TEXT2 = "#5b5b57"
MUTED = "#8c8c87"
ACCENT = "#2c4f8a"
ACCENT_DOWN = "#223e6e"
ERROR = "#a3392b"

UI = "Noto Sans"
MONO = ("Noto Sans Mono", 10)


def capture(fn, *args):
    # the engine prints its results, so grab stdout
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


class OutputTab(ttk.Frame):
    """Read-only text area that turns the engine's === / ### headings into ruled titles."""

    def __init__(self, parent):
        super().__init__(parent)
        self.text = tk.Text(self, font=MONO, wrap="none", relief="flat", padx=16, pady=12,
                            bg=SURFACE, fg=TEXT, state="disabled", borderwidth=0,
                            highlightthickness=0, selectbackground="#dbe3f0", inactiveselectbackground="#dbe3f0")
        ys = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        xs = ttk.Scrollbar(self, orient="horizontal", command=self.text.xview)
        self.text.config(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.text.tag_config("title", font=(UI, 12), foreground=TEXT, spacing1=4)
        self.text.tag_config("heading", font=(UI, 10), foreground=TEXT, spacing1=8)
        self.text.tag_config("rule", font=(UI, -1), spacing1=4, spacing3=8)
        self.rules = []  # 1px frames under each heading, the ruled index-card line
        self.text.bind("<Configure>", lambda e: [r.config(width=e.width - 32) for r in self.rules])
        self.text.tag_config("dash", foreground=MUTED)
        self.text.tag_config("ranking", foreground=ACCENT)
        self.text.tag_config("empty", foreground=ERROR)

    def set(self, content):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.rules = []
        for line in content.splitlines():
            if line.startswith("==="):
                self.text.insert("end", line.strip("= ") + "\n", "heading")
                self.rule()
                continue
            if line.startswith("###"):
                self.text.insert("end", line.lstrip("# ") + "\n", "title")
                self.rule()
                continue
            if line.startswith("Ranking:"):
                tag = "ranking"
            elif line.startswith("No matching"):
                tag = "empty"
            elif line.strip() and re.fullmatch(r"[-\s]+", line):
                tag = "dash"
            else:
                tag = ()
            self.text.insert("end", line + "\n", tag)
        self.text.config(state="disabled")
        self.text.yview_moveto(0)

    def rule(self):
        line = tk.Frame(self.text, height=1, bg=BORDER, width=max(self.text.winfo_width() - 32, 1))
        self.rules.append(line)
        start = self.text.index("end-1c")
        self.text.window_create(start, window=line)
        self.text.insert("end", "\n")
        self.text.tag_add("rule", start, "end-1c")


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Information Retrieval")
        self.geometry("1152x780")
        self.minsize(900, 552)
        self.configure(bg=BG)
        self.engine = None  # (index, stats, vs, qp) once built
        self.setup_style()

        header = ttk.Frame(self, padding=(16, 12, 16, 4))
        header.pack(fill="x")
        ttk.Label(header, text="Information Retrieval", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Positional index with PySpark, TF-IDF and cosine ranking",
                  style="Muted.TLabel").pack(side="left", padx=(12, 0), pady=(4, 0))

        data = ttk.LabelFrame(self, text="Dataset", padding=8)
        data.pack(fill="x", padx=16, pady=(8, 4))
        self.folder = tk.StringVar()
        # editable: pick a domain under data/, or type a path / URL
        domains = sorted(os.path.join("data", d) for d in os.listdir("data")
                         if os.path.isdir(os.path.join("data", d))
                         and any(f.endswith(".txt") for f in os.listdir(os.path.join("data", d))))
        self.box = box = ttk.Combobox(data, textvariable=self.folder, values=domains)
        box.pack(side="left", fill="x", expand=True)
        box.bind("<<ComboboxSelected>>", lambda e: self.build())
        ttk.Button(data, text="Browse…", command=self.browse).pack(side="left", padx=8)
        self.build_btn = ttk.Button(data, text="Build index", command=self.build)
        self.build_btn.pack(side="left")

        query = ttk.LabelFrame(self, text="Query", padding=8)
        query.pack(fill="x", padx=16, pady=4)
        self.mode = tk.StringVar(value="Phrase")
        for m in MODES:
            ttk.Radiobutton(query, text=m, value=m, variable=self.mode,
                            command=self.update_mode).pack(side="left", padx=(0, 8))
        self.q1 = ttk.Entry(query, width=26)
        self.q1.pack(side="left", padx=(8, 0), fill="x", expand=True)
        self.op = ttk.Label(query, text="", width=8, anchor="center", style="Op.TLabel")
        self.q2 = ttk.Entry(query, width=26)
        self.search_btn = ttk.Button(query, text="Search", style="Accent.TButton",
                                     command=self.search, state="disabled")
        self.search_btn.pack(side="left", padx=(8, 0))
        self.q1.bind("<Return>", lambda e: self.search())
        self.q2.bind("<Return>", lambda e: self.search())

        bar = ttk.Frame(self, style="Status.TFrame", padding=(16, 4))
        bar.pack(fill="x", side="bottom")
        tk.Frame(self, height=1, bg=BORDER).pack(fill="x", side="bottom")
        self.status = tk.StringVar(value="Pick a dataset to build its index, or paste a folder, .zip or GitHub URL and press Build index")
        ttk.Label(bar, textvariable=self.status, style="Status.TLabel").pack(side="left")
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=160)

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(8, 12))
        self.index_tab = OutputTab(self.tabs)
        self.tf_tab = OutputTab(self.tabs)
        self.tfidf_tab = OutputTab(self.tabs)
        self.query_tab = OutputTab(self.tabs)
        self.tabs.add(self.index_tab, text="Positional index")
        self.tabs.add(self.tf_tab, text="TF / DF / IDF")
        self.tabs.add(self.tfidf_tab, text="TF-IDF / lengths")
        self.tabs.add(self.query_tab, text="Query results")

        self.update_mode()

    def setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        flat = dict(bordercolor=BORDER, lightcolor=SURFACE, darkcolor=SURFACE)
        style.configure(".", background=BG, foreground=TEXT, font=(UI, 10), **flat,
                        troughcolor=BG, focuscolor=ACCENT, selectbackground=ACCENT)
        style.configure("Title.TLabel", font=(UI, 14))
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("TLabelframe", background=BG, bordercolor=BORDER)
        style.configure("TLabelframe.Label", background=BG, foreground=TEXT2)
        style.configure("TButton", padding=(12, 4), background=SURFACE)
        style.map("TButton", background=[("disabled", BG), ("pressed", "#e6e6e3"), ("active", "#efefed")],
                  foreground=[("disabled", MUTED)])
        style.configure("Accent.TButton", background=ACCENT, foreground=SURFACE,
                        bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
        style.map("Accent.TButton",
                  background=[("disabled", "#c9d1de"), ("pressed", ACCENT_DOWN), ("active", ACCENT_DOWN)],
                  bordercolor=[("disabled", "#c9d1de")],
                  lightcolor=[("disabled", "#c9d1de"), ("active", ACCENT_DOWN)],
                  darkcolor=[("disabled", "#c9d1de"), ("active", ACCENT_DOWN)],
                  foreground=[("disabled", SURFACE)])
        style.configure("TEntry", padding=(8, 4), fieldbackground=SURFACE)  # same height as the buttons beside it
        style.configure("TCombobox", padding=(8, 4), fieldbackground=SURFACE, arrowcolor=TEXT2)
        style.map("TEntry", bordercolor=[("focus", ACCENT)])
        style.map("TCombobox", bordercolor=[("focus", ACCENT)], fieldbackground=[("readonly", SURFACE)])
        style.configure("TRadiobutton", indicatorcolor=SURFACE)
        style.map("TRadiobutton", indicatorcolor=[("selected", ACCENT)], background=[("active", BG)])
        style.configure("Op.TLabel", foreground=TEXT2)
        style.configure("TNotebook", background=BG, bordercolor=BORDER, tabmargins=0)
        style.configure("TNotebook.Tab", padding=(16, 4), background=BG, foreground=TEXT2)
        style.map("TNotebook.Tab", background=[("selected", SURFACE)], foreground=[("selected", TEXT)])
        style.configure("Vertical.TScrollbar", background=BG, arrowcolor=TEXT2)
        style.configure("Horizontal.TScrollbar", background=BG, arrowcolor=TEXT2)
        style.configure("TProgressbar", background=ACCENT, troughcolor=BORDER, bordercolor=BORDER)
        style.configure("Status.TFrame", background=BG)
        style.configure("Status.TLabel", background=BG, foreground=TEXT2)

    def browse(self):
        if folder := filedialog.askdirectory(initialdir=self.folder.get() or "."):
            self.folder.set(folder)

    def update_mode(self):
        # the second box and the operator only exist in AND / AND NOT mode
        if self.mode.get() in ("AND", "AND NOT"):
            self.op.config(text=self.mode.get())
            self.op.pack(side="left", padx=8, before=self.search_btn)
            self.q2.pack(side="left", fill="x", expand=True, before=self.search_btn)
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
            self.status.set("Pick a dataset first")
            return
        self.status.set(f"Building the positional index of {folder} with PySpark…")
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
        self.status.set(f"{folder}  ·  {len(stats.doc_ids)} documents  ·  {len(index)} terms")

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
            self.status.set("Enter a query first")
            return
        if mode == "Term" and len(p1.split()) > 1:
            self.status.set("Term mode takes one word, use Phrase for more")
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
        self.status.set(ranking[0] if ranking else "No matching documents")


if __name__ == "__main__":
    App().mainloop()
