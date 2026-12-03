
import tkinter as tk
from tkinter import ttk
import math

from ui.dashboard_runtime import DashboardRuntime


class JarvisDashboard:
    """Professional desktop dashboard for JARVIS AI."""

    BG = "#070C18"
    PANEL = "#0D1728"
    PANEL_LIGHT = "#152640"
    BORDER = "#263B59"
    TEXT = "#EAF2FF"
    MUTED = "#91A7C3"
    ACCENT = "#36D9F2"
    GREEN = "#34D399"
    ORANGE = "#FBBF24"

    SHUTDOWN_POLL_INTERVAL_MS = 100
    SHUTDOWN_MAX_WAIT_ATTEMPTS = 50

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self._close_requested = False
        self._shutdown_wait_attempts = 0
        self.active_page = "Dashboard"
        self._orb_phase = 0
        self._orb_animation_id = None

        self.root.title("JARVIS AI | Desktop Assistant")
        self.root.geometry("1366x768")
        self.root.minsize(1100, 680)
        self.root.configure(bg=self.BG)

        self._configure_styles()
        self._build_dashboard()

        self.runtime = DashboardRuntime(
            self.root,
            self,
        )

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_dashboard,
        )

    def _configure_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Jarvis.TFrame", background=self.BG)
        style.configure("Panel.TFrame", background=self.PANEL)

        style.configure(
            "Title.TLabel",
            background=self.BG,
            foreground=self.TEXT,
            font=("Segoe UI", 19, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.BG,
            foreground=self.MUTED,
            font=("Segoe UI", 9),
        )
        style.configure(
            "PanelTitle.TLabel",
            background=self.PANEL,
            foreground=self.TEXT,
            font=("Segoe UI", 11, "bold"),
        )
        style.configure(
            "Normal.TLabel",
            background=self.PANEL,
            foreground=self.TEXT,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Muted.TLabel",
            background=self.PANEL,
            foreground=self.MUTED,
            font=("Segoe UI", 9),
        )

        style.configure(
            "Accent.TButton",
            background=self.ACCENT,
            foreground="#06111F",
            font=("Segoe UI", 10, "bold"),
            padding=(16, 10),
            borderwidth=0,
            focusthickness=0,
        )
        style.map(
            "Accent.TButton",
            background=[
                ("disabled", "#28475A"),
                ("active", "#67E8F9"),
                ("pressed", "#0E9DB5"),
            ],
            foreground=[("disabled", "#8298A8"), ("!disabled", "#06111F")],
        )

        style.configure(
            "Secondary.TButton",
            background=self.PANEL_LIGHT,
            foreground=self.TEXT,
            font=("Segoe UI", 9, "bold"),
            padding=(12, 9),
            borderwidth=1,
            relief="flat",
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#203653"), ("disabled", self.PANEL)],
            foreground=[("disabled", self.MUTED)],
        )

        style.configure(
            "TEntry",
            fieldbackground="#101E33",
            background="#101E33",
            foreground=self.TEXT,
            insertcolor=self.TEXT,
            padding=(12, 11),
            borderwidth=1,
            relief="flat",
        )
        style.map(
            "TEntry",
            fieldbackground=[("focus", "#142640")],
            bordercolor=[("focus", self.ACCENT)],
        )

        style.configure(
            "TCombobox",
            fieldbackground="#101E33",
            background=self.PANEL_LIGHT,
            foreground=self.TEXT,
            arrowcolor=self.ACCENT,
            padding=7,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#101E33")],
            foreground=[("readonly", self.TEXT)],
            selectbackground=[("readonly", "#203653")],
            selectforeground=[("readonly", self.TEXT)],
        )
        self.root.option_add("*TCombobox*Listbox.background", "#101E33")
        self.root.option_add("*TCombobox*Listbox.foreground", self.TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#1A3A55")
        self.root.option_add("*TCombobox*Listbox.selectForeground", self.TEXT)

    def _build_dashboard(self) -> None:
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self._build_header()

        content = ttk.Frame(
            self.root,
            style="Jarvis.TFrame",
            padding=(18, 14, 18, 18),
        )
        content.grid(row=1, column=0, sticky="nsew")
        self.content = content

        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=0)
        content.grid_columnconfigure(1, weight=1)
        content.grid_columnconfigure(2, weight=0)

        self._build_sidebar(content)
        self._build_chat_panel(content)
        self._build_right_panel(content)

        self.page_view = tk.Frame(
            content,
            bg=self.BG,
        )
        self.page_view.grid(
            row=0,
            column=1,
            columnspan=2,
            sticky="nsew",
        )
        self.page_view.grid_remove()

        self.show_page("Dashboard")

    def _build_header(self) -> None:
        header = tk.Frame(
            self.root,
            bg="#0B172A",
            height=78,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        self.orb_canvas = tk.Canvas(
        header,
        width=58,
        height=58,
        bg="#0B172A",
        highlightthickness=0,
        bd=0,
)

        self.orb_canvas.grid(
        row=0,
        column=0,
        padx=(20, 13),
        pady=10,
)

        self._animate_orb()

        title_area = tk.Frame(header, bg="#0B172A")
        title_area.grid(row=0, column=1, sticky="w")

        tk.Label(
            title_area,
            text="JARVIS AI",
            bg="#0B172A",
            fg=self.TEXT,
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w")

        tk.Label(
            title_area,
            text="PERSONAL INTELLIGENT ASSISTANT",
            bg="#0B172A",
            fg=self.MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(1, 0))

        status_area = tk.Frame(header, bg="#0B172A")
        status_area.grid(row=0, column=2, padx=24, sticky="e")

        self.system_status = tk.Label(
            status_area,
            text="●  SYSTEM STARTING",
            bg="#0B172A",
            fg=self.ORANGE,
            font=("Segoe UI", 9, "bold"),
        )
        self.system_status.pack(anchor="e")
        tk.Label(
            status_area,
            text="LOCAL DESKTOP ENVIRONMENT",
            bg="#0B172A",
            fg=self.MUTED,
            font=("Segoe UI", 7),
        ).pack(anchor="e", pady=(3, 0))

    def _animate_orb(self) -> None:
        """Render an animated glowing JARVIS core."""

        if self._close_requested:
            return

        canvas = self.orb_canvas

        if not canvas.winfo_exists():
            return

        canvas.delete("all")

        center = 29
        phase = math.radians(self._orb_phase)

        pulse = (math.sin(phase) + 1) / 2
        radius = 13 + (pulse * 3)

        # Outer glow rings
        for offset, color in [
            (23, "#123B50"),
            (19, "#176078"),
            (15, "#168BA4"),
        ]:
            canvas.create_oval(
                center - offset,
                center - offset,
                center + offset,
                center + offset,
                outline=color,
                width=1,
            )

        # Rotating light arc
        canvas.create_arc(
            center - 22,
            center - 22,
            center + 22,
            center + 22,
            start=self._orb_phase,
            extent=95,
            style=tk.ARC,
            outline=self.ACCENT,
            width=3,
        )

        # Inner energy ring
        canvas.create_oval(
            center - radius,
            center - radius,
            center + radius,
            center + radius,
            fill="#0E526A",
            outline="#67E8F9",
            width=2,
        )

        # Bright central core
        core_radius = 5 + (pulse * 2)

        canvas.create_oval(
            center - core_radius,
            center - core_radius,
            center + core_radius,
            center + core_radius,
            fill="#C8FAFF",
            outline="#FFFFFF",
            width=1,
        )

        # Small orbiting light
        orbit_radius = 19
        light_x = center + math.cos(phase) * orbit_radius
        light_y = center + math.sin(phase) * orbit_radius

        canvas.create_oval(
            light_x - 2,
            light_y - 2,
            light_x + 2,
            light_y + 2,
            fill="#FFFFFF",
            outline=self.ACCENT,
        )

        self._orb_phase = (self._orb_phase + 8) % 360

        self._orb_animation_id = self.root.after(
            40,
            self._animate_orb,
        )

    def _build_sidebar(self, parent: ttk.Frame) -> None:
        sidebar = tk.Frame(
            parent,
            bg=self.PANEL,
            width=214,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        sidebar.grid_propagate(False)

        self.sidebar = sidebar
        self.nav_buttons = {}

        self._section_label(sidebar, "NAVIGATION")

        navigation_items = (
            ("Dashboard", "⌂"),
            ("Voice Assistant", "◖"),
            ("Conversation", "▤"),
            ("AI Agents", "✧"),
            ("Memory", "◈"),
            ("Settings", "⚙"),
        )

        for item, symbol in navigation_items:
            button = tk.Label(
                sidebar,
                text=f"  {symbol}    {item}",
                bg=self.PANEL,
                fg=self.MUTED,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
                padx=12,
                pady=13,
                cursor="hand2",
            )
            button.pack(fill="x", padx=9, pady=3)
            button.bind(
                "<Button-1>",
                lambda event, page=item: self.show_page(page),
            )
            button.bind(
                "<Enter>",
                lambda event, page=item: self._on_nav_hover(page, True),
            )
            button.bind(
                "<Leave>",
                lambda event, page=item: self._on_nav_hover(page, False),
            )
            self.nav_buttons[item] = button

        tk.Frame(
            sidebar,
            bg=self.BORDER,
            height=1,
        ).pack(fill="x", padx=14, pady=17)

        self._section_label(sidebar, "SYSTEM")
        self._sidebar_info(sidebar, "Application", "JARVIS Desktop")
        self._sidebar_info(sidebar, "Interface", "Tkinter")
        self._sidebar_info(sidebar, "AI Provider", "Gemini")
        self._sidebar_info(sidebar, "Security", "Permission protected")

        tk.Label(
            sidebar,
            text="PHASE 8  |  DASHBOARD",
            bg=self.PANEL,
            fg=self.ACCENT,
            font=("Segoe UI", 8, "bold"),
        ).pack(side="bottom", anchor="w", padx=16, pady=18)

    def _on_nav_hover(self, page: str, hovered: bool) -> None:
        """Apply hover styling without overriding the active page."""
        button = self.nav_buttons.get(page)
        if button is None or page == self.active_page:
            return

        button.configure(
            bg="#1A2D49" if hovered else self.PANEL,
            fg=self.TEXT if hovered else self.MUTED,
        )

    def show_page(self, page: str) -> None:
        """Switch between dashboard navigation pages."""
        if page not in self.nav_buttons:
            return

        for name, button in self.nav_buttons.items():
            selected = name == page
            button.configure(
                bg="#1A2D49" if selected else self.PANEL,
                fg=self.ACCENT if selected else self.MUTED,
            )

        self.page_view.grid_remove()

        if page == "Dashboard":
            self.center.grid()
            self.right_panel.grid()
            self.center_title.configure(text="Welcome to JARVIS")
            self.center_subtitle.configure(
                text="Your personal AI assistant dashboard"
            )
        elif page == "Conversation":
            self.center.grid()
            self.right_panel.grid_remove()
            self.center_title.configure(text="Conversation")
            self.center_subtitle.configure(
                text="Chat with your JARVIS AI assistant"
            )
        elif page == "Voice Assistant":
            self.center.grid()
            self.right_panel.grid_remove()
            self.center_title.configure(text="Voice Assistant")
            self.center_subtitle.configure(
                text="Use Push to Talk to communicate with JARVIS"
            )
        else:
            self.center.grid_remove()
            self.right_panel.grid_remove()
            self._render_navigation_page(page)
            self.page_view.grid(
                row=0,
                column=1,
                columnspan=2,
                sticky="nsew",
                padx=(0, 12),
            )

        self.active_page = page

    def _render_navigation_page(self, page: str) -> None:
        """Render information for the selected navigation page."""

        for widget in self.page_view.winfo_children():
            widget.destroy()

        descriptions = {
            "AI Agents": "Available AI agents in JARVIS",
            "Memory": "Your locally stored JARVIS memories",
            "Settings": "Application configuration and system status",
        }

        tk.Label(
            self.page_view,
            text=page,
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 21, "bold"),
        ).pack(
            anchor="w",
            pady=(4, 6),
        )

        tk.Label(
            self.page_view,
            text=descriptions.get(page, ""),
            bg=self.BG,
            fg=self.MUTED,
            font=("Segoe UI", 10),
        ).pack(
            anchor="w",
            pady=(0, 20),
        )

        if page == "AI Agents":
            agents = (
                ("Research Agent", "Web research", self.ACCENT),
                ("Coding Agent", "Code generation", self.GREEN),
                ("Analysis Agent", "Reasoning and analysis", self.ORANGE),
                ("General Agent", "General assistance", self.MUTED),
            )

            for name, description, color in agents:
                self._agent_card(
                    self.page_view,
                    name,
                    description,
                    color,
                )

        elif page == "Memory":
            self._section_label(
                self.page_view,
                "MEMORY STATUS",
            )

            current_count = self.memory_count.cget("text")

            self.memory_page_count = tk.Label(
                self.page_view,
                text=current_count,
                bg=self.PANEL,
                fg=self.TEXT,
                font=("Segoe UI", 18, "bold"),
                padx=18,
                pady=18,
            )
            self.memory_page_count.pack(
                anchor="w",
                fill="x",
                pady=8,
            )

            tk.Label(
                self.page_view,
                text="Memories are stored locally using SQLite.",
                bg=self.BG,
                fg=self.MUTED,
                font=("Segoe UI", 10),
            ).pack(
                anchor="w",
                pady=8,
            )

        elif page == "Settings":
            self._section_label(
                self.page_view,
                "APPLICATION",
            )

            self._sidebar_info(
                self.page_view,
                "Application",
                "JARVIS Desktop",
            )
            self._sidebar_info(
                self.page_view,
                "Interface",
                "Tkinter",
            )
            self._sidebar_info(
                self.page_view,
                "AI Provider",
                "Gemini",
            )

            self._section_label(
                self.page_view,
                "SECURITY STATUS",
            )

            self.settings_security_status = tk.Label(
                self.page_view,
                text=self.security_status.cget("text"),
                bg=self.PANEL,
                fg=self.ORANGE,
                font=("Segoe UI", 10),
                justify="left",
                wraplength=600,
                padx=14,
                pady=14,
            )
            self.settings_security_status.pack(
                anchor="w",
                fill="x",
            )

    def _section_label(self, parent: tk.Widget, text: str) -> None:
        try:
            parent_bg = parent.cget("bg")
        except tk.TclError:
            parent_bg = self.PANEL

        tk.Label(
            parent,
            text=text,
            bg=parent_bg,
            fg=self.ACCENT,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(19, 9))

    def _sidebar_info(
        self,
        parent: tk.Widget,
        label: str,
        value: str,
    ) -> None:
        try:
            parent_bg = parent.cget("bg")
        except tk.TclError:
            parent_bg = self.PANEL

        frame = tk.Frame(parent, bg=parent_bg)
        frame.pack(fill="x", padx=16, pady=6)

        tk.Label(
            frame,
            text=label.upper(),
            bg=parent_bg,
            fg=self.MUTED,
            font=("Segoe UI", 7, "bold"),
        ).pack(anchor="w")

        tk.Label(
            frame,
            text=value,
            bg=parent_bg,
            fg=self.TEXT,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 0))

    def _build_chat_panel(self, parent: ttk.Frame) -> None:
        center = tk.Frame(parent, bg=self.BG)
        center.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(0, 14),
        )
        self.center = center

        center.grid_rowconfigure(2, weight=1)
        center.grid_columnconfigure(0, weight=1)

        self.center_title = tk.Label(
            center,
            text="Welcome to JARVIS",
            bg=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 21, "bold"),
        )
        self.center_title.grid(row=0, column=0, sticky="w")

        self.center_subtitle = tk.Label(
            center,
            text="Your personal AI assistant dashboard",
            bg=self.BG,
            fg=self.MUTED,
            font=("Segoe UI", 9),
        )
        self.center_subtitle.grid(
            row=1,
            column=0,
            sticky="w",
            pady=(5, 16),
        )

        conversation = tk.Frame(
            center,
            bg=self.PANEL,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        conversation.grid(row=2, column=0, sticky="nsew")
        conversation.grid_rowconfigure(1, weight=1)
        conversation.grid_columnconfigure(0, weight=1)

        conversation_header = tk.Frame(conversation, bg="#101E33")
        conversation_header.grid(row=0, column=0, sticky="ew")
        conversation_header.grid_columnconfigure(0, weight=1)

        tk.Label(
            conversation_header,
            text="  ◉  LIVE CONVERSATION",
            bg="#101E33",
            fg=self.ACCENT,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=13)

        tk.Label(
            conversation_header,
            text="ENCRYPTED SESSION  ",
            bg="#101E33",
            fg=self.MUTED,
            font=("Segoe UI", 7, "bold"),
        ).grid(row=0, column=1, padx=10)

        self.chat_display = tk.Text(
            conversation,
            bg=self.PANEL,
            fg=self.TEXT,
            font=("Segoe UI", 10),
            wrap="word",
            relief="flat",
            padx=20,
            pady=18,
            state="disabled",
            insertbackground=self.ACCENT,
            selectbackground="#244563",
            selectforeground=self.TEXT,
            borderwidth=0,
            highlightthickness=0,
            spacing1=3,
            spacing3=5,
        )
        self.chat_display.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=5,
            pady=5,
        )

        self.chat_display.tag_configure(
            "welcome",
            foreground=self.ACCENT,
            font=("Segoe UI", 11, "bold"),
            spacing1=8,
            spacing3=5,
        )
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", "JARVIS\n", "welcome")
        self.chat_display.insert(
            "end",
            "Dashboard initialized successfully.\n"
            "You can now communicate with JARVIS using the message box.\n",
        )
        self.chat_display.configure(state="disabled")

        input_panel = tk.Frame(
            center,
            bg=self.PANEL,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        input_panel.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(12, 0),
        )
        input_panel.grid_columnconfigure(0, weight=1)

        tk.Label(
            input_panel,
            text="SELECT AI AGENT",
            bg=self.PANEL,
            fg=self.MUTED,
            font=("Segoe UI", 8, "bold"),
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=14,
            pady=(11, 3),
        )

        self.agent_selector = ttk.Combobox(
            input_panel,
            values=("Auto", "Research", "Coding", "Analysis", "General"),
            state="readonly",
            width=16,
            font=("Segoe UI", 9),
        )
        self.agent_selector.set("Auto")
        self.agent_selector.grid(
            row=0,
            column=1,
            sticky="e",
            padx=12,
            pady=(8, 3),
        )

        self.message_input = ttk.Entry(
            input_panel,
            font=("Segoe UI", 10),
        )
        self.message_input.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=(12, 8),
            pady=(9, 12),
        )

        self.send_button = ttk.Button(
            input_panel,
            text="➤  Send",
            style="Accent.TButton",
            state="disabled",
        )
        self.send_button.grid(
            row=1,
            column=1,
            padx=(0, 12),
            pady=(9, 12),
        )

        controls = tk.Frame(center, bg=self.BG)
        controls.grid(row=4, column=0, sticky="ew", pady=(11, 0))

        self.voice_button = ttk.Button(
            controls,
            text="◉  Push to Talk",
            style="Secondary.TButton",
            state="disabled",
        )
        self.voice_button.pack(side="left", padx=(0, 8))

        self.start_conversation_button = ttk.Button(
            controls,
            text="▶  Start Conversation",
            style="Accent.TButton",
            state="disabled",
        )
        self.start_conversation_button.pack(side="left", padx=(0, 8))

        self.stop_conversation_button = ttk.Button(
            controls,
            text="■  Stop Conversation",
            style="Secondary.TButton",
            state="disabled",
        )
        self.stop_conversation_button.pack(side="left")

    def _build_right_panel(self, parent: ttk.Frame) -> None:
        right = tk.Frame(
            parent,
            bg=self.PANEL,
            width=248,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        right.grid(row=0, column=2, sticky="ns")
        right.grid_propagate(False)
        self.right_panel = right

        self._section_label(right, "AI AGENTS")
        agents = (
            ("Research Agent", "Web research", self.ACCENT),
            ("Coding Agent", "Code generation", self.GREEN),
            ("Analysis Agent", "Reasoning & analysis", self.ORANGE),
            ("General Agent", "General assistance", self.MUTED),
        )
        for name, description, color in agents:
            self._agent_card(right, name, description, color)

        tk.Frame(right, bg=self.BORDER, height=1).pack(
            fill="x", padx=14, pady=15
        )

        self._section_label(right, "MEMORY")
        self.memory_count = self._metric(
            right,
            "Stored memories",
            "Loading later",
        )

        self._section_label(right, "ACTIVITY")
        self.activity_status = tk.Label(
            right,
            text="Initializing AI connection...",
            bg=self.PANEL,
            fg=self.MUTED,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=210,
        )
        self.activity_status.pack(anchor="w", padx=16, pady=5)

        tk.Frame(right, bg=self.BORDER, height=1).pack(
            fill="x", padx=14, pady=15
        )

        self._section_label(right, "SECURITY")
        self.security_status = tk.Label(
            right,
            text="Checking permission system...",
            bg=self.PANEL,
            fg=self.ORANGE,
            font=("Segoe UI", 9),
            wraplength=210,
            justify="left",
        )
        self.security_status.pack(anchor="w", padx=16, pady=5)

    def _agent_card(
        self,
        parent: tk.Widget,
        name: str,
        description: str,
        color: str,
    ) -> None:
        card = tk.Frame(
            parent,
            bg=self.PANEL_LIGHT,
            highlightbackground=self.BORDER,
            highlightthickness=1,
        )
        card.pack(fill="x", padx=11, pady=4)
        card.grid_columnconfigure(1, weight=1)

        tk.Label(
            card,
            text="✧",
            bg=self.PANEL_LIGHT,
            fg=color,
            font=("Segoe UI Symbol", 16, "bold"),
        ).grid(row=0, column=0, rowspan=2, padx=(11, 9), pady=7)

        tk.Label(
            card,
            text=name,
            bg=self.PANEL_LIGHT,
            fg=self.TEXT,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=1, sticky="w", pady=(8, 1))

        tk.Label(
            card,
            text=description,
            bg=self.PANEL_LIGHT,
            fg=self.MUTED,
            font=("Segoe UI", 8),
        ).grid(row=1, column=1, sticky="w", pady=(0, 8))

    def _metric(
        self,
        parent: tk.Widget,
        label: str,
        value: str,
    ) -> tk.Label:
        try:
            parent_bg = parent.cget("bg")
        except tk.TclError:
            parent_bg = self.PANEL

        tk.Label(
            parent,
            text=label,
            bg=parent_bg,
            fg=self.MUTED,
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=16)

        metric = tk.Label(
            parent,
            text=value,
            bg=parent_bg,
            fg=self.ACCENT,
            font=("Segoe UI", 12, "bold"),
        )
        metric.pack(anchor="w", padx=16, pady=(4, 8))
        return metric

    def close_dashboard(self) -> None:
        """Begin graceful shutdown without blocking the Tkinter UI."""

        if self._close_requested:
            return

        self._close_requested = True
        orb_animation_id = getattr(self, "_orb_animation_id", None)

        if orb_animation_id is not None:
            self.root.after_cancel(orb_animation_id)
            self._orb_animation_id = None
        self._shutdown_wait_attempts = 0

        self.runtime.shutdown()
        self._wait_for_worker_shutdown()

    def _wait_for_worker_shutdown(self) -> None:
        """Wait asynchronously for the worker, with a bounded timeout."""

        if not self.runtime.is_worker_running():
            self.root.destroy()
            return

        if (
            self._shutdown_wait_attempts
            >= self.SHUTDOWN_MAX_WAIT_ATTEMPTS
        ):
            self.root.destroy()
            return

        self._shutdown_wait_attempts += 1

        self.root.after(
            self.SHUTDOWN_POLL_INTERVAL_MS,
            self._wait_for_worker_shutdown,
        )


def main() -> None:
    root = tk.Tk()
    JarvisDashboard(root)
    root.mainloop()


if __name__ == "__main__":
    main()
