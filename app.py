"""AI Resume Analyzer - beginner-friendly desktop project.

Run with: python app.py
The local scanner works without an API key. Gemini review is optional.
"""

from __future__ import annotations

import threading
import queue
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk

from resume_core import gemini_review, local_resume_analysis, read_resume_file, unique

APP_DIR = Path(__file__).resolve().parent
SAMPLE_PATH = APP_DIR / "sample_resume.txt"
SAMPLE_JD_PATH = APP_DIR / "sample_job_description.txt"


COLORS = {
    "bg": "#F4F6FA",
    "sidebar": "#111827",
    "sidebar_active": "#263249",
    "sidebar_border": "#2A3548",
    "sidebar_text": "#F7F8FC",
    "sidebar_muted": "#AAB5C5",
    "sidebar_accent": "#64D8CF",
    "panel": "#FFFFFF",
    "panel_alt": "#F7F8FC",
    "border": "#E2E7F0",
    "text": "#172033",
    "muted": "#66738A",
    "accent": "#635BDB",
    "accent_hover": "#5048C7",
    "accent_soft": "#EEEDFF",
    "cyan": "#087E82",
    "green": "#16845B",
    "yellow": "#9A6700",
    "red": "#C63E5B",
    "success_bg": "#E9F7F0",
    "warning_bg": "#FFF4D9",
    "danger_bg": "#FDECEF",
    "upload_bg": "#F6F5FF",
    "upload_border": "#DCD9FF",
    "info_bg": "#EAF7F5",
    "info_border": "#C6E9E4",
}

FONT_FAMILY = "Segoe UI"


