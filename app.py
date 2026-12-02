"""Tkinter crane-capacity learning game.

This is a simplified educational simulation, not a tool for real lift planning.
"""

from __future__ import annotations

import csv
import math
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib.ticker import StrMethodFormatter


LOAD_CHART = ((50, 20_000), (75, 13_000), (100, 9_000), (125, 7_000), (150, 5_500))
DIFFICULTIES = {
    "Easy": {"seconds": 180, "tolerance": 10},
    "Medium": {"seconds": 120, "tolerance": 5},
    "Hard": {"seconds": 60, "tolerance": 2},
}

YELLOW = "#f4c430"
YELLOW_DARK = "#d39b00"
INK = "#171a1d"
PANEL = "#ffffff"
MUTED = "#657078"
PAGE = "#e9edef"
SCENE = "#dce3e6"
SAFE = "#28734d"
WARNING = "#a36b00"
ALERT = "#a72d27"


@dataclass(frozen=True)
class CapacityResult:
    capacity: int
    percentage: float
    warning: bool
    tip_over: bool


@dataclass
class Load:
    weight: int
    pickup_radius: int
    target_radius: int
    target_name: str
    available: bool = True
    delivered: bool = False


def capacity_for_radius(radius: float) -> int:
    """Return chart capacity at the next listed radius, clamping to chart limits."""
    radius = min(max(radius, LOAD_CHART[0][0]), LOAD_CHART[-1][0])
    for chart_radius, capacity in LOAD_CHART:
        if radius <= chart_radius:
            return capacity
    return LOAD_CHART[-1][1]


def capacity_step_points() -> tuple[list[float], list[int]]:
    """Return exact chart-step coordinates for the conservative radius rule."""
    radii = [float(LOAD_CHART[0][0])]
    capacities = [LOAD_CHART[0][1]]
    for (boundary, _), (next_radius, next_capacity) in zip(LOAD_CHART, LOAD_CHART[1:]):
        radii.extend((math.nextafter(float(boundary), math.inf), float(next_radius)))
        capacities.extend((next_capacity, next_capacity))
    return radii, capacities


def evaluate_capacity(weight: int, radius: float) -> CapacityResult:
    capacity = capacity_for_radius(radius)
    percentage = weight / capacity * 100
    return CapacityResult(
        capacity=capacity,
        percentage=percentage,
        warning=percentage >= 90,
        tip_over=percentage > 100,
    )


def game_distance(radius: float, height: float, target_radius: float) -> float:
    """Straight-line distance to a ground-level load or target."""
    return math.hypot(radius - target_radius, height)


def format_time(seconds: int) -> str:
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def write_lift_history_csv(
    file_path: str, lift_history: list[tuple[int, int, float, str]]
) -> None:
    """Write lift history in a format readily opened by spreadsheet software."""
    with open(file_path, "w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            ("Load Weight (lb)", "Operating Radius (ft)", "Capacity Percentage (%)", "Lift Outcome")
        )
        for weight, radius, percentage, outcome in lift_history:
            writer.writerow((weight, radius, f"{percentage:.2f}", outcome))


