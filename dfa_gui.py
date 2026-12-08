"""Desktop GUI. Run: python dfa_gui.py (Python 3.10+ with Tkinter)."""
import json
import math
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from dfa_model import DFA, Trace, example, minimize, tokens

BG, PANEL, GRAPH = "#091221", "#142239", "#0D192B"
TEXT, MUTED, CYAN, RED = "#EEF5FF", "#A4B6D0", "#63DFD5", "#FF9EB7"
PALETTE = ("#4ED9D4", "#B49AFF", "#F4C16D", "#76B6FF",
           "#EE9AC5", "#8CE1AC", "#F49C79", "#AAB3FF")


def mix(a, b, amount):
    av, bv = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(av, bv))


class GraphView(ttk.Frame):
    """An editable-model visualization; edge labels come directly from delta."""
    def __init__(self, parent, title):
        super().__init__(parent, style="Card.TFrame", padding=8)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.heading = ttk.Label(self, text=title, style="CardTitle.TLabel")
        self.heading.grid(sticky="w", padx=6, pady=(0, 5))
        self.canvas = tk.Canvas(self, bg=GRAPH, highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.machine, self.colors, self.current, self.active_edge = None, {}, None, None
        self.job = None
        self.canvas.bind("<Configure>", self.schedule_draw)

    def schedule_draw(self, _event=None):
        if self.job is not None:
            self.after_cancel(self.job)
        self.job = self.after(65, self.draw)

    def set_model(self, machine, colors=None):
        self.machine, self.colors = machine, colors or {}
        self.current, self.active_edge = None, None
        self.draw()

    def highlight(self, state, edge=None):
        self.current, self.active_edge = state, edge
        self.draw()

    def draw(self):
        self.job = None
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 70 or h < 70:
            return
        if self.machine is None:
            c.create_text(w / 2, h / 2, text="Minimize a DFA to show its graph.",
                          fill=MUTED, font=("Segoe UI", 10), width=w - 30)
            return
        m, count = self.machine, len(self.machine.states)
        r = max(16, min(30, (min(w, h) - 70) / 5))
        if count == 1:
            positions = {m.states[0]: (w / 2, h / 2)}
        elif count == 2:
            positions = dict(zip(m.states, [(w * .27, h * .53), (w * .73, h * .53)]))
        else:
            rx, ry = max(r, w / 2 - r - 38), max(r, h / 2 - r - 35)
            offset = -3 * math.pi / 4 if count == 4 else -math.pi / 2
            positions = {q: (w / 2 + rx * math.cos(offset + 2 * math.pi * i / count),
                             h / 2 + ry * math.sin(offset + 2 * math.pi * i / count))
                         for i, q in enumerate(m.states)}
        edges, labels = {}, []
        for q in m.states:
            for a in m.alphabet:
                edges.setdefault((q, m.delta[q][a]), []).append(a)
        for (source, target), symbols in edges.items():
            x, y = positions[source]
            u, v = positions[target]
            active = self.active_edge and self.active_edge[:2] == (source, target)
            color = "#FFD999" if active else "#728EAF"
            if source == target:
                angle = math.atan2(y - h / 2, x - w / 2) if count > 1 else -math.pi / 2
                dx, dy = math.cos(angle), math.sin(angle)
                nx, ny = -dy, dx
                points = [x + dx * r * .8 - nx * r * .6, y + dy * r * .8 - ny * r * .6,
                          x + dx * (r + 25) - nx * (r + 12), y + dy * (r + 25) - ny * (r + 12),
                          x + dx * (r + 25) + nx * (r + 12), y + dy * (r + 25) + ny * (r + 12),
                          x + dx * r * .8 + nx * r * .6, y + dy * r * .8 + ny * r * .6]
                lx, ly = x + dx * (r + 26), y + dy * (r + 26)
            else:
                length = math.hypot(u - x, v - y)
                nx, ny = -(v - y) / length, (u - x) / length
                bend = 26 if (target, source) in edges else 12
                cx, cy = (x + u) / 2 + nx * bend, (y + v) / 2 + ny * bend
                ds, dt = math.hypot(cx - x, cy - y), math.hypot(u - cx, v - cy)
                sx, sy = x + r * (cx - x) / ds, y + r * (cy - y) / ds
                ex, ey = u - r * (u - cx) / dt, v - r * (v - cy) / dt
                points = [value for t in [i / 20 for i in range(21)]
                          for value in ((1 - t) ** 2 * sx + 2 * (1 - t) * t * cx + t * t * ex,
                                        (1 - t) ** 2 * sy + 2 * (1 - t) * t * cy + t * t * ey)]
                lx, ly = .25 * sx + .5 * cx + .25 * ex, .25 * sy + .5 * cy + .25 * ey
            c.create_line(*points, smooth=True, arrow=tk.LAST, arrowshape=(8, 10, 4),
                          fill=color, width=2.4 if active else 1.5)
            labels.append((lx, ly, ", ".join(symbols), color))
        for x, y, label, color in labels:
            item = c.create_text(x, y, text=label, fill=color, font=("Segoe UI", 9, "bold"))
            box = c.bbox(item)
            background = c.create_rectangle(box[0] - 3, box[1] - 1, box[2] + 3, box[3] + 1,
                                            fill=GRAPH, outline="")
            c.tag_raise(item, background)
        for q, (x, y) in positions.items():
            color = self.colors.get(q, CYAN)
            c.create_oval(x - r + 3, y + r - 2, x + r - 3, y + r + 10, fill="#07101D", outline="")
            for i in range(14):
                rad, shift = r * (1 - i / 21), r * .19 * i / 13
                fill = mix(mix(color, "#000000", .62), mix(color, "#FFFFFF", .13), i / 13)
                c.create_oval(x - shift - rad, y - shift - rad, x - shift + rad, y - shift + rad,
                              fill=fill, outline="")
            c.create_oval(x - r, y - r, x + r, y + r, outline=mix(color, "#FFFFFF", .25), width=1)
            if q in m.final:
                c.create_oval(x - r + 5, y - r + 5, x + r - 5, y + r - 5,
                              outline="#E0DAFF", width=1.5)
            if q == self.current:
                c.create_oval(x - r - 4, y - r - 4, x + r + 4, y + r + 4,
                              outline="#FFE0A3", width=2.5)
            if q == m.start:
                c.create_line(x - r - 25, y, x - r - 1, y, fill=TEXT, width=2, arrow=tk.LAST)
            size = 11 if len(str(q)) <= 4 else 8
            c.create_text(x, y, text=str(q), fill=TEXT, font=("Segoe UI", size, "bold"))


class App:
    def __init__(self, root):
        self.root, self.loading, self.timer, self.editor = root, True, None, None
        self.result, self.trace, self.signature = None, None, None
        root.title("DFA Lab | Aggregation-based minimization")
        root.configure(bg=BG)
        root.minsize(1000, 650)
        root.geometry(f"{min(1280, root.winfo_screenwidth()-60)}x{min(820, root.winfo_screenheight()-90)}")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.vars = {k: tk.StringVar(root) for k in ("states", "alphabet", "start", "final", "word")}
        self.summary = tk.StringVar(root, "Build your DFA")
        self.details = tk.StringVar(root, "Complete deterministic automata, up to 8 states.")
        self.status = tk.StringVar(root, "")
        self._style()
        self._layout()
        for name in ("states", "alphabet", "start", "final"):
            self.vars[name].trace_add("write", self._invalidate)
        self.vars["word"].trace_add("write", self._word_changed)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.load_example()

    def _style(self):
        st = ttk.Style(self.root)
        if "clam" in st.theme_names():
            st.theme_use("clam")
        st.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT)
        st.configure("TFrame", background=BG)
        st.configure("Card.TFrame", background=PANEL)
        st.configure("TLabel", background=BG, foreground=TEXT)
        st.configure("Muted.TLabel", foreground=MUTED)
        st.configure("Card.TLabel", background=PANEL)
        st.configure("CardTitle.TLabel", background=PANEL, foreground=CYAN, font=("Segoe UI", 11, "bold"))
        st.configure("Title.TLabel", font=("Segoe UI", 23, "bold"))
        st.configure("Summary.TLabel", font=("Segoe UI", 18, "bold"), foreground=CYAN)
        st.configure("TButton", padding=(10, 7), background="#233853", foreground=TEXT, borderwidth=0)
        st.map("TButton", background=[("active", "#365374")], foreground=[("disabled", "#6E829D")])
        st.configure("Accent.TButton", background=CYAN, foreground="#092B3B", font=("Segoe UI", 10, "bold"))
        st.map("Accent.TButton", background=[("active", "#92F0E8"), ("disabled", "#29474F")])
        st.configure("TEntry", fieldbackground=GRAPH, foreground=TEXT, insertcolor=TEXT, padding=5)
        st.configure("TCombobox", fieldbackground=GRAPH, background=GRAPH, foreground=TEXT, padding=4)
        st.map("TCombobox", fieldbackground=[("readonly", GRAPH)], foreground=[("readonly", TEXT)])
        st.configure("Treeview", background=GRAPH, fieldbackground=GRAPH, foreground=TEXT,
                     rowheight=25, borderwidth=0, font=("Segoe UI", 10))
        st.configure("Treeview.Heading", background="#23405C", foreground=TEXT, font=("Segoe UI", 10, "bold"))
        st.map("Treeview", background=[("selected", "#245064")])
        self.root.option_add("*TCombobox*Listbox.background", GRAPH)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)

    def _layout(self):
        header = ttk.Frame(self.root, padding=(20, 10))
        header.grid(sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="DFA LAB", style="Title.TLabel").grid(sticky="w")
        ttk.Label(header, text="Aggregation-based minimization", style="Muted.TLabel").grid(sticky="w")
        ttk.Button(header, text="Load 4-state example", command=self.load_example).grid(row=0, column=1, rowspan=2, padx=5)
        self.export_button = ttk.Button(header, text="Export report", command=self.export)
        self.export_button.grid(row=0, column=2, rowspan=2, padx=5)
        body = ttk.Frame(self.root, padding=(14, 5))
        body.grid(row=1, sticky="nsew")
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body, style="Card.TFrame", padding=12, width=322)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.columnconfigure((0, 1), weight=1)
        left.rowconfigure(8, weight=1)
        for row, (name, label) in enumerate((("states", "States (comma-separated)"), ("alphabet", "Alphabet (one character per symbol)"))):
            ttk.Label(left, text=label, style="Card.TLabel").grid(row=row * 2, column=0, columnspan=2, sticky="w", pady=(3, 4))
            ttk.Entry(left, textvariable=self.vars[name], width=31).grid(row=row * 2 + 1, column=0, columnspan=2, sticky="ew", pady=(0, 7))
        ttk.Label(left, text="Start state", style="Card.TLabel").grid(row=4, column=0, sticky="w")
        ttk.Label(left, text="Accepting states", style="Card.TLabel").grid(row=4, column=1, sticky="w", padx=(9, 0))
        self.start_box = ttk.Combobox(left, textvariable=self.vars["start"], state="readonly", width=10)
        self.start_box.grid(row=5, column=0, sticky="ew", pady=5)
        ttk.Entry(left, textvariable=self.vars["final"], width=16).grid(row=5, column=1, sticky="ew", padx=(9, 0))
        ttk.Button(left, text="Build / update transition table", command=self.build_table).grid(row=6, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Label(left, text="Double-click a target cell to change it.", style="Card.TLabel", font=("Segoe UI", 9)).grid(row=7, column=0, columnspan=2, sticky="w", pady=5)
        table_frame = ttk.Frame(left, style="Card.TFrame")
        table_frame.grid(row=8, column=0, columnspan=2, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self.table = ttk.Treeview(table_frame, show="headings", height=5, selectmode="browse")
        self.table.grid(sticky="nsew")
        bar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        bar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=bar.set)
        self.table.bind("<Double-1>", self.edit_cell)
        ttk.Button(left, text="MINIMIZE DFA", style="Accent.TButton", command=self.minimize).grid(row=9, column=0, columnspan=2, sticky="ew", pady=10)
        self.classes = scrolledtext.ScrolledText(left, height=4, width=31, bg=GRAPH, fg=TEXT,
                                               font=("Consolas", 9), relief="flat", state="disabled", wrap="word")
        self.classes.grid(row=10, column=0, columnspan=2, sticky="ew")
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=3, minsize=190)
        right.rowconfigure(3, weight=1, minsize=94)
        summary = ttk.Frame(right)
        summary.grid(sticky="ew", pady=(0, 8))
        ttk.Label(summary, textvariable=self.summary, style="Summary.TLabel").grid(sticky="w")
        ttk.Label(summary, textvariable=self.details, style="Muted.TLabel", wraplength=720).grid(sticky="w")
        graphs = ttk.Frame(right)
        graphs.grid(row=1, sticky="nsew")
        graphs.columnconfigure((0, 1), weight=1, uniform="plot")
        graphs.rowconfigure(0, weight=1)
        self.original = GraphView(graphs, "Original DFA")
        self.reduced = GraphView(graphs, "Reduced DFA")
        self.original.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self.reduced.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        controls = ttk.Frame(right, padding=(0, 9))
        controls.grid(row=2, sticky="ew")
        controls.columnconfigure(1, weight=1)
        ttk.Label(controls, text="Word").grid(row=0, column=0, padx=(0, 8))
        ttk.Entry(controls, textvariable=self.vars["word"]).grid(row=0, column=1, sticky="ew")
        self.step_button = ttk.Button(controls, text="Step", command=self.step, style="Accent.TButton")
        self.step_button.grid(row=0, column=2, padx=(8, 0))
        self.play_button = ttk.Button(controls, text="Play", command=self.toggle_play)
        self.play_button.grid(row=0, column=3, padx=5)
        self.reset_button = ttk.Button(controls, text="Reset", command=self.reset_trace)
        self.reset_button.grid(row=0, column=4)
        self.verdict = ttk.Label(controls, text="", foreground=CYAN)
        self.verdict.grid(row=1, column=0, columnspan=5, sticky="w", pady=(7, 3))
        ttk.Label(controls, text="Empty word = ε. Arrow = start. Double ring = accepting.",
                  style="Muted.TLabel", font=("Segoe UI", 9)).grid(row=2, column=0, columnspan=5, sticky="w")
        trace_frame = ttk.Frame(right, style="Card.TFrame", padding=7)
        trace_frame.grid(row=3, sticky="nsew")
        trace_frame.columnconfigure(0, weight=1)
        trace_frame.rowconfigure(0, weight=1)
        self.trace_table = ttk.Treeview(trace_frame, columns=("step", "symbol", "original", "reduced"),
                                       show="headings", height=3)
        for key, title in (("step", "Step"), ("symbol", "Read"), ("original", "Original state"), ("reduced", "Reduced state")):
            self.trace_table.heading(key, text=title)
            self.trace_table.column(key, width=70 if key in ("step", "symbol") else 145, anchor="center", minwidth=55)
        self.trace_table.grid(sticky="nsew")
        scrollbar = ttk.Scrollbar(trace_frame, orient="vertical", command=self.trace_table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.trace_table.configure(yscrollcommand=scrollbar.set)
        self.status_label = ttk.Label(self.root, textvariable=self.status, padding=(18, 8), foreground=MUTED)
        self.status_label.grid(row=2, sticky="ew")

    def _set_classes(self, text):
        self.classes.configure(state="normal")
        self.classes.delete("1.0", tk.END)
        self.classes.insert("1.0", text)
        self.classes.configure(state="disabled")

    def _invalidate(self, *_):
        if self.loading:
            return
        self.pause()
        self.result = self.trace = None
        self.original.set_model(None)
        self.reduced.set_model(None)
        self.trace_table.delete(*self.trace_table.get_children())
        self._set_classes("")
        self.summary.set("Inputs changed")
        self.details.set("Update the table if needed, then minimize again.")
        self.verdict.configure(text="")
        self.export_button.state(["disabled"])
        self._set_status("Inputs changed. Update the table if needed, then minimize again.")
        self.update_buttons()

    def _set_status(self, message, error=False):
        self.status.set(message)
        self.status_label.configure(foreground=RED if error else MUTED)

    def load_example(self):
        self.pause()
        self.loading = True
        m = example()
        for key, value in (("states", ", ".join(m.states)), ("alphabet", ", ".join(m.alphabet)),
                           ("start", m.start), ("final", ", ".join(sorted(m.final))), ("word", "aab")):
            self.vars[key].set(value)
        self._populate(m.states, m.alphabet, m.delta)
        self.start_box.configure(values=m.states)
        self.loading = False
        self.minimize()

    def _populate(self, states, alphabet, delta):
        if self.editor is not None:
            self.editor.destroy()
            self.editor = None
        self.table.delete(*self.table.get_children())
        columns = ("state",) + tuple(f"symbol_{i}" for i in range(len(alphabet)))
        self.table.configure(columns=columns)
        for col, title in zip(columns, ("State",) + alphabet):
            self.table.heading(col, text=title)
            self.table.column(col, width=58, minwidth=40, anchor="center", stretch=True)
        for q in states:
            self.table.insert("", "end", iid=q, values=(q,) + tuple(delta[q][a] for a in alphabet))
        self.signature = states, alphabet

    def build_table(self):
        try:
            states, alphabet = tokens(self.vars["states"].get()), tokens(self.vars["alphabet"].get())
            # Validate proposed dimensions before constructing Tk columns.
            candidate = {q: {a: q for a in alphabet} for q in states}
            DFA.create(states, alphabet, candidate, states[0] if states else "", ())
            old = self.read_delta() if self.signature else {}
            delta = {q: {a: old.get(q, {}).get(a, q) if old.get(q, {}).get(a, q) in states else q
                         for a in alphabet} for q in states}
            self._invalidate()
            self.loading = True
            self.start_box.configure(values=states)
            if self.vars["start"].get() not in states:
                self.vars["start"].set(states[0])
            self.vars["final"].set(", ".join(q for q in tokens(self.vars["final"].get()) if q in states))
            self._populate(states, alphabet, delta)
            self._set_status("Table updated. New cells default to self-loops. Choose accepting states, then minimize.")
        except ValueError as e:
            self._set_status(str(e), True)
        finally:
            self.loading = False

    def read_delta(self):
        if not self.signature:
            return {}
        return {q: dict(zip(self.signature[1], self.table.item(q, "values")[1:]))
                for q in self.signature[0]}

    def edit_cell(self, event):
        row, column = self.table.identify_row(event.y), self.table.identify_column(event.x)
        if not row or not column or int(column[1:]) < 2:
            return
        if self.editor is not None:
            self.editor.destroy()
        bounds = self.table.bbox(row, column)
        if not bounds:
            return
        index = int(column[1:]) - 1
        editor = ttk.Combobox(self.table, values=self.signature[0], state="readonly")
        self.editor = editor
        editor.set(self.table.item(row, "values")[index])
        editor.place(x=bounds[0], y=bounds[1], width=bounds[2], height=bounds[3])
        editor.focus_set()

        def commit(_event=None):
            if self.editor is not editor:
                return
            values = list(self.table.item(row, "values"))
            changed = values[index] != editor.get()
            values[index] = editor.get()
            self.table.item(row, values=values)
            self.editor = None
            editor.destroy()
            if changed:
                self._invalidate()
                self._set_status("Transition changed. Minimize again to update the result.")
        editor.bind("<<ComboboxSelected>>", commit)
        editor.bind("<FocusOut>", commit)

    def minimize(self):
        self.pause()
        try:
            states, alphabet = tokens(self.vars["states"].get()), tokens(self.vars["alphabet"].get())
            if self.signature != (states, alphabet):
                raise ValueError("States or alphabet changed. Build / update the table first.")
            m = DFA.create(states, alphabet, self.read_delta(), self.vars["start"].get(),
                           tokens(self.vars["final"].get()))
            result = minimize(m)
        except (ValueError, AssertionError, RecursionError) as e:
            self._set_status(str(e) or "Could not minimize this DFA.", True)
            return
        self.result = result
        colors = {q: PALETTE[i] for i, group in enumerate(result.classes.values()) for q in group}
        colors.update({q: "#6C7D92" for q in result.removed})
        self.original.set_model(m, colors)
        self.reduced.set_model(result.reduced, {q: PALETTE[i] for i, q in enumerate(result.classes)})
        self.summary.set(f"{len(m.states)}  →  {len(result.reduced.states)} states")
        self.details.set(f"Reachable: {len(m.states)-len(result.removed)}    Classes: {len(result.classes)}    Language equivalence: verified")
        mapping = "\n".join(q + " = {" + ", ".join(group) + "}" for q, group in result.classes.items())
        self._set_classes(mapping + "\nRemoved: " + (", ".join(result.removed) or "none"))
        self.export_button.state(["!disabled"])
        self._set_status("Minimized using the original 90-line algorithm. Exact product check passed.")
        self.reset_trace()

    def _word_changed(self, *_):
        if not self.loading:
            self.reset_trace()

    def reset_trace(self):
        self.pause()
        self.trace = None
        self.trace_table.delete(*self.trace_table.get_children())
        if self.result:
            try:
                self.trace = Trace(self.result, self.vars["word"].get())
                self.trace_table.insert("", "end", values=self.trace.history[0])
            except ValueError as e:
                self.verdict.configure(text=str(e), foreground=RED)
                self.original.highlight(self.result.original.start)
                self.reduced.highlight(self.result.reduced.start)
                self.update_buttons()
                return
            self.refresh_trace()
        self.update_buttons()

    def refresh_trace(self):
        t = self.trace
        if t is None:
            return
        original_edge = reduced_edge = None
        if t.position:
            previous, current = t.history[-2], t.history[-1]
            original_edge, reduced_edge = (previous[2], current[2], current[1]), (previous[3], current[3], current[1])
        self.original.highlight(t.original_state, original_edge)
        self.reduced.highlight(t.reduced_state, reduced_edge)
        if t.finished:
            self.verdict.configure(text=("ACCEPT" if t.verdict else "REJECT") + " in both automata",
                                   foreground="#89E5BE" if t.verdict else RED)
        else:
            self.verdict.configure(text=f"Read {t.position}/{len(t.word)} symbols. Consumed: {t.word[:t.position] or 'ε'}",
                                   foreground=CYAN)
        self.update_buttons()

    def step(self):
        if not self.trace or self.trace.finished:
            return
        row = self.trace.step()
        item = self.trace_table.insert("", "end", values=row)
        self.trace_table.see(item)
        self.refresh_trace()
        if self.trace.finished:
            self.pause()

    def update_buttons(self):
        ready = bool(self.trace and not self.trace.finished)
        self.step_button.state(["!disabled"] if ready else ["disabled"])
        self.play_button.state(["!disabled"] if ready else ["disabled"])
        self.reset_button.state(["!disabled"] if self.result else ["disabled"])

    def pause(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if hasattr(self, "play_button"):
            self.play_button.configure(text="Play")

    def toggle_play(self):
        if self.timer is not None:
            self.pause()
            return
        if self.trace and not self.trace.finished:
            self.play_button.configure(text="Pause")
            self.timer = self.root.after(450, self._tick)

    def _tick(self):
        self.timer = None
        self.step()
        if self.trace and not self.trace.finished:
            self.timer = self.root.after(750, self._tick)
        else:
            self.pause()

    def export(self):
        if self.result is None:
            return
        self.pause()
        path = filedialog.asksaveasfilename(title="Export DFA report", defaultextension=".json",
                                           initialfile="dfa_report.json", filetypes=[("JSON report", "*.json")])
        if not path:
            return
        r = self.result
        data = {"original": {"states": r.original.states, "alphabet": r.original.alphabet,
                             "delta": r.original.delta, "start": r.original.start, "final": sorted(r.original.final)},
                "reduced": {"states": r.reduced.states, "alphabet": r.reduced.alphabet, "delta": r.reduced.delta,
                            "start": r.reduced.start, "final": sorted(r.reduced.final)},
                "classes": r.classes, "removed_unreachable": r.removed,
                "language_equivalence": "verified by exact product exploration",
                "trace": {"word": self.trace.word, "steps": self.trace.history,
                          "finished": self.trace.finished, "accepted": self.trace.verdict} if self.trace else None}
        try:
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
            self._set_status("Report saved: " + path)
        except OSError as e:
            messagebox.showerror("Could not save report", str(e))

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise SystemExit("Cannot open a desktop window. Run this project on your Windows desktop.\n" + str(exc))
    App(root)
    root.mainloop()