def ui_font(size: int = 12, weight: str = "normal") -> ctk.CTkFont:
    """Use one system font family throughout the desktop interface."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")
ctk.set_widget_scaling(1.0)



class ResumeAnalyzerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ResumeIQ | AI Resume Analyzer")
        self.geometry("1280x840")
        self.minsize(980, 660)
        self.configure(fg_color=COLORS["bg"])

        self.resume_text = ""
        self.resume_name = "No resume selected"
        self.analysis: dict[str, Any] | None = None
        self.ai_result: dict[str, Any] | None = None
        self.ai_error: str | None = None
        self.ai_enabled = tk.BooleanVar(value=False)
        self._busy = False
        self._closing = False
        self._analysis_id = 0
        self._poll_after_id: str | None = None
        self._worker_results: queue.Queue[dict[str, Any]] = queue.Queue()
        self._progress_animation_ids: dict[str, str] = {}
        self._metric_animation_ids: dict[str, str] = {}
        self._scroll_animation_id: str | None = None
        self._scroll_target_y: float | None = None
        self._scroll_frame: ctk.CTkScrollableFrame | None = None
        self._current_page = "dashboard"
        self._jd_placeholder = "Paste the job description here to compare relevant keywords..."
        self._jd_placeholder_active = True
        self._status_state = ("ready", "READY TO SCAN")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main_area()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind_all("<Control-o>", self._shortcut_open_resume)
        self.bind_all("<Control-Return>", self._shortcut_analyze)
        self.show_dashboard()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=236, corner_radius=0, fg_color=COLORS["sidebar"])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(5, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=22, pady=(28, 34))
        mark = ctk.CTkLabel(brand, text="R", width=42, height=42, corner_radius=14,
                            fg_color=COLORS["accent"], text_color="white", font=ui_font(size=23, weight="bold"))
        mark.pack(side="left")
        title_box = ctk.CTkFrame(brand, fg_color="transparent")
        title_box.pack(side="left", padx=10)
        ctk.CTkLabel(title_box, text="ResumeIQ", text_color=COLORS["sidebar_text"], font=ui_font(size=18, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title_box, text="CAREER TOOLKIT", text_color=COLORS["sidebar_accent"], font=ui_font(size=9, weight="bold")).pack(anchor="w")

        ctk.CTkLabel(sidebar, text="WORKSPACE", text_color=COLORS["sidebar_muted"], font=ui_font(size=10, weight="bold")).pack(anchor="w", padx=24, pady=(0, 10))
        self.nav_dashboard = self._nav_button(sidebar, "▦   Dashboard", self.show_dashboard, selected=True)
        self.nav_how = self._nav_button(sidebar, "✦   How it works", self.show_how)

        bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=18, pady=20)
        ctk.CTkFrame(bottom, height=1, fg_color=COLORS["sidebar_border"]).pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(bottom, text="LOCAL-FIRST ANALYSIS", text_color=COLORS["sidebar_accent"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(bottom, text="Your resume stays here during\nthe local scan.", text_color=COLORS["sidebar_muted"], font=ui_font(size=11), justify="left").pack(anchor="w", pady=(6, 0))
        ctk.CTkLabel(bottom, text="CTRL + O  Upload     CTRL + ENTER  Analyze", text_color=COLORS["sidebar_muted"],
                     font=ui_font(size=9, weight="bold")).pack(anchor="w", pady=(10, 0))

    def _nav_button(self, parent: Any, text: str, command: Any, selected: bool = False) -> ctk.CTkButton:
        btn = ctk.CTkButton(parent, text=text, command=command, anchor="w", height=44,
                            corner_radius=12, fg_color=COLORS["sidebar_active"] if selected else "transparent",
                            hover_color=COLORS["sidebar_active"], text_color=COLORS["sidebar_text"] if selected else COLORS["sidebar_muted"],
                            font=ui_font(size=13, weight="bold" if selected else "normal"))
        btn.pack(fill="x", padx=14, pady=4)
        return btn

    def _build_main_area(self) -> None:
        self.main = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

    def _clear_main(self) -> None:
        for callback_id in self._progress_animation_ids.values():
            try:
                self.after_cancel(callback_id)
            except tk.TclError:
                pass
        self._progress_animation_ids.clear()
        for callback_id in self._metric_animation_ids.values():
            try:
                self.after_cancel(callback_id)
            except tk.TclError:
                pass
        self._metric_animation_ids.clear()
        if self._scroll_animation_id:
            try:
                self.after_cancel(self._scroll_animation_id)
            except tk.TclError:
                pass
            self._scroll_animation_id = None
        self._scroll_target_y = None
        for child in self.main.winfo_children():
            child.destroy()

    def _make_scroll(self) -> ctk.CTkScrollableFrame:
        scroll = ctk.CTkScrollableFrame(self.main, fg_color=COLORS["bg"], corner_radius=0,
                                       scrollbar_fg_color=COLORS["bg"], scrollbar_button_color="#CBD3E1",
                                       scrollbar_button_hover_color=COLORS["accent"])
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure((0, 1), weight=1)
        self._scroll_frame = scroll
        self._bind_smooth_scroll(scroll)
        return scroll

    def _bind_smooth_scroll(self, scroll: ctk.CTkScrollableFrame) -> None:
        """Replace CustomTkinter's immediate wheel jump with a short eased scroll."""
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")
        self.bind_all("<MouseWheel>", self._on_smooth_scroll, add=True)
        if sys.platform.startswith("linux"):
            self.bind_all("<Button-4>", self._on_smooth_scroll, add=True)
            self.bind_all("<Button-5>", self._on_smooth_scroll, add=True)

    def _on_smooth_scroll(self, event: Any) -> str | None:
        scroll = self._scroll_frame
        if scroll is None or self._closing:
            return None
        try:
            if not scroll.winfo_exists() or not scroll._check_if_valid_scroll(event.widget):
                return None
            canvas = scroll._parent_canvas
            bounds = canvas.bbox("all")
            if not bounds:
                return "break"
            content_height = max(1, bounds[3] - bounds[1])
            viewport_height = canvas.winfo_height()
            max_scroll = max(0, content_height - viewport_height)
            if max_scroll == 0:
                return "break"

            if getattr(event, "num", None) == 4:
                distance = -120.0
            elif getattr(event, "num", None) == 5:
                distance = 120.0
            elif sys.platform == "darwin":
                distance = -float(event.delta) * 10.0
            else:
                distance = -float(event.delta)
            distance = max(-720.0, min(720.0, distance))
            current_y = canvas.yview()[0] * content_height
            start_y = current_y
            if self._scroll_target_y is not None:
                start_y = self._scroll_target_y
            target_y = max(0.0, min(max_scroll, start_y + distance))

            if self._scroll_animation_id:
                self.after_cancel(self._scroll_animation_id)
                self._scroll_animation_id = None
            self._scroll_target_y = target_y
            animation_start = current_y
            duration_steps = 12

            def animate(step: int) -> None:
                if self._closing or scroll is not self._scroll_frame:
                    self._scroll_animation_id = None
                    return
                try:
                    if not canvas.winfo_exists():
                        self._scroll_animation_id = None
                        return
                    t = step / duration_steps
                    eased = 1 - (1 - t) ** 3
                    next_y = animation_start + (target_y - animation_start) * eased
                    canvas.yview_moveto(next_y / content_height)
                except tk.TclError:
                    self._scroll_animation_id = None
                    return
                if step < duration_steps:
                    self._scroll_animation_id = self.after(14, lambda: animate(step + 1))
                else:
                    self._scroll_animation_id = None
                    self._scroll_target_y = None

            self._scroll_animation_id = self.after(14, lambda: animate(1))
            return "break"
        except (AttributeError, tk.TclError):
            return None

    def _header(self, parent: Any, eyebrow: str, title: str, subtitle: str) -> None:
        head = ctk.CTkFrame(parent, fg_color="transparent")
        head.grid(row=0, column=0, columnspan=2, sticky="ew", padx=30, pady=(26, 18))
        ctk.CTkLabel(head, text=eyebrow.upper(), text_color=COLORS["cyan"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(head, text=title, text_color=COLORS["text"], font=ui_font(size=29, weight="bold")).pack(anchor="w", pady=(6, 3))
        ctk.CTkLabel(head, text=subtitle, text_color=COLORS["muted"], font=ui_font(size=12)).pack(anchor="w")
        self.header_status = ctk.CTkLabel(head, text="●  READY TO SCAN", text_color=COLORS["green"],
                              fg_color=COLORS["success_bg"], corner_radius=20, padx=13, pady=8,
                              font=ui_font(size=10, weight="bold"))
        self.header_status.place(relx=1, rely=0.05, anchor="ne")
        self._render_status()

    def _set_status(self, state: str, message: str) -> None:
        self._status_state = (state, message)
        self._render_status()

    def _render_status(self) -> None:
        if not hasattr(self, "header_status") or not self.header_status.winfo_exists():
            return
        state, message = self._status_state
        colors = {
            "ready": (COLORS["green"], COLORS["success_bg"]),
            "running": (COLORS["accent"], COLORS["accent_soft"]),
            "complete": (COLORS["green"], COLORS["success_bg"]),
            "warning": (COLORS["yellow"], COLORS["warning_bg"]),
            "error": (COLORS["red"], COLORS["danger_bg"]),
        }
        text_color, background = colors.get(state, colors["ready"])
        self.header_status.configure(text=f"●  {message}", text_color=text_color, fg_color=background)

    def _shortcut_open_resume(self, _event: Any) -> str:
        if self._busy:
            return "break"
        if self._current_page != "dashboard":
            self.show_dashboard()
            self.after_idle(self.upload_resume)
        else:
            self.upload_resume()
        return "break"

    def _shortcut_analyze(self, _event: Any) -> str:
        if self._busy:
            return "break"
        if self._current_page != "dashboard":
            self.show_dashboard()
            self.after_idle(self.start_analysis)
        else:
            self.start_analysis()
        return "break"

    def show_dashboard(self) -> None:
        if self._busy:
            return
        self._current_page = "dashboard"
        self.nav_dashboard.configure(fg_color=COLORS["sidebar_active"], text_color=COLORS["sidebar_text"])
        self.nav_how.configure(fg_color="transparent", text_color=COLORS["sidebar_muted"])
        self._clear_main()
        page = self._make_scroll()
        self._header(page, "RESUME INTELLIGENCE / OVERVIEW", "Your next role starts here.",
                     "A sharper, more confident resume begins with a clear review.")

        # Upload + role panel
        input_card = ctk.CTkFrame(page, fg_color=COLORS["panel"], corner_radius=18, border_width=1, border_color=COLORS["border"])
        input_card.grid(row=1, column=0, columnspan=2, sticky="ew", padx=30, pady=(0, 16))
        input_card.grid_columnconfigure((0, 1), weight=1)

        left = ctk.CTkFrame(input_card, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        ctk.CTkLabel(left, text="01  /  UPLOAD YOUR RESUME", text_color=COLORS["muted"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        upload_box = ctk.CTkFrame(left, fg_color=COLORS["upload_bg"], corner_radius=15, border_width=1, border_color=COLORS["upload_border"])
        upload_box.pack(fill="x", pady=(12, 10))
        upload_box.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(upload_box, text="↑", text_color=COLORS["cyan"], font=ui_font(size=28, weight="bold")).pack(pady=(12, 0))
        ctk.CTkLabel(upload_box, text="Choose a resume file", text_color=COLORS["text"], font=ui_font(size=14, weight="bold")).pack(pady=(2, 2))
        ctk.CTkLabel(upload_box, text="PDF, DOCX or TXT  ·  Text-based files work best", text_color=COLORS["muted"], font=ui_font(size=10)).pack(pady=(0, 12))
        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.pack(fill="x")
        self.upload_button = ctk.CTkButton(actions, text="Choose resume", command=self.upload_resume, height=36, corner_radius=9,
                      fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"], font=ui_font(size=12, weight="bold"))
        self.upload_button.pack(side="left")
        self.sample_button = ctk.CTkButton(actions, text="Use sample", command=self.load_sample, height=36, corner_radius=9,
                      fg_color=COLORS["panel_alt"], hover_color=COLORS["border"], text_color=COLORS["text"],
                      font=ui_font(size=12))
        self.sample_button.pack(side="left", padx=(8, 0))
        self.file_label = ctk.CTkLabel(left, text=self.resume_name, text_color=COLORS["muted"], font=ui_font(size=10), anchor="w")
        self.file_label.pack(fill="x", pady=(9, 0))

        right = ctk.CTkFrame(input_card, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 20), pady=20)
        ctk.CTkLabel(right, text="02  /  TARGET OPPORTUNITY", text_color=COLORS["muted"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(right, text="Target role", text_color=COLORS["text"], font=ui_font(size=12, weight="bold")).pack(anchor="w", pady=(13, 5))
        self.role_entry = ctk.CTkEntry(right, height=39, corner_radius=9, placeholder_text="e.g. Junior Python Developer",
                                       fg_color=COLORS["panel_alt"], border_color=(COLORS["border"], COLORS["accent"]),
                                       border_width=1, text_color=COLORS["text"])
        self.role_entry.pack(fill="x")
        ctk.CTkLabel(right, text="Job description (optional)", text_color=COLORS["text"], font=ui_font(size=12, weight="bold")).pack(anchor="w", pady=(12, 5))
        self.jd_box = ctk.CTkTextbox(right, height=96, corner_radius=9, fg_color=COLORS["panel_alt"],
                                     border_width=1, border_color=COLORS["border"], text_color=COLORS["text"],
                                     font=ui_font(size=11), wrap="word")
        self.jd_box.pack(fill="x")
        self.jd_box.insert("1.0", self._jd_placeholder)
        self.jd_box.bind("<FocusIn>", self._clear_jd_placeholder)
        self.jd_box.bind("<FocusOut>", self._restore_jd_placeholder)

        # AI settings and analyze row
        control = ctk.CTkFrame(page, fg_color=COLORS["panel"], corner_radius=16, border_width=1, border_color=COLORS["accent_soft"])
        control.grid(row=2, column=0, columnspan=2, sticky="ew", padx=30, pady=(0, 16))
        control.grid_columnconfigure(0, weight=1)
        control_left = ctk.CTkFrame(control, fg_color="transparent")
        control_left.grid(row=0, column=0, sticky="ew", padx=18, pady=15)
        ctk.CTkLabel(control_left, text="OPTIONAL: GEMINI AI REVIEW", text_color=COLORS["cyan"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        self.ai_switch = ctk.CTkSwitch(control_left, text="Add deeper AI feedback", variable=self.ai_enabled,
                                       onvalue=True, offvalue=False, progress_color=COLORS["accent"],
                                       fg_color=COLORS["border"], button_color=COLORS["panel"], button_hover_color=COLORS["cyan"],
                                       text_color=COLORS["text"], font=ui_font(size=12))
        self.ai_switch.pack(anchor="w", pady=(7, 5))
        self.api_entry = ctk.CTkEntry(control_left, height=36, width=330, show="•", placeholder_text="Gemini API key (optional)",
                                      fg_color=COLORS["panel_alt"], border_color=(COLORS["border"], COLORS["accent"]), border_width=1)
        self.api_entry.pack(anchor="w")
        ctk.CTkLabel(control_left, text="Key stays in memory. Turning this on sends resume text to Google; use only a resume you may share.",
                     text_color=COLORS["muted"], font=ui_font(size=9)).pack(anchor="w", pady=(5, 0))

        control_right = ctk.CTkFrame(control, fg_color="transparent")
        control_right.grid(row=0, column=1, sticky="e", padx=18, pady=15)
        self.analyze_button = ctk.CTkButton(control_right, text="✦   Analyze resume", command=self.start_analysis,
                                            height=46, width=190, corner_radius=11, fg_color=COLORS["accent"],
                                            hover_color=COLORS["accent_hover"], font=ui_font(size=13, weight="bold"))
        self.analyze_button.pack(anchor="e")
        self.progress_label = ctk.CTkLabel(control_right, text="Local scan works without an API key", text_color=COLORS["muted"], font=ui_font(size=10))
        self.progress_label.pack(anchor="e", pady=(7, 0))
        ctk.CTkLabel(control_right, text="Ctrl + Enter to scan", text_color=COLORS["muted"],
                     font=ui_font(size=9)).pack(anchor="e", pady=(3, 0))
        self.scan_progress = ctk.CTkProgressBar(control_right, height=5, width=190, corner_radius=4,
                                                mode="indeterminate", progress_color=COLORS["cyan"],
                                                fg_color=COLORS["panel_alt"])

        # Results title and cards
        results_head = ctk.CTkFrame(page, fg_color="transparent")
        results_head.grid(row=3, column=0, columnspan=2, sticky="ew", padx=30, pady=(6, 10))
        ctk.CTkLabel(results_head, text="YOUR REVIEW", text_color=COLORS["cyan"], font=ui_font(size=10, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(results_head, text="Resume health snapshot", text_color=COLORS["text"], font=ui_font(size=19, weight="bold")).pack(anchor="w", pady=(3, 0))

        cards = ctk.CTkFrame(page, fg_color="transparent")
        cards.grid(row=4, column=0, columnspan=2, sticky="ew", padx=30)
        cards.grid_columnconfigure((0, 1, 2), weight=1)
        self.score_value = self._metric_card(cards, 0, "ATS READINESS ESTIMATE", "—", "Checklist-based, not a hiring prediction", COLORS["accent"])
        self.keyword_value = self._metric_card(cards, 1, "ROLE KEYWORD MATCH", "—", "Compared with your target role", COLORS["cyan"])
        self.words_value = self._metric_card(cards, 2, "RESUME WORD COUNT", "—", "Common resume range: 250–900", COLORS["green"])

        # Detailed results
        self._build_score_breakdown(page, row=5)
        self._build_keyword_panel(page, row=6)

        details = ctk.CTkFrame(page, fg_color="transparent")
        details.grid(row=7, column=0, columnspan=2, sticky="ew", padx=30, pady=(16, 28))
        details.grid_columnconfigure((0, 1), weight=1)
        self.strength_box = self._result_panel(details, 0, "✦  What's working", "Strengths and signals that are already present.")
        self.improvement_box = self._result_panel(details, 1, "↗  Highest-impact next steps", "Prioritised changes to make the resume clearer.")
        self.summary_label = ctk.CTkLabel(page, text="Upload a resume and run the scan to see your personalised review here.",
                                          text_color=COLORS["muted"], font=ui_font(size=11), wraplength=900, justify="left")
        self.summary_label.grid(row=8, column=0, columnspan=2, sticky="w", padx=32, pady=(0, 8))

        footer = ctk.CTkFrame(page, fg_color="transparent")
        footer.grid(row=9, column=0, columnspan=2, sticky="ew", padx=30, pady=(0, 35))
        ctk.CTkButton(footer, text="Export review as TXT", command=self.export_report, height=34, corner_radius=9,
                      fg_color=COLORS["panel_alt"], hover_color=COLORS["border"], text_color=COLORS["text"],
                      font=ui_font(size=11)).pack(side="left")
        self.clear_button = ctk.CTkButton(footer, text="Clear current scan", command=self.clear_scan, height=34, corner_radius=9,
                      fg_color="transparent", hover_color=COLORS["panel_alt"], text_color=COLORS["muted"],
                      border_width=1, border_color=COLORS["border"], font=ui_font(size=11))
        self.clear_button.pack(side="left", padx=8)

        self._refresh_filename()
        self._refresh_results()

    def _clear_jd_placeholder(self, _event: Any) -> None:
        if self._jd_placeholder_active:
            self.jd_box.delete("1.0", "end")
            self._jd_placeholder_active = False

    def _restore_jd_placeholder(self, _event: Any) -> None:
        if not self.jd_box.get("1.0", "end").strip():
            self.jd_box.insert("1.0", self._jd_placeholder)
            self._jd_placeholder_active = True

    def _metric_card(self, parent: Any, column: int, label: str, value: str, hint: str, accent: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=18, border_width=1, border_color=COLORS["border"])
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 7, 7 if column < 2 else 0))
        ctk.CTkFrame(card, width=42, height=5, corner_radius=3, fg_color=accent).pack(anchor="w", padx=16, pady=(16, 13))
        ctk.CTkLabel(card, text=label, text_color=COLORS["muted"], font=ui_font(size=9, weight="bold")).pack(anchor="w", padx=16)
        number = ctk.CTkLabel(card, text=value, text_color=COLORS["text"], font=ui_font(size=28, weight="bold"))
        number.pack(anchor="w", padx=16, pady=(5, 2))
        ctk.CTkLabel(card, text=hint, text_color=COLORS["muted"], font=ui_font(size=9)).pack(anchor="w", padx=16, pady=(0, 15))
        return number

    def _build_score_breakdown(self, parent: Any, row: int) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=18, border_width=1, border_color=COLORS["border"])
        panel.grid(row=row, column=0, columnspan=2, sticky="ew", padx=30, pady=(14, 0))
        panel.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(panel, text="Score breakdown", text_color=COLORS["text"],
                     font=ui_font(size=14, weight="bold")).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(14, 2))
        ctk.CTkLabel(panel, text="A transparent checklist estimate. Job keyword points are omitted when no target is supplied.",
                     text_color=COLORS["muted"], font=ui_font(size=10)).grid(row=1, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 8))
        self.breakdown_rows: dict[str, tuple[Any, Any]] = {}
        for index, (key, label, color) in enumerate([
            ("Contact details", "Contact details", COLORS["accent"]),
            ("Core sections", "Core sections", COLORS["cyan"]),
            ("Job keywords", "Job keywords", COLORS["yellow"]),
            ("Impact evidence", "Impact evidence", COLORS["green"]),
            ("Resume length", "Resume length", COLORS["accent"]),
        ], start=2):
            ctk.CTkLabel(panel, text=label, text_color=COLORS["muted"], font=ui_font(size=10), width=130, anchor="w").grid(
                row=index, column=0, sticky="w", padx=(16, 10), pady=5)
            bar = ctk.CTkProgressBar(panel, height=9, corner_radius=6, progress_color=color,
                                     fg_color=COLORS["panel_alt"])
            bar.grid(row=index, column=1, sticky="ew", pady=5)
            bar.set(0)
            value = ctk.CTkLabel(panel, text="—", text_color=COLORS["text"], font=ui_font(size=10, weight="bold"), width=58, anchor="e")
            value.grid(row=index, column=2, sticky="e", padx=(10, 16), pady=5)
            self.breakdown_rows[key] = (bar, value)
        panel.grid_rowconfigure(7, minsize=10)

    def _build_keyword_panel(self, parent: Any, row: int) -> None:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=18, border_width=1, border_color=COLORS["border"])
        panel.grid(row=row, column=0, columnspan=2, sticky="ew", padx=30, pady=(12, 0))
        panel.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(panel, text="Role keyword details", text_color=COLORS["text"],
                     font=ui_font(size=14, weight="bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))
        ctk.CTkLabel(panel, text="FOUND IN RESUME", text_color=COLORS["green"], font=ui_font(size=9, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=16)
        ctk.CTkLabel(panel, text="NOT FOUND", text_color=COLORS["yellow"], font=ui_font(size=9, weight="bold")).grid(
            row=1, column=1, sticky="w", padx=16)
        self.matched_keywords_label = ctk.CTkLabel(panel, text="Run a scan with a target role or job description.",
            text_color=COLORS["muted"], font=ui_font(size=10), wraplength=420, justify="left", anchor="nw")
        self.matched_keywords_label.grid(row=2, column=0, sticky="new", padx=16, pady=(4, 14))
        self.missing_keywords_label = ctk.CTkLabel(panel, text="Missing terms will appear here.",
            text_color=COLORS["muted"], font=ui_font(size=10), wraplength=420, justify="left", anchor="nw")
        self.missing_keywords_label.grid(row=2, column=1, sticky="new", padx=16, pady=(4, 14))

    def _result_panel(self, parent: Any, column: int, title: str, subtitle: str) -> ctk.CTkTextbox:
        panel = ctk.CTkFrame(parent, fg_color=COLORS["panel"], corner_radius=15, border_width=1, border_color=COLORS["border"])
        panel.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 7, 7 if column == 0 else 0))
        ctk.CTkLabel(panel, text=title, text_color=COLORS["text"], font=ui_font(size=14, weight="bold")).pack(anchor="w", padx=16, pady=(15, 3))
        ctk.CTkLabel(panel, text=subtitle, text_color=COLORS["muted"], font=ui_font(size=10)).pack(anchor="w", padx=16, pady=(0, 10))
        textbox = ctk.CTkTextbox(panel, height=180, corner_radius=9, fg_color=COLORS["panel_alt"],
                                 text_color=COLORS["text"], border_width=0, font=ui_font(size=11), wrap="word")
        textbox.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        textbox.configure(state="disabled")
        return textbox

    def _set_textbox(self, widget: ctk.CTkTextbox, lines: list[str]) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for i, line in enumerate(lines):
            widget.insert("end", f"•  {line}\n\n" if line else "\n")
        widget.configure(state="disabled")

    def _refresh_score_breakdown(self, result: dict[str, Any] | None) -> None:
        if not hasattr(self, "breakdown_rows"):
            return
        breakdown = result.get("score_breakdown", {}) if result else {}
        for key, (bar, value_label) in self.breakdown_rows.items():
            item = breakdown.get(key)
            if not item or item.get("max") is None:
                self._animate_bar(bar, 0)
                value_label.configure(text="Not scored")
                continue
            maximum = max(1, int(item["max"]))
            score = max(0, min(maximum, int(item["score"])))
            self._animate_bar(bar, score / maximum)
            value_label.configure(text=f"{score}/{maximum}")

    def _animate_bar(self, bar: Any, target: float) -> None:
        key = str(bar)
        old_callback = self._progress_animation_ids.pop(key, None)
        if old_callback:
            try:
                self.after_cancel(old_callback)
            except tk.TclError:
                pass
        start = bar.get()
        steps = 12

        def advance(step: int) -> None:
            if self._closing:
                self._progress_animation_ids.pop(key, None)
                return
            try:
                if not bar.winfo_exists():
                    self._progress_animation_ids.pop(key, None)
                    return
                progress = step / steps
                eased = 1 - (1 - progress) ** 3
                bar.set(start + (target - start) * eased)
            except tk.TclError:
                self._progress_animation_ids.pop(key, None)
                return
            if step < steps:
                self._progress_animation_ids[key] = self.after(16, lambda: advance(step + 1))
            else:
                self._progress_animation_ids.pop(key, None)

        self._progress_animation_ids[key] = self.after(16, lambda: advance(1))

    def _animate_metric(self, widget: Any, target: int, suffix: str = "") -> None:
        key = str(widget)
        previous = self._metric_animation_ids.pop(key, None)
        if previous:
            try:
                self.after_cancel(previous)
            except tk.TclError:
                pass
        current_text = str(widget.cget("text"))
        try:
            if suffix == "/100":
                start = int(current_text.split("/", 1)[0])
            elif suffix == "%":
                start = int(current_text.rstrip("%"))
            else:
                start = int(current_text)
        except ValueError:
            start = 0
        steps = 14

        def advance(step: int) -> None:
            if self._closing:
                self._metric_animation_ids.pop(key, None)
                return
            try:
                if not widget.winfo_exists():
                    self._metric_animation_ids.pop(key, None)
                    return
                t = step / steps
                eased = 1 - (1 - t) ** 3
                value = round(start + (target - start) * eased)
                widget.configure(text=f"{value}{suffix}")
            except tk.TclError:
                self._metric_animation_ids.pop(key, None)
                return
            if step < steps:
                self._metric_animation_ids[key] = self.after(18, lambda: advance(step + 1))
            else:
                self._metric_animation_ids.pop(key, None)

        self._metric_animation_ids[key] = self.after(18, lambda: advance(1))

    def _refresh_keyword_panel(self, result: dict[str, Any] | None) -> None:
        if not hasattr(self, "matched_keywords_label"):
            return
        if not result or not result.get("keyword_match_available"):
            self.matched_keywords_label.configure(text="Add a target role or job description to compare keywords.")
            self.missing_keywords_label.configure(text="No target keywords to evaluate yet.")
            return
        matched = result.get("matched_keywords", [])
        missing = result.get("missing_keywords", [])
        self.matched_keywords_label.configure(text=", ".join(matched) if matched else "No listed keywords were found.")
        self.missing_keywords_label.configure(text=", ".join(missing) if missing else "All detected target terms were found.")

    def _refresh_filename(self) -> None:
        if hasattr(self, "file_label") and self.file_label.winfo_exists():
            self.file_label.configure(text=self.resume_name)

    def _refresh_results(self) -> None:
        if not hasattr(self, "score_value") or not self.score_value.winfo_exists():
            return
        if not self.analysis:
            for callback_id in self._metric_animation_ids.values():
                try:
                    self.after_cancel(callback_id)
                except tk.TclError:
                    pass
            self._metric_animation_ids.clear()
            self.score_value.configure(text="—")
            self.score_value.configure(text_color=COLORS["text"])
            self.keyword_value.configure(text="—")
            self.keyword_value.configure(text_color=COLORS["text"])
            self.words_value.configure(text="—")
            self.words_value.configure(text_color=COLORS["text"])
            self._set_textbox(self.strength_box, ["Your strengths will appear after the scan."])
            self._set_textbox(self.improvement_box, ["Your recommended next steps will appear here."])
            self.summary_label.configure(text="Upload a resume and run the scan to see your personalised review here.")
            self._refresh_score_breakdown(None)
            self._refresh_keyword_panel(None)
            return
        result = self.analysis
        self._animate_metric(self.score_value, int(result["score"]), "/100")
        score_color = COLORS["red"] if result["score"] < 55 else (COLORS["yellow"] if result["score"] < 75 else COLORS["green"])
        self.score_value.configure(text_color=score_color)
        if result.get("keyword_match_available"):
            self._animate_metric(self.keyword_value, int(result["keyword_match"]), "%")
        else:
            old_callback = self._metric_animation_ids.pop(str(self.keyword_value), None)
            if old_callback:
                try:
                    self.after_cancel(old_callback)
                except tk.TclError:
                    pass
            self.keyword_value.configure(text="—")
        keyword_color = COLORS["red"] if result["keyword_match"] < 45 else (COLORS["yellow"] if result["keyword_match"] < 75 else COLORS["cyan"])
        self.keyword_value.configure(text_color=keyword_color if result.get("keyword_match_available") else COLORS["text"])
        self._animate_metric(self.words_value, int(result["word_count"]))
        self._refresh_score_breakdown(result)
        self._refresh_keyword_panel(result)
        strengths = list(result.get("strengths", []))
        improvements = list(result.get("improvements", []))
        if self.ai_result:
            strengths.extend(self.ai_result.get("strengths", [])[:4])
            improvements.extend(self.ai_result.get("improvements", [])[:5])
        self._set_textbox(self.strength_box, unique(strengths)[:8])
        self._set_textbox(self.improvement_box, unique(improvements)[:9])
        summary = result.get("summary", "")
        if self.ai_result and self.ai_result.get("summary"):
            summary += "\n\nGEMINI REVIEW\n" + str(self.ai_result["summary"])
        if self.ai_result and self.ai_result.get("keyword_suggestions"):
            summary += "\n\nAI keyword ideas (include only if truthful): " + ", ".join(self.ai_result["keyword_suggestions"][:8])
        if self.ai_result and self.ai_result.get("bullet_rewrites"):
            summary += "\n\nExample bullet rewrites:\n" + "\n".join("– " + str(x) for x in self.ai_result["bullet_rewrites"][:3])
        if getattr(self, "ai_error", None):
            summary += "\n\nGemini review was unavailable. The local scan is shown above. " + self.ai_error
        self.summary_label.configure(text=summary)

    def upload_resume(self) -> None:
        if self._busy:
            return
        path = filedialog.askopenfilename(title="Choose your resume", filetypes=[("Resume files", "*.pdf *.docx *.txt"), ("PDF", "*.pdf"), ("Word document", "*.docx"), ("Text file", "*.txt")])
        if not path:
            return
        try:
            text = read_resume_file(path)
            if len(text.strip()) < 30:
                messagebox.showwarning("No readable text", "I couldn't find enough text in this file. For scanned PDFs, use a text-based PDF or DOCX/TXT file.")
                return
            self.resume_text = text[:50000]
            self.resume_name = Path(path).name
            self.analysis = None
            self.ai_result = None
            self.ai_error = None
            self._refresh_filename()
            self._refresh_results()
            self.progress_label.configure(text="Resume loaded. Ready to analyse.")
            self._set_status("ready", "RESUME READY")
        except Exception as exc:
            messagebox.showerror("Could not read resume", str(exc))

    def load_sample(self) -> None:
        if self._busy:
            return
        try:
            self.resume_text = SAMPLE_PATH.read_text(encoding="utf-8")
            self.resume_name = "sample_resume.txt (included demo file)"
            self.analysis = None
            self.ai_result = None
            self.ai_error = None
            self._refresh_filename()
            self._refresh_results()
            self.role_entry.delete(0, "end")
            self.role_entry.insert(0, "Junior Python Developer")
            if SAMPLE_JD_PATH.exists():
                self.jd_box.delete("1.0", "end")
                self.jd_box.insert("1.0", SAMPLE_JD_PATH.read_text(encoding="utf-8"))
                self._jd_placeholder_active = False
            self.progress_label.configure(text="Demo resume and sample job description loaded. Ready to analyse.")
            self._set_status("ready", "DEMO READY")
        except Exception as exc:
            messagebox.showerror("Sample file missing", f"Couldn't load the sample file: {exc}")

    def start_analysis(self) -> None:
        if self._busy:
            return
        if not self.resume_text.strip():
            messagebox.showinfo("Add a resume first", "Choose a PDF, DOCX, or TXT resume, or click 'Use sample' for a quick demo.")
            return
        role = self.role_entry.get().strip()
        job_description = self.jd_box.get("1.0", "end").strip()
        if self._jd_placeholder_active or job_description == self._jd_placeholder:
            job_description = ""
        key = self.api_entry.get().strip()
        use_ai = bool(self.ai_enabled.get())
        if use_ai and not key:
            messagebox.showinfo("API key needed", "Enter a Gemini API key, or switch off Gemini review to run the local scan only.")
            return
        self._busy = True
        self._analysis_id += 1
        analysis_id = self._analysis_id
        self.analyze_button.configure(state="disabled", text="Analysing…")
        self.progress_label.configure(text="Checking sections, contact details, and role keywords…")
        self.scan_progress.pack(anchor="e", fill="x", pady=(8, 0))
        self.scan_progress.start()
        self._set_status("running", "ANALYZING")
        self.ai_error = None
        self._set_analysis_controls_enabled(False)
        resume_copy = self.resume_text
        self._poll_after_id = self.after(100, self._poll_worker_results)
        threading.Thread(
            target=self._analysis_worker,
            args=(analysis_id, resume_copy, role, job_description, key, use_ai),
            daemon=True,
        ).start()

    def _analysis_worker(self, analysis_id: int, resume: str, role: str, jd: str, key: str, use_ai: bool) -> None:
        try:
            local_result = local_resume_analysis(resume, role, jd)
        except Exception as exc:
            self._worker_results.put({"type": "failure", "analysis_id": analysis_id, "error": str(exc)})
            return

        ai_result = None
        ai_error = None
        if use_ai:
            self._worker_results.put({"type": "progress", "analysis_id": analysis_id, "message": "Local scan complete; waiting for Gemini…"})
            try:
                ai_result = gemini_review(key, resume, role, jd)
            except Exception as exc:
                ai_error = f"Gemini review failed ({type(exc).__name__}). The local scan is available."
        self._worker_results.put({
            "type": "complete",
            "analysis_id": analysis_id,
            "local_result": local_result,
            "ai_result": ai_result,
            "ai_error": ai_error,
        })

    def _poll_worker_results(self) -> None:
        self._poll_after_id = None
        if self._closing:
            return
        try:
            item = self._worker_results.get_nowait()
        except queue.Empty:
            if self._busy:
                self._poll_after_id = self.after(100, self._poll_worker_results)
            return

        if item.get("analysis_id") != self._analysis_id:
            if self._busy:
                self._poll_after_id = self.after(100, self._poll_worker_results)
            return
        if item["type"] == "progress":
            self.progress_label.configure(text=item["message"])
            self._set_status("running", "GETTING AI FEEDBACK")
            self._poll_after_id = self.after(100, self._poll_worker_results)
        elif item["type"] == "complete":
            self._analysis_complete(item["local_result"], item.get("ai_result"), item.get("ai_error"))
        else:
            self._analysis_failed(item.get("error", "Unknown analysis error"))

    def _set_analysis_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for widget in (
            self.upload_button, self.sample_button, self.role_entry, self.jd_box,
            self.api_entry, self.ai_switch, self.clear_button,
            self.nav_dashboard, self.nav_how,
        ):
            widget.configure(state=state)

    def _analysis_complete(
        self,
        local_result: dict[str, Any],
        ai_result: dict[str, Any] | None,
        ai_error: str | None = None,
    ) -> None:
        self.analysis = local_result
        self.ai_result = ai_result
        self.ai_error = ai_error
        self._busy = False
        self.scan_progress.stop()
        self.scan_progress.pack_forget()
        self.analyze_button.configure(state="normal", text="✦   Analyze resume")
        self._set_analysis_controls_enabled(True)
        mode = "Local scan + Gemini review" if ai_result else ("Local scan complete · Gemini unavailable" if ai_error else "Local smart scan complete")
        self.progress_label.configure(text=mode)
        self.progress_label.configure(text_color=COLORS["yellow"] if ai_error else COLORS["green"])
        self._set_status("warning" if ai_error else "complete", "REVIEW INCOMPLETE" if ai_error else "SCAN COMPLETE")
        self._refresh_results()

    def _analysis_failed(self, error: str) -> None:
        self._busy = False
        self.scan_progress.stop()
        self.scan_progress.pack_forget()
        self.analyze_button.configure(state="normal", text="✦   Analyze resume")
        self._set_analysis_controls_enabled(True)
        self.progress_label.configure(text="Local scan did not complete")
        self.progress_label.configure(text_color=COLORS["red"])
        self._set_status("error", "SCAN ERROR")
        messagebox.showerror("Analysis problem", f"{error}\n\nYou can still switch off Gemini review and run the local scan.")

    def _on_close(self) -> None:
        self._closing = True
        try:
            self.scan_progress.stop()
        except (AttributeError, tk.TclError):
            pass
        if self._poll_after_id:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
        for callback_id in self._progress_animation_ids.values():
            try:
                self.after_cancel(callback_id)
            except tk.TclError:
                pass
        self._progress_animation_ids.clear()
        for callback_id in self._metric_animation_ids.values():
            try:
                self.after_cancel(callback_id)
            except tk.TclError:
                pass
        self._metric_animation_ids.clear()
        if self._scroll_animation_id:
            try:
                self.after_cancel(self._scroll_animation_id)
            except tk.TclError:
                pass
            self._scroll_animation_id = None
        self.destroy()

    def export_report(self) -> None:
        if not self.analysis:
            messagebox.showinfo("Nothing to export", "Run an analysis first.")
            return
        path = filedialog.asksaveasfilename(title="Save analysis report", defaultextension=".txt",
                                            initialfile="ResumeIQ_Review.txt", filetypes=[("Text report", "*.txt")])
        if not path:
            return
        result = self.analysis
        lines = [
            "RESUMEIQ — RESUME REVIEW", "=" * 42,
            f"File: {self.resume_name}",
            f"ATS readiness estimate: {result['score']}/100 (checklist-based estimate, not a hiring prediction)",
            f"Role keyword match: {result['keyword_match']}%" if result.get("keyword_match_available") else "Role keyword match: Not scored (no target role or job description)",
            f"Word count: {result['word_count']}",
            "Score breakdown:",
            *[
                f"- {label}: {item['score']}/{item['max']}" if item["max"] is not None else f"- {label}: Not scored"
                for label, item in result.get("score_breakdown", {}).items()
            ],
            f"Matched keywords: {', '.join(result.get('matched_keywords', [])) or 'None'}",
            f"Missing keywords: {', '.join(result.get('missing_keywords', [])) or 'None'}",
            f"Recognised sections: {', '.join(result['sections']) or 'None detected'}",
            f"Skills detected: {', '.join(result['skills_found']) or 'None detected'}",
            "", "SUMMARY", result["summary"], "", "STRENGTHS",
            *[f"- {item}" for item in result["strengths"]], "", "IMPROVEMENTS",
            *[f"- {item}" for item in result["improvements"]],
        ]
        if self.ai_result:
            lines += ["", "GEMINI REVIEW", str(self.ai_result.get("summary", "")), "", "AI STRENGTHS"]
            lines += [f"- {x}" for x in self.ai_result.get("strengths", [])]
            lines += ["", "AI IMPROVEMENTS"] + [f"- {x}" for x in self.ai_result.get("improvements", [])]
            lines += ["", "AI KEYWORD IDEAS — USE ONLY IF TRUE"] + [f"- {x}" for x in self.ai_result.get("keyword_suggestions", [])]
            lines += ["", "AI BULLET EXAMPLES"] + [f"- {x}" for x in self.ai_result.get("bullet_rewrites", [])]
        if self.ai_error:
            lines += ["", "GEMINI STATUS", self.ai_error]
        lines += ["", "NOTE: This tool provides writing and formatting guidance only. It does not predict hiring outcomes."]
        Path(path).write_text("\n".join(lines), encoding="utf-8")
        messagebox.showinfo("Report saved", f"Your report was saved to:\n{path}")

    def clear_scan(self) -> None:
        if self._busy:
            return
        self.resume_text = ""
        self.resume_name = "No resume selected"
        self.analysis = None
        self.ai_result = None
        self.ai_error = None
        self.role_entry.delete(0, "end")
        self.jd_box.delete("1.0", "end")
        self.jd_box.insert("1.0", self._jd_placeholder)
        self._jd_placeholder_active = True
        self.api_entry.delete(0, "end")
        self.ai_enabled.set(False)
        self._refresh_filename()
        self._refresh_results()
        self.progress_label.configure(text="Local scan works without an API key")
        self.progress_label.configure(text_color=COLORS["muted"])
        self._set_status("ready", "READY TO SCAN")

    def show_how(self) -> None:
        if self._busy:
            return
        self._current_page = "how"
        self.nav_dashboard.configure(fg_color="transparent", text_color=COLORS["sidebar_muted"])
        self.nav_how.configure(fg_color=COLORS["sidebar_active"], text_color=COLORS["sidebar_text"])
        self._clear_main()
        page = self._make_scroll()
        self._header(page, "PROJECT GUIDE / OVERVIEW", "A clear look under the hood.",
                     "A beginner-friendly desktop app combining Python, document parsing, and optional generative AI.")
        items = [
            ("01", "Read the document", "The app extracts text from PDF, DOCX, or TXT files using PyMuPDF and python-docx."),
            ("02", "Run a local checklist", "Python checks contact details, section headings, skills, action-led bullets, measurable results, length, and role keywords. It works offline and shows the score categories."),
            ("03", "Compare role keywords", "The dashboard shows recognised target terms found in the resume and terms that were not detected. Suggestions should only be used when they are truthful."),
            ("04", "Ask Gemini for optional feedback", "When enabled with an API key, the app sends extracted resume text and the job description to Gemini for writing suggestions. If Gemini fails, the local scan remains available."),
            ("05", "Review and export", "The dashboard visualises score categories and keyword coverage. You can export the review as a text report."),
        ]
        for index, (number, title, body) in enumerate(items):
            card = ctk.CTkFrame(page, fg_color=COLORS["panel"], corner_radius=18, border_width=1, border_color=COLORS["border"])
            card.grid(row=index + 1, column=0, columnspan=2, sticky="ew", padx=30, pady=(0, 12))
            ctk.CTkLabel(card, text=number, text_color=COLORS["cyan"], font=ui_font(size=20, weight="bold")).pack(anchor="w", padx=20, pady=(16, 4))
            ctk.CTkLabel(card, text=title, text_color=COLORS["text"], font=ui_font(size=15, weight="bold")).pack(anchor="w", padx=20)
            ctk.CTkLabel(card, text=body, text_color=COLORS["muted"], font=ui_font(size=11), wraplength=800, justify="left").pack(anchor="w", padx=20, pady=(5, 17))
        note = ctk.CTkFrame(page, fg_color=COLORS["info_bg"], corner_radius=14, border_width=1, border_color=COLORS["info_border"])
        note.grid(row=6, column=0, columnspan=2, sticky="ew", padx=30, pady=(4, 25))
        ctk.CTkLabel(note, text="PRIVACY & RESPONSIBLE USE", text_color=COLORS["cyan"], font=ui_font(size=10, weight="bold")).pack(anchor="w", padx=18, pady=(14, 5))
        ctk.CTkLabel(note, text="The local scan runs on this computer. If Gemini review is switched on, extracted resume text is sent to Google's Gemini service. The API request opts out of server-side interaction storage, but the text is still sent to the provider. Use a sample or anonymised resume for a classroom demo, and do not upload another person's personal details without permission. The score is a checklist estimate, not an employer's ATS score or a prediction of being hired.",
                     text_color=COLORS["text"], font=ui_font(size=11), wraplength=850, justify="left").pack(anchor="w", padx=18, pady=(0, 15))


if __name__ == "__main__":
    app = ResumeAnalyzerApp()
    app.mainloop()