class CraneOperatorApp:
    SCENE_WIDTH = 800
    SCENE_HEIGHT = 450
    MIN_RADIUS = 50
    MAX_RADIUS = 150
    MIN_HEIGHT = 0
    MAX_HEIGHT = 30
    INITIAL_RADIUS = 50
    INITIAL_HEIGHT = 8
    GROUND_Y = 360
    CRANE_PIVOT = (120, GROUND_Y)
    TIP_ANGLE = 0.65

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Crane Operator | Lift Capacity Simulator")
        self.root.geometry("1220x940")
        self.root.minsize(1000, 820)
        self.root.configure(bg=PAGE)

        self.radius = self.INITIAL_RADIUS
        self.hook_height = self.INITIAL_HEIGHT
        self.loads = self._new_loads()
        self.carried_load: Load | None = None
        self.score = 0
        self.lift_history: list[tuple[int, int, float, str]] = []
        self.difficulty = "Medium"
        self.seconds_remaining = DIFFICULTIES[self.difficulty]["seconds"]
        self.game_active = False
        self.game_over = False
        self.tipped_over = False
        self.tip_angle = 0.0
        self.timer_job: str | None = None
        self.animation_job: str | None = None

        self._configure_styles()
        self._build_ui()
        self._bind_keys()
        self.render()
        self.set_status("Press Start to begin the Medium round.", "info")

    @staticmethod
    def _new_loads() -> list[Load]:
        return [
            Load(5_000, 50, 56, "A"),
            Load(8_000, 60, 66, "B"),
            Load(12_000, 68, 74, "C"),
        ]

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.configure("TFrame", background=PAGE)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=PAGE, foreground=INK, font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background=PANEL, foreground=INK, font=("Segoe UI", 10))
        style.configure(
            "Title.TLabel", background=INK, foreground="#ffffff", font=("Segoe UI", 20, "bold")
        )
        style.configure(
            "Subtitle.TLabel", background=INK, foreground="#d2d7da", font=("Segoe UI", 10)
        )
        style.configure(
            "MetricTitle.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9)
        )
        style.configure(
            "MetricValue.TLabel", background=PANEL, foreground=INK, font=("Segoe UI", 16, "bold")
        )
        style.configure(
            "Section.TLabel", background=PANEL, foreground=INK, font=("Segoe UI", 12, "bold")
        )
        style.configure("Treeview", rowheight=23, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TCombobox", padding=4)
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(10, 7))
        style.configure("TButton", font=("Segoe UI", 9), padding=(7, 5))

    def _build_ui(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(2, weight=1)

        header = tk.Frame(self.root, bg=INK, padx=22, pady=13)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="CRANE OPERATOR", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="A simplified capacity-learning game · Not for real-world lift planning",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        metrics = ttk.Frame(self.root, padding=(16, 10, 16, 6))
        metrics.grid(row=1, column=0, sticky="ew")
        for column in range(4):
            metrics.grid_columnconfigure(column, weight=1, uniform="metric")
        self.timer_metric = self._metric(metrics, 0, "TIME REMAINING")
        self.score_metric = self._metric(metrics, 1, "SCORE")
        self.radius_metric = self._metric(metrics, 2, "OPERATING RADIUS")
        self.load_metric = self._metric(metrics, 3, "CURRENT LOAD")

        body = ttk.Frame(self.root, padding=(16, 4, 16, 8))
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=3, uniform="main")
        body.grid_columnconfigure(1, weight=2, uniform="main")

        scene_panel = ttk.Frame(body, style="Panel.TFrame", padding=10)
        scene_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        scene_panel.grid_rowconfigure(0, weight=1)
        scene_panel.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            scene_panel,
            background=SCENE,
            highlightthickness=0,
            width=760,
            height=440,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda _event: self.draw_scene())

        move_row = ttk.Frame(scene_panel, style="Panel.TFrame", padding=(4, 8, 4, 0))
        move_row.grid(row=1, column=0, sticky="ew")
        ttk.Label(move_row, text="Move trolley / hook:", style="Panel.TLabel").pack(
            side="left", padx=(0, 8)
        )
        for text, direction in (
            ("←", "left"),
            ("↑", "up"),
            ("↓", "down"),
            ("→", "right"),
        ):
            ttk.Button(
                move_row,
                text=text,
                width=3,
                command=lambda selected=direction: self.move(selected),
            ).pack(side="left", padx=2)
        ttk.Button(
            move_row,
            text="Pick up / Deliver  [SPACE]",
            style="Primary.TButton",
            command=self.handle_action,
        ).pack(side="right")

        side_panel = ttk.Frame(body, style="Panel.TFrame", padding=12)
        side_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        side_panel.grid_columnconfigure(0, weight=1)
        ttk.Label(side_panel, text="Round controls", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )

        control_row = ttk.Frame(side_panel, style="Panel.TFrame")
        control_row.grid(row=1, column=0, sticky="ew", pady=(8, 5))
        ttk.Label(control_row, text="Difficulty", style="Panel.TLabel").pack(side="left")
        self.difficulty_box = ttk.Combobox(
            control_row,
            values=tuple(DIFFICULTIES),
            state="readonly",
            width=10,
        )
        self.difficulty_box.set(self.difficulty)
        self.difficulty_box.pack(side="right")
        self.difficulty_box.bind("<<ComboboxSelected>>", self.change_difficulty)

        button_row = ttk.Frame(side_panel, style="Panel.TFrame")
        button_row.grid(row=2, column=0, sticky="ew", pady=(2, 8))
        self.start_button = ttk.Button(
            button_row, text="Start", style="Primary.TButton", command=self.start_game
        )
        self.start_button.pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(button_row, text="Restart", command=self.restart_game).pack(
            side="left", expand=True, fill="x", padx=(4, 0)
        )

        self.session_label = ttk.Label(
            side_panel, text="Ready to start", style="Panel.TLabel", font=("Segoe UI", 10, "bold")
        )
        self.session_label.grid(row=3, column=0, sticky="w", pady=(0, 8))
        self.status_label = tk.Label(
            side_panel,
            text="",
            bg="#f1f3f4",
            fg=INK,
            font=("Segoe UI", 9),
            justify="left",
            anchor="w",
            wraplength=360,
            padx=8,
            pady=7,
        )
        self.status_label.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        ttk.Separator(side_panel).grid(row=5, column=0, sticky="ew", pady=6)
        ttk.Label(side_panel, text="Live lift capacity", style="Section.TLabel").grid(
            row=6, column=0, sticky="w"
        )
        self.capacity_summary = ttk.Label(side_panel, text="", style="Panel.TLabel")
        self.capacity_summary.grid(row=7, column=0, sticky="w", pady=(4, 0))
        self.safety_label = tk.Label(
            side_panel,
            text="NO LOAD",
            bg="#e8ecee",
            fg=INK,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=4,
        )
        self.safety_label.grid(row=8, column=0, sticky="w", pady=(5, 3))
        self.meter = tk.Canvas(side_panel, height=15, background="#e1e5e7", highlightthickness=0)
        self.meter.grid(row=9, column=0, sticky="ew", pady=(1, 7))
        self.meter.bind("<Configure>", lambda _event: self.update_capacity_display())

        self.chart_notebook = ttk.Notebook(side_panel)
        self.chart_notebook.grid(row=10, column=0, sticky="nsew", pady=(6, 0))
        side_panel.grid_rowconfigure(10, weight=1)

        chart_tab = tk.Frame(self.chart_notebook, bg=PANEL, padx=6, pady=5)
        self.chart_notebook.add(chart_tab, text="Load chart")
        self.chart_labels: list[tk.Label] = []
        for row, (chart_radius, capacity) in enumerate(LOAD_CHART):
            chart_label = tk.Label(
                chart_tab,
                text=f"{chart_radius:>3} ft     {capacity:>7,} lb",
                bg=PANEL,
                fg=INK,
                font=("Consolas", 9),
                anchor="w",
                padx=6,
                pady=2,
            )
            chart_label.grid(row=row, column=0, sticky="ew")
            self.chart_labels.append(chart_label)

        graph_tab = ttk.Frame(self.chart_notebook, padding=2)
        self.chart_notebook.add(graph_tab, text="Interactive graph")
        self._build_capacity_graph(graph_tab)
        self.chart_notebook.select(graph_tab)

        history_panel = ttk.Frame(self.root, style="Panel.TFrame", padding=(14, 8, 14, 10))
        history_panel.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 8))
        history_panel.grid_columnconfigure(0, weight=1)
        ttk.Label(history_panel, text="Lift history · current round", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 5)
        )
        self.history_tree = ttk.Treeview(
            history_panel,
            columns=("weight", "radius", "percentage", "outcome"),
            show="headings",
            height=4,
        )
        for column, title, width in (
            ("weight", "Load weight", 180),
            ("radius", "Radius at outcome", 180),
            ("percentage", "Capacity used", 180),
            ("outcome", "Outcome", 180),
        ):
            self.history_tree.heading(column, text=title)
            self.history_tree.column(column, width=width, anchor="center")
        self.history_tree.grid(row=1, column=0, sticky="ew")
        scrollbar = ttk.Scrollbar(
            history_panel, orient="vertical", command=self.history_tree.yview
        )
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        ttk.Button(
            history_panel,
            text="Export Lift History",
            command=self.export_history,
        ).grid(row=2, column=0, sticky="e", pady=(6, 0))

        footer = tk.Label(
            self.root,
            text="Arrow keys move the crane · Space picks up or delivers · Each movement step is 1 ft",
            bg=PAGE,
            fg=MUTED,
            font=("Segoe UI", 9),
            pady=3,
        )
        footer.grid(row=4, column=0, sticky="ew")

    @staticmethod
    def _metric(parent: ttk.Frame, column: int, title: str) -> ttk.Label:
        card = ttk.Frame(parent, style="Panel.TFrame", padding=(12, 8))
        card.grid(row=0, column=column, sticky="ew", padx=4)
        ttk.Label(card, text=title, style="MetricTitle.TLabel").pack(anchor="w")
        value = ttk.Label(card, text="—", style="MetricValue.TLabel")
        value.pack(anchor="w", pady=(2, 0))
        return value

    def _bind_keys(self) -> None:
        for key, direction in (
            ("Left", "left"),
            ("Right", "right"),
            ("Up", "up"),
            ("Down", "down"),
        ):
            self.root.bind_all(
                f"<KeyPress-{key}>",
                lambda event, selected=direction: self._key_move(event, selected),
            )
        self.root.bind_all("<space>", self._key_action)

    def _key_move(self, _event: tk.Event, direction: str) -> str:
        self.move(direction)
        return "break"

    def _key_action(self, _event: tk.Event) -> str:
        self.handle_action()
        return "break"

    def set_status(self, message: str, kind: str = "info") -> None:
        colors = {
            "info": (INK, "#f1f3f4"),
            "success": (SAFE, "#e8f2ec"),
            "warning": (WARNING, "#fff3cf"),
            "error": (ALERT, "#fae9e7"),
        }
        foreground, background = colors[kind]
        self.status_label.configure(text=message, fg=foreground, bg=background)

    def _radius_x(self, radius: float) -> float:
        return 145 + (radius - self.MIN_RADIUS) * 5.7

    def _hook_y(self) -> float:
        return self.GROUND_Y - self.hook_height * 5.4

    def _transform_point(self, x: float, y: float, crane: bool) -> tuple[float, float]:
        if crane and self.tip_angle:
            pivot_x, pivot_y = self.CRANE_PIVOT
            dx, dy = x - pivot_x, y - pivot_y
            cosine, sine = math.cos(self.tip_angle), math.sin(self.tip_angle)
            x = pivot_x + dx * cosine - dy * sine
            y = pivot_y + dx * sine + dy * cosine

        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        scale = min(width / self.SCENE_WIDTH, height / self.SCENE_HEIGHT)
        offset_x = (width - self.SCENE_WIDTH * scale) / 2
        offset_y = (height - self.SCENE_HEIGHT * scale) / 2
        return offset_x + x * scale, offset_y + y * scale

    def _line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        *,
        fill: str = INK,
        width: int = 2,
        crane: bool = False,
        dash: tuple[int, int] | None = None,
    ) -> None:
        points = (*self._transform_point(x1, y1, crane), *self._transform_point(x2, y2, crane))
        options: dict[str, object] = {"fill": fill, "width": width}
        if dash:
            options["dash"] = dash
        self.canvas.create_line(*points, **options)

    def _polygon(
        self, points: tuple[tuple[float, float], ...], *, fill: str, outline: str = INK,
        crane: bool = False,
    ) -> None:
        transformed = [
            coordinate
            for point in points
            for coordinate in self._transform_point(point[0], point[1], crane)
        ]
        self.canvas.create_polygon(*transformed, fill=fill, outline=outline, width=2)

    def _oval(
        self, x1: float, y1: float, x2: float, y2: float, *, fill: str,
        outline: str = INK, crane: bool = False,
    ) -> None:
        first = self._transform_point((x1 + x2) / 2, (y1 + y2) / 2, crane)
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        scale = min(width / self.SCENE_WIDTH, height / self.SCENE_HEIGHT)
        rx, ry = (x2 - x1) * scale / 2, (y2 - y1) * scale / 2
        self.canvas.create_oval(
            first[0] - rx, first[1] - ry, first[0] + rx, first[1] + ry,
            fill=fill, outline=outline, width=2,
        )

    def _text(
        self, x: float, y: float, text: str, *, fill: str = INK, size: int = 10,
        bold: bool = False, anchor: str = "center", crane: bool = False,
    ) -> None:
        tx, ty = self._transform_point(x, y, crane)
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        scale = min(width / self.SCENE_WIDTH, height / self.SCENE_HEIGHT)
        self.canvas.create_text(
            tx,
            ty,
            text=text,
            fill=fill,
            font=("Segoe UI", max(7, round(size * scale)), "bold" if bold else "normal"),
            anchor=anchor,
        )

    def draw_scene(self) -> None:
        if not hasattr(self, "canvas"):
            return
        self.canvas.delete("all")
        width, height = max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)
        scale = min(width / self.SCENE_WIDTH, height / self.SCENE_HEIGHT)
        origin_x = (width - self.SCENE_WIDTH * scale) / 2
        origin_y = (height - self.SCENE_HEIGHT * scale) / 2
        self.canvas.create_rectangle(
            origin_x, origin_y, origin_x + self.SCENE_WIDTH * scale,
            origin_y + self.SCENE_HEIGHT * scale, fill=SCENE, outline="",
        )

        self._text(25, 22, "CONSTRUCTION SITE", fill=MUTED, size=9, bold=True, anchor="w")
        self._line(0, self.GROUND_Y, self.SCENE_WIDTH, self.GROUND_Y, fill="#505b60", width=4)
        self._polygon(
            ((0, self.GROUND_Y + 2), (self.SCENE_WIDTH, self.GROUND_Y + 2),
             (self.SCENE_WIDTH, self.SCENE_HEIGHT), (0, self.SCENE_HEIGHT)),
            fill="#aeb7ba",
            outline="#aeb7ba",
        )
        for x in range(22, self.SCENE_WIDTH, 54):
            self._line(x, self.GROUND_Y + 22, x + 24, self.GROUND_Y + 22, fill="#98a2a6", width=1)

        # Delivery markers and staged loads remain fixed while the trolley moves.
        for load in self.loads:
            target_x = self._radius_x(load.target_radius)
            self._oval(target_x - 17, self.GROUND_Y - 10, target_x + 17, self.GROUND_Y + 10,
                       fill="#e8f2ec", outline=SAFE)
            self._text(target_x, self.GROUND_Y + 20, f"TARGET {load.target_name}", fill=SAFE,
                       size=8, bold=True)
            if load.available and load is not self.carried_load:
                load_x = self._radius_x(load.pickup_radius)
                self._polygon(
                    ((load_x - 15, self.GROUND_Y - 36), (load_x + 15, self.GROUND_Y - 36),
                     (load_x + 15, self.GROUND_Y - 5), (load_x - 15, self.GROUND_Y - 5)),
                    fill=YELLOW,
                )
                self._line(load_x - 14, self.GROUND_Y - 27, load_x + 14, self.GROUND_Y - 27,
                           fill="#bd8a00", width=1)
                self._text(load_x, self.GROUND_Y - 21, f"{load.weight // 1000}k",
                           size=9, bold=True)

        # Tower and jib form one transformable crane assembly.
        self._polygon(((103, 70), (137, 70), (137, 358), (103, 358)), fill=YELLOW, crane=True)
        self._line(103, 110, 137, 145, fill=INK, width=2, crane=True)
        self._line(137, 110, 103, 145, fill=INK, width=2, crane=True)
        self._line(103, 175, 137, 210, fill=INK, width=2, crane=True)
        self._line(137, 175, 103, 210, fill=INK, width=2, crane=True)
        self._line(103, 240, 137, 275, fill=INK, width=2, crane=True)
        self._line(137, 240, 103, 275, fill=INK, width=2, crane=True)
        self._polygon(((102, 69), (755, 69), (755, 87), (102, 87)), fill=YELLOW, crane=True)
        self._line(137, 69, 170, 45, fill=INK, width=2, crane=True)
        self._line(170, 45, 205, 69, fill=INK, width=2, crane=True)
        self._line(205, 69, 245, 45, fill=INK, width=2, crane=True)
        self._line(245, 45, 285, 69, fill=INK, width=2, crane=True)
        for brace_x in range(300, 740, 65):
            self._line(brace_x, 69, brace_x + 32, 87, fill=INK, width=1, crane=True)
        self._polygon(((48, 69), (103, 69), (103, 87), (48, 87)), fill="#4a5357", crane=True)
        self._polygon(((91, 350), (149, 350), (157, 368), (84, 368)), fill="#4a5357", crane=True)

        trolley_x = self._radius_x(self.radius)
        self._polygon(
            ((trolley_x - 11, 62), (trolley_x + 11, 62), (trolley_x + 11, 89),
             (trolley_x - 11, 89)),
            fill="#333a3e",
            crane=True,
        )
        hook_y = self._hook_y()
        self._line(trolley_x, 87, trolley_x, hook_y - 10, fill=INK, width=2, crane=True)
        self._line(trolley_x - 7, hook_y - 8, trolley_x, hook_y, fill=INK, width=3, crane=True)
        self._line(trolley_x, hook_y, trolley_x + 7, hook_y - 8, fill=INK, width=3, crane=True)

        if self.carried_load:
            self._polygon(
                ((trolley_x - 16, hook_y + 3), (trolley_x + 16, hook_y + 3),
                 (trolley_x + 16, hook_y + 34), (trolley_x - 16, hook_y + 34)),
                fill=YELLOW,
                crane=True,
            )
            self._text(trolley_x, hook_y + 19, f"{self.carried_load.weight // 1000}k",
                       size=9, bold=True, crane=True)

        self._line(trolley_x, 96, trolley_x, self.GROUND_Y - 44, fill="#78848a", width=1, dash=(3, 4))
        self._text(28, 48, "RADIUS", fill=MUTED, size=8, bold=True, anchor="w")
        self._text(28, 64, f"{self.radius} ft", size=11, bold=True, anchor="w")
        if self.game_over:
            banner = "CRANE TIP-OVER" if self.tipped_over else "TIME EXPIRED"
            color = ALERT if self.tipped_over else INK
            self.canvas.create_rectangle(
                width * 0.28, height * 0.12, width * 0.72, height * 0.2,
                fill=color, outline="",
            )
            self.canvas.create_text(
                width * 0.5, height * 0.16, text=banner, fill="#ffffff",
                font=("Segoe UI", 14, "bold"),
            )

    def render(self) -> None:
        self.timer_metric.configure(text=format_time(self.seconds_remaining))
        self.score_metric.configure(text=str(self.score))
        self.radius_metric.configure(text=f"{self.radius} ft")
        self.load_metric.configure(
            text=f"{self.carried_load.weight:,} lb" if self.carried_load else "None"
        )
        self.difficulty_box.configure(state="disabled" if self.game_active else "readonly")
        self.start_button.configure(state="disabled" if self.game_active or self.game_over else "normal")
        self.draw_scene()
        self.update_capacity_display()
        self.update_capacity_graph()

    def _build_capacity_graph(self, parent: ttk.Frame) -> None:
        self.capacity_figure = Figure(figsize=(4.5, 2.8), dpi=90, facecolor=PANEL)
        self.capacity_axes = self.capacity_figure.add_subplot(111)
        self.capacity_axes.set_facecolor("#fbfcfc")
        step_radii, step_capacities = capacity_step_points()
        self.capacity_axes.plot(
            step_radii,
            step_capacities,
            color=YELLOW_DARK,
            linewidth=2.2,
            label="Allowed capacity",
        )
        self.capacity_axes.set_xlim(50, 150)
        self.capacity_axes.set_ylim(0, 22_000)
        self.capacity_axes.set_xticks([radius for radius, _capacity in LOAD_CHART])
        self.capacity_axes.set_yticks(range(0, 20_001, 5_000))
        self.capacity_axes.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        self.capacity_axes.set_xlabel("Operating radius (ft)", fontsize=8)
        self.capacity_axes.set_ylabel("Allowed load (lb)", fontsize=8)
        self.capacity_axes.set_title("Crane capacity by radius", fontsize=10, color=INK)
        self.capacity_axes.tick_params(labelsize=8)
        self.capacity_axes.grid(True, color="#d9dfe1", linewidth=0.7)
        self.current_radius_line = self.capacity_axes.axvline(
            self.radius, color=INK, linestyle="--", linewidth=1.2, label="Current radius"
        )
        self.current_capacity_point, = self.capacity_axes.plot(
            [self.radius],
            [capacity_for_radius(self.radius)],
            linestyle="none",
            marker="s",
            markersize=7,
            color=SAFE,
            label="Capacity at radius",
        )
        self.current_load_point, = self.capacity_axes.plot(
            [],
            [],
            linestyle="none",
            marker="^",
            markersize=8,
            color=ALERT,
            label="Current load",
        )
        self.graph_readout = self.capacity_axes.text(
            0.03,
            0.97,
            "",
            transform=self.capacity_axes.transAxes,
            verticalalignment="top",
            fontsize=8,
            color=INK,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": PANEL, "edgecolor": "#cbd2d5"},
        )
        self.capacity_axes.legend(loc="upper right", fontsize=7, framealpha=0.9)
        self.capacity_figure.subplots_adjust(left=0.18, right=0.98, top=0.86, bottom=0.2)

        self.capacity_canvas = FigureCanvasTkAgg(self.capacity_figure, master=parent)
        self.capacity_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.capacity_toolbar = NavigationToolbar2Tk(
            self.capacity_canvas, parent, pack_toolbar=False
        )
        self.capacity_toolbar.update()
        self.capacity_toolbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.update_capacity_graph()

    def update_capacity_graph(self) -> None:
        if not hasattr(self, "capacity_axes"):
            return
        capacity = capacity_for_radius(self.radius)
        self.current_radius_line.set_xdata((self.radius, self.radius))
        self.current_capacity_point.set_data((self.radius,), (capacity,))
        if self.carried_load:
            load_weight = self.carried_load.weight
            self.current_load_point.set_data((self.radius,), (load_weight,))
            load_description = f"Current load: {load_weight:,} lb"
        else:
            self.current_load_point.set_data((), ())
            load_description = "Current load: None"
        self.graph_readout.set_text(
            f"Radius: {self.radius} ft\nCapacity: {capacity:,} lb\n{load_description}"
        )
        self.capacity_canvas.draw_idle()

    def update_capacity_display(self) -> None:
        capacity = capacity_for_radius(self.radius)
        result = evaluate_capacity(self.carried_load.weight, self.radius) if self.carried_load else None
        if result is None:
            self.capacity_summary.configure(
                text=f"Radius {self.radius} ft · Allowed capacity {capacity:,} lb"
            )
            self.safety_label.configure(text="NO LOAD", fg=INK, bg="#e8ecee")
            percentage = 0.0
        else:
            self.capacity_summary.configure(
                text=f"Allowed {capacity:,} lb · Utilization {result.percentage:.2f}%"
            )
            if result.tip_over:
                text, foreground, background = "OVER CAPACITY · TIP-OVER", "#ffffff", ALERT
            elif result.warning:
                text, foreground, background = "CAPACITY WARNING", WARNING, "#fff3cf"
            else:
                text, foreground, background = "WITHIN CAPACITY", SAFE, "#e8f2ec"
            self.safety_label.configure(text=text, fg=foreground, bg=background)
            percentage = min(result.percentage, 100.0)

        self.meter.delete("all")
        width = max(self.meter.winfo_width(), 1)
        height = max(self.meter.winfo_height(), 1)
        fill_width = width * percentage / 100
        color = ALERT if result and result.tip_over else WARNING if result and result.warning else SAFE
        if fill_width:
            self.meter.create_rectangle(0, 0, fill_width, height, fill=color, outline="")
        for fraction in (0.9, 1.0):
            marker_x = width * fraction
            self.meter.create_line(marker_x, 0, marker_x, height, fill="#ffffff", width=2)

        selected_radius = next(
            radius for radius, chart_capacity in LOAD_CHART if capacity == chart_capacity
        )
        for (chart_radius, _capacity), label in zip(LOAD_CHART, self.chart_labels):
            label.configure(
                bg="#fff1bd" if chart_radius == selected_radius else PANEL,
                font=("Consolas", 9, "bold" if chart_radius == selected_radius else "normal"),
            )

    def change_difficulty(self, _event: tk.Event | None = None) -> None:
        if self.game_active:
            return
        self.difficulty = self.difficulty_box.get()
        self.seconds_remaining = DIFFICULTIES[self.difficulty]["seconds"]
        if not self.game_over:
            self.session_label.configure(text=f"Ready · {self.difficulty} round")
        tolerance = DIFFICULTIES[self.difficulty]["tolerance"]
        self.set_status(
            f"{self.difficulty}: {self.seconds_remaining} seconds · "
            f"{tolerance} ft pickup/delivery tolerance. Capacity rules are unchanged."
        )
        self.render()

    def start_game(self) -> None:
        if self.game_active or self.game_over:
            return
        self.game_active = True
        self.session_label.configure(text=f"In progress · {self.difficulty}")
        self.set_status(f"{self.difficulty} round started. Deliver each load to its marked target.")
        self.render()
        self._schedule_timer()

    def _schedule_timer(self) -> None:
        self.timer_job = self.root.after(1000, self._timer_tick)

    def _timer_tick(self) -> None:
        self.timer_job = None
        if not self.game_active:
            return
        self.seconds_remaining = max(0, self.seconds_remaining - 1)
        self.render()
        if self.seconds_remaining == 0:
            self.finish_game("Time expired. The round is over.", tipped_over=False)
        else:
            self._schedule_timer()

    def move(self, direction: str) -> None:
        if not self.game_active:
            return
        old_radius, old_height = self.radius, self.hook_height
        if direction == "left":
            self.radius = max(self.MIN_RADIUS, self.radius - 1)
        elif direction == "right":
            self.radius = min(self.MAX_RADIUS, self.radius + 1)
        elif direction == "up":
            self.hook_height = min(self.MAX_HEIGHT, self.hook_height + 1)
        elif direction == "down":
            self.hook_height = max(self.MIN_HEIGHT, self.hook_height - 1)
        else:
            return

        self.render()
        if self.carried_load:
            result = evaluate_capacity(self.carried_load.weight, self.radius)
            if result.tip_over:
                self.finish_game(
                    f"Load is at {result.percentage:.2f}% of the {result.capacity:,} lb capacity.",
                    tipped_over=True,
                )
                return
            if result.warning:
                self.set_status(
                    f"Capacity warning: load uses {result.percentage:.2f}% of "
                    f"{result.capacity:,} lb capacity.",
                    "warning",
                )
                return

        if self.radius != old_radius or self.hook_height != old_height:
            self.set_status(f"Operating radius {self.radius} ft · hook height {self.hook_height} ft.")
        elif direction in ("left", "right"):
            self.set_status(f"Operating radius limit reached: {self.radius} ft.")
        else:
            self.set_status(f"Hook height limit reached: {self.hook_height} ft.")

    def handle_action(self) -> None:
        if not self.game_active:
            message = "Round over. Press Restart to play again." if self.game_over else "Press Start to begin."
            self.set_status(message)
            return

        tolerance = DIFFICULTIES[self.difficulty]["tolerance"]
        if self.carried_load is None:
            candidates = [
                (game_distance(self.radius, self.hook_height, load.pickup_radius), load)
                for load in self.loads
                if load.available and not load.delivered
            ]
            candidates = [
                candidate for candidate in candidates
                if candidate[0] <= tolerance and self.hook_height <= 1
            ]
            if not candidates:
                if self.hook_height > 1:
                    self.set_status("Lower the hook to within 1 ft of ground level before pickup.", "error")
                else:
                    self.set_status(
                        f"No available load is within {tolerance} ft of the hook.",
                        "error",
                    )
                return

            _, self.carried_load = min(candidates, key=lambda candidate: candidate[0])
            self.carried_load.available = False
            self.render()
            result = evaluate_capacity(self.carried_load.weight, self.radius)
            if result.tip_over:
                self.finish_game(
                    f"Load is at {result.percentage:.2f}% of the {result.capacity:,} lb capacity.",
                    tipped_over=True,
                )
            elif result.warning:
                self.set_status(
                    f"Capacity warning: load uses {result.percentage:.2f}% of "
                    f"{result.capacity:,} lb capacity.",
                    "warning",
                )
            else:
                self.set_status(
                    f"{self.carried_load.weight:,} lb load picked up. Move to "
                    f"Target {self.carried_load.target_name} and lower the hook.",
                    "success",
                )
            return

        load = self.carried_load
        distance = game_distance(self.radius, self.hook_height, load.target_radius)
        if distance > tolerance or self.hook_height > 1:
            if self.hook_height > 1:
                self.set_status("Lower the hook to within 1 ft of ground level before delivery.", "error")
            else:
                self.set_status(
                    f"Move within {tolerance} ft of Target {load.target_name} before delivery.",
                    "error",
                )
            return

        self._record_lift(load, "Successful")
        load.delivered = True
        self.carried_load = None
        self.score += 100
        self.render()
        self.set_status(f"{load.weight:,} lb load delivered to Target {load.target_name}. +100 points.", "success")

    def _record_lift(self, load: Load, outcome: str) -> None:
        result = evaluate_capacity(load.weight, self.radius)
        entry = (load.weight, self.radius, result.percentage, outcome)
        self.lift_history.append(entry)
        self.history_tree.insert(
            "",
            "end",
            values=(f"{load.weight:,} lb", f"{self.radius} ft",
                    f"{result.percentage:.2f}%", outcome),
        )

    def export_history(self) -> None:
        if not self.lift_history:
            self.set_status("There is no lift history to export.", "warning")
            return

        file_path = filedialog.asksaveasfilename(
            title="Export Lift History",
            defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not file_path:
            self.set_status("CSV export canceled.")
            return

        try:
            write_lift_history_csv(file_path, self.lift_history)
        except OSError as error:
            messagebox.showerror(
                "CSV Export Failed",
                f"Could not save lift history:\n{error}",
                parent=self.root,
            )
            self.set_status("CSV export failed. Check the file location and permissions.", "error")
            return

        self.set_status(
            f"Exported {len(self.lift_history)} lift record(s) to CSV.",
            "success",
        )

    def finish_game(self, message: str, *, tipped_over: bool) -> None:
        if self.game_over:
            return
        if self.carried_load:
            self._record_lift(self.carried_load, "Failed")
        self.game_active = False
        self.game_over = True
        self.tipped_over = tipped_over
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        self.session_label.configure(text="Game over · Crane tipped over" if tipped_over else "Game over · Time expired")
        self.render()
        self.set_status(message, "error")
        if tipped_over:
            self.tip_angle = 0.0
            self._animate_tip()

    def _animate_tip(self) -> None:
        self.tip_angle = min(self.TIP_ANGLE, self.tip_angle + 0.065)
        self.draw_scene()
        if self.tip_angle < self.TIP_ANGLE:
            self.animation_job = self.root.after(45, self._animate_tip)
        else:
            self.animation_job = None

    def restart_game(self) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        if self.animation_job is not None:
            self.root.after_cancel(self.animation_job)
            self.animation_job = None
        self.radius = self.INITIAL_RADIUS
        self.hook_height = self.INITIAL_HEIGHT
        self.loads = self._new_loads()
        self.carried_load = None
        self.score = 0
        self.lift_history.clear()
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        self.seconds_remaining = DIFFICULTIES[self.difficulty]["seconds"]
        self.game_active = False
        self.game_over = False
        self.tipped_over = False
        self.tip_angle = 0.0
        self.session_label.configure(text=f"Ready · {self.difficulty} round")
        self.render()
        self.set_status(f"New {self.difficulty} round ready. Press Start to begin.")


def main() -> None:
    root = tk.Tk()
    CraneOperatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
