"""GUI sieci Jacksona w Tkinter. Uruchomienie: python gui_tk.py"""
import math
import tkinter as tk
from tkinter import ttk

from jackson import JacksonSystem

MAX_NODES = 12
BG, CARD, INK, MUTED = "#f3f5fa", "#ffffff", "#172033", "#66718a"
LINE, ACCENT, HEADER = "#e1e6f0", "#4854d6", "#232a6b"
OK, WARN, BAD = "#16855b", "#b7791f", "#c53a4b"

EXAMPLE = {"gamma": [4, 1, 0], "mu": [3, 4, 5], "m": [3, 2, 2],
           "P": [[0, 0.6, 0.3], [0, 0, 0.8], [0.2, 0, 0]]}


def color_for(rho):
    return BAD if rho >= 1 else WARN if rho >= 0.8 else OK


def fmt(value):
    return f"{value:.4f}" if math.isfinite(value) else "∞"


class ScrollFrame(ttk.Frame):
    """Ramka z paskami przewijania (dla dużej liczby węzłów)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, width=470)
        ybar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        xbar = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.body = ttk.Frame(self.canvas)
        self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sieć Jacksona")
        self.geometry("1200x760")
        self.minsize(950, 600)
        self.configure(bg=BG)
        self.result = None
        self.channels = []
        self.matrix = []
        self._style()
        self._build()
        self.load(EXAMPLE)
        self.calculate()

    # ---------- wygląd ----------
    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")  # ten motyw pozwala zmieniać kolory
        font = ("Segoe UI", 10)
        style.configure(".", background=BG, foreground=INK, font=font)
        style.configure("TLabelframe", background=BG, bordercolor=LINE)
        style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        style.configure("TEntry", fieldbackground=CARD, padding=4)
        style.configure("TButton", padding=(14, 7))
        style.configure("Accent.TButton", background=ACCENT, foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", HEADER)])
        style.configure("Treeview", rowheight=28, background=CARD, fieldbackground=CARD)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook.Tab", padding=(16, 7))

    def _build(self):
        header = tk.Frame(self, bg=HEADER)
        header.pack(fill="x")
        tk.Label(header, text="Otwarta sieć kolejkowa Jacksona", bg=HEADER, fg="white",
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=20, pady=(14, 0))
        tk.Label(header, text="Węzły M/M/m · charakterystyki w stanie ustalonym",
                 bg=HEADER, fg="#c9cdf5").pack(anchor="w", padx=20, pady=(0, 14))

        main = ttk.Frame(self, padding=14)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # --- lewa strona: dane ---
        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        top = ttk.Frame(left)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Liczba węzłów").pack(side="left")
        self.count = tk.StringVar()
        spin = ttk.Spinbox(top, from_=1, to=MAX_NODES, width=5, textvariable=self.count,
                           command=self.resize)
        spin.pack(side="left", padx=8)
        spin.bind("<Return>", lambda e: self.resize())
        spin.bind("<FocusOut>", lambda e: self.resize())
        ttk.Button(top, text="Przykład", command=self.example).pack(side="left")

        buttons = ttk.Frame(left)
        buttons.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Oblicz", style="Accent.TButton",
                   command=self.calculate).pack(side="left")
        self.scroll = ScrollFrame(left)
        self.scroll.pack(fill="both", expand=True)

        # --- prawa strona: wyniki ---
        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        cards = ttk.Frame(right)
        cards.pack(fill="x")
        self.state_label = self._card(cards, 0, "Stan sieci")
        self.length_label = self._card(cards, 1, "Śr. liczba zgłoszeń w sieci")
        self.time_label = self._card(cards, 2, "Śr. czas przebywania w sieci")

        self.message = ttk.Label(right, foreground=BAD, wraplength=600)
        self.message.pack(fill="x", pady=8)

        tabs = ttk.Notebook(right)
        tabs.pack(fill="both", expand=True)

        table_tab = ttk.Frame(tabs, padding=8)
        tabs.add(table_tab, text="Charakterystyki")
        columns = ("Węzeł", "λ", "ρ", "Lq", "L", "Wq", "W")
        self.table = ttk.Treeview(table_tab, columns=columns, show="headings")
        for name in columns:
            self.table.heading(name, text=name)
            self.table.column(name, width=80, anchor="e")
        self.table.pack(fill="both", expand=True)
        ttk.Label(table_tab, foreground=MUTED,
                  text="Wq i W dotyczą jednej wizyty w węźle. ∞ = węzeł przeciążony."
                  ).pack(anchor="w", pady=(6, 0))

        self.bars = tk.Canvas(tabs, bg=CARD, highlightthickness=0)
        tabs.add(self.bars, text="Wykorzystanie kanałów")
        self.graph = tk.Canvas(tabs, bg=CARD, highlightthickness=0)
        tabs.add(self.graph, text="Schemat sieci")
        self.bars.bind("<Configure>", lambda e: self.draw_bars())
        self.graph.bind("<Configure>", lambda e: self.draw_graph())

        self.bind("<Return>", lambda e: self.calculate())

    def _card(self, parent, column, title):
        parent.columnconfigure(column, weight=1, uniform="card")
        card = tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        tk.Label(card, text=title, bg=CARD, fg=MUTED).pack(anchor="w", padx=12, pady=(8, 0))
        value = tk.Label(card, text="–", bg=CARD, fg=INK, font=("Segoe UI", 18, "bold"))
        value.pack(anchor="w", padx=12, pady=(0, 8))
        return value

    # ---------- dane wejściowe ----------
    def _var(self, value):
        var = tk.StringVar(value=str(value))
        var.trace_add("write", lambda *_: self.clear())  # stare wyniki są nieaktualne
        return var

    def load(self, data):
        """Buduje pola formularza na podstawie słownika z danymi."""
        n = len(data["gamma"])
        self.count.set(str(n))
        for child in self.scroll.body.winfo_children():
            child.destroy()

        nodes = ttk.LabelFrame(self.scroll.body, text="Węzły", padding=8)
        nodes.pack(fill="x", pady=(0, 10))
        for j, title in enumerate(("Węzeł", "napływ γ", "obsługa μ", "kanały m")):
            ttk.Label(nodes, text=title).grid(row=0, column=j, padx=4)
        self.vars = {key: [self._var(v) for v in data[key]] for key in ("gamma", "mu", "m")}
        for i in range(n):
            ttk.Label(nodes, text=i + 1).grid(row=i + 1, column=0)
            for j, key in enumerate(("gamma", "mu", "m"), start=1):
                ttk.Entry(nodes, textvariable=self.vars[key][i], width=10,
                          justify="right").grid(row=i + 1, column=j, padx=4, pady=2)

        matrix = ttk.LabelFrame(self.scroll.body, text="Macierz przejść P", padding=8)
        matrix.pack(fill="x")
        for j in range(n):
            ttk.Label(matrix, text=j + 1).grid(row=0, column=j + 1)
        self.vars["P"] = [[self._var(v) for v in row] for row in data["P"]]
        for i, row in enumerate(self.vars["P"]):
            ttk.Label(matrix, text=i + 1).grid(row=i + 1, column=0, padx=4)
            for j, var in enumerate(row):
                ttk.Entry(matrix, textvariable=var, width=6,
                          justify="right").grid(row=i + 1, column=j + 1, padx=2, pady=2)
        ttk.Label(self.scroll.body, foreground=MUTED,
                  text="Wiersz = skąd, kolumna = dokąd. Reszta do 1 = wyjście z sieci."
                  ).pack(anchor="w", pady=6)
        self.clear()

    def resize(self):
        try:
            n = max(1, min(MAX_NODES, int(self.count.get())))
        except ValueError:
            n = len(self.vars["gamma"])
        if n == len(self.vars["gamma"]):
            self.count.set(str(n))
            return

        def pick(values, fill):  # zachowuje wpisany tekst, dodaje wartości domyślne
            return [values[i].get() if i < len(values) else fill for i in range(n)]

        old = self.vars
        self.load({
            "gamma": pick(old["gamma"], 0), "mu": pick(old["mu"], 1), "m": pick(old["m"], 1),
            "P": [pick(old["P"][i] if i < len(old["P"]) else [], 0) for i in range(n)],
        })

    def example(self):
        self.load(EXAMPLE)
        self.calculate()

    def read(self):
        def number(var):
            text = var.get().strip().replace(",", ".")  # przyjmuje 0,5 i 0.5
            try:
                return float(text)
            except ValueError:
                raise ValueError(f"Niepoprawna lub pusta wartość: '{text}'") from None

        data = {key: [number(v) for v in self.vars[key]] for key in ("gamma", "mu", "m")}
        data["P"] = [[number(v) for v in row] for row in self.vars["P"]]
        return data

    # ---------- obliczenia i wyniki ----------
    def clear(self):
        self.result = None
        self.message.configure(text="")
        self.table.delete(*self.table.get_children())
        for label in (self.state_label, self.length_label, self.time_label):
            label.configure(text="–", fg=INK)
        self.bars.delete("all")
        self.graph.delete("all")

    def calculate(self):
        self.resize()
        self.clear()
        try:
            d = self.read()
            r = JacksonSystem(len(d["gamma"]), d["gamma"], d["mu"], d["P"], d["m"]).solve()
        except ValueError as error:
            self.message.configure(text=str(error))
            return
        self.result, self.channels, self.matrix = r, [int(m) for m in d["m"]], d["P"]
        self.state_label.configure(text="Stabilna" if r.stable else "Niestabilna",
                                   fg=OK if r.stable else BAD)
        self.length_label.configure(text=fmt(r.total_length))
        self.time_label.configure(text=fmt(r.total_time))
        columns = (r.arrival, r.utilization, r.queue_length, r.node_length,
                   r.wait_time, r.node_time)
        for i in range(len(r.arrival)):
            self.table.insert("", "end", values=[i + 1] + [fmt(c[i]) for c in columns])
        self.draw_bars()
        self.draw_graph()

    def draw_bars(self):
        c = self.bars
        c.delete("all")
        if self.result is None:
            return
        width = max(c.winfo_width(), 400)
        step = min(40, max(c.winfo_height() - 20, 200) / len(self.result.utilization))
        for i, rho in enumerate(self.result.utilization):
            y = 20 + i * step
            end = 90 + (width - 180) * min(rho, 1)
            c.create_text(20, y, text=f"Węzeł {i + 1}", anchor="w", fill=INK)
            c.create_rectangle(90, y - 6, width - 90, y + 6, fill=LINE, width=0)
            if rho > 0:
                c.create_rectangle(90, y - 6, end, y + 6, fill=color_for(rho), width=0)
            c.create_text(width - 20, y, text=f"{rho:.1%}", anchor="e", fill=color_for(rho))

    def draw_graph(self):
        c = self.graph
        c.delete("all")
        if self.result is None:
            return
        n = len(self.result.arrival)
        width, height = max(c.winfo_width(), 400), max(c.winfo_height(), 350)
        cx, cy, node = width / 2, height / 2, 22
        radius = 0 if n == 1 else max(min(width, height) / 2 - 80, 100)
        angles = [-math.pi / 2 + 2 * math.pi * i / n for i in range(n)]
        pos = [(cx + radius * math.cos(a), cy + radius * math.sin(a)) for a in angles]
        labels = []

        def toward(a, b):  # punkt na brzegu węzła a w kierunku b
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            return (a[0] + (b[0] - a[0]) * node / length,
                    a[1] + (b[1] - a[1]) * node / length)

        for i, row in enumerate(self.matrix):
            for j, p in enumerate(row):
                if p <= 0:
                    continue
                x1, y1 = pos[i]
                if i == j:  # pętla na zewnątrz węzła
                    a = angles[i]

                    def point(d, t):
                        return x1 + d * math.cos(a + t), y1 + d * math.sin(a + t)

                    c.create_line(*point(node, -0.5), *point(60, -0.5), *point(60, 0.5),
                                  *point(node, 0.5), smooth=True, arrow="last", fill=MUTED)
                    labels.append((*point(58, 0), p))
                    continue
                x2, y2 = pos[j]
                length = math.hypot(x2 - x1, y2 - y1)
                # punkt kontrolny z boku: strzałki w obie strony się nie nakładają
                mid = ((x1 + x2) / 2 - (y2 - y1) / length * 34,
                       (y1 + y2) / 2 + (x2 - x1) / length * 34)
                start, end = toward(pos[i], mid), toward(pos[j], mid)
                c.create_line(*start, *mid, *end, smooth=True, arrow="last", fill=MUTED)
                labels.append((0.25 * start[0] + 0.5 * mid[0] + 0.25 * end[0],
                               0.25 * start[1] + 0.5 * mid[1] + 0.25 * end[1], p))

        for x, y, p in labels:  # etykiety na wierzchu, na białym tle
            text = c.create_text(x, y, text=f"{p:g}", fill=INK)
            box = c.bbox(text)
            if box:
                c.tag_lower(c.create_rectangle(*box, fill=CARD, width=0), text)

        for i, (x, y) in enumerate(pos):
            c.create_oval(x - node, y - node, x + node, y + node, fill=CARD, width=4,
                          outline=color_for(self.result.utilization[i]))
            c.create_text(x, y - 6, text=i + 1, font=("Segoe UI", 11, "bold"), fill=INK)
            c.create_text(x, y + 9, text=f"m={self.channels[i]}", font=("Segoe UI", 8),
                          fill=MUTED)


if __name__ == "__main__":
    App().mainloop()