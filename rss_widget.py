#!/usr/bin/env python3
"""RSS Pilot: a tiny dependency-free RSS manager with a monochrome TUI skin."""

from __future__ import annotations

import json
import shlex
import subprocess
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import messagebox, ttk
from tkinter import font as tkfont
from xml.etree import ElementTree as ET


APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "feeds.json"
DEFAULT_FEEDS = [
    {"name": "numbpilled", "site_url": "https://numbpilled.neocities.org/", "output_path": str(APP_DIR / "published" / "numbpilled.xml"), "publish_command": "", "entries": []},
    {"name": "nolove", "site_url": "https://nolove.neocities.org/", "output_path": str(APP_DIR / "published" / "nolove.xml"), "publish_command": "", "entries": []},
]

COLORS = {
    "black": "#090a0a", "panel": "#171919", "panel2": "#202323",
    "white": "#f1f1e6", "bright": "#ffffff", "dim": "#aeb3ad",
    "line": "#858b83", "select": "#d9ded2", "select_text": "#080909",
}


def load_config() -> list[dict]:
    if not CONFIG_PATH.exists():
        save_config(DEFAULT_FEEDS)
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else list(DEFAULT_FEEDS)
    except (OSError, json.JSONDecodeError):
        return list(DEFAULT_FEEDS)


def save_config(feeds: list[dict]) -> None:
    CONFIG_PATH.write_text(json.dumps(feeds, indent=2) + "\n", encoding="utf-8")


def rss_xml(feed: dict) -> str:
    channel = ET.Element("channel")
    ET.SubElement(channel, "title").text = feed["name"]
    ET.SubElement(channel, "link").text = feed.get("site_url", "")
    ET.SubElement(channel, "description").text = f"RSS feed for {feed['name']}"
    for entry in feed.get("entries", []):
        item = ET.SubElement(channel, "item")
        for key in ("title", "link", "description", "pubDate"):
            if entry.get(key):
                ET.SubElement(item, key).text = entry[key]
    root = ET.Element("rss", version="2.0")
    root.append(channel)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


class Widget(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("RSS Pilot")
        self.geometry("410x560")
        self.minsize(380, 500)
        self.configure(bg=COLORS["black"])
        self.feeds = load_config()
        self.feed_index = 0
        self.font_family = self._pick_font()
        self.font_mono = (self.font_family, 10)
        self.font_small = (self.font_family, 9)
        self.font_title = (self.font_family, 15, "bold")
        self._make_style()
        self._show_boot()

    def _pick_font(self) -> str:
        families = set(tkfont.families(self))
        for candidate in ("MS Gothic", "ＭＳ ゴシック", "Gothic", "DejaVu Sans Mono", "monospace"):
            if candidate in families:
                return candidate
        return "TkFixedFont"

    def _make_style(self) -> None:
        self.option_add("*Font", self.font_mono)
        self.option_add("*TCombobox*Listbox*background", COLORS["panel2"])
        self.option_add("*TCombobox*Listbox*foreground", COLORS["bright"])
        self.option_add("*TCombobox*Listbox*selectBackground", COLORS["select"])
        self.option_add("*TCombobox*Listbox*selectForeground", COLORS["select_text"])
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Pocket.TCombobox", fieldbackground=COLORS["panel2"], background=COLORS["panel2"], foreground=COLORS["bright"], arrowcolor=COLORS["bright"], bordercolor=COLORS["line"], lightcolor=COLORS["line"], darkcolor=COLORS["line"], padding=5, font=self.font_mono)
        style.map("Pocket.TCombobox", fieldbackground=[("readonly", COLORS["panel2"])], foreground=[("readonly", COLORS["bright"])], selectbackground=[("readonly", COLORS["panel2"])], selectforeground=[("readonly", COLORS["bright"])])

    def _show_boot(self) -> None:
        self.boot = tk.Text(self, bg=COLORS["black"], fg=COLORS["white"], insertwidth=0, relief="flat", bd=0, padx=22, pady=22, font=self.font_mono)
        self.boot.pack(fill="both", expand=True)
        self.boot_lines = [
            "RSS PILOT // SYSTEM 1.9", "-----------------------", "",
            "  [ MEMORY CHECK ........ OK ]", "  [ FEED INDEX .......... OK ]",
            "  [ SERIAL LINK .......... OK ]", "", "  mounting pocket terminal",
        ]
        self.boot_pos = 0
        self._boot_step()

    def _boot_step(self) -> None:
        if self.boot_pos < len(self.boot_lines):
            self.boot.insert(tk.END, self.boot_lines[self.boot_pos] + "\n")
            self.boot.see(tk.END)
            self.boot_pos += 1
            self.after(75, self._boot_step)
        else:
            self.boot.insert(tk.END, "\n  READY_\n")
            self.after(380, self._start_ui)

    def _start_ui(self) -> None:
        self.boot.destroy()
        self._build_ui()
        self._refresh_feed_list()
        self._pulse_status()

    def _panel(self, parent: tk.Misc, **kwargs) -> tk.Frame:
        return tk.Frame(parent, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightcolor=COLORS["line"], highlightthickness=1, **kwargs)

    def _label(self, parent: tk.Misc, text: str, **kwargs) -> tk.Label:
        return tk.Label(parent, text=text, bg=COLORS["panel"], fg=COLORS["white"], font=self.font_mono, **kwargs)

    def _button(self, parent: tk.Misc, text: str, command, active: bool = False) -> tk.Button:
        return tk.Button(parent, text=text, command=command, bg=COLORS["select"] if active else COLORS["panel2"], fg=COLORS["select_text"] if active else COLORS["white"], activebackground=COLORS["white"], activeforeground=COLORS["black"], relief="flat", bd=0, highlightthickness=1, highlightbackground=COLORS["line"], padx=8, pady=5, font=self.font_small, cursor="hand2")

    def _build_ui(self) -> None:
        outer = tk.Frame(self, bg=COLORS["black"], padx=10, pady=10)
        outer.pack(fill="both", expand=True)
        header = self._panel(outer, padx=10, pady=7)
        header.pack(fill="x")
        tk.Label(header, text="RSS PILOT", bg=COLORS["panel"], fg=COLORS["bright"], font=self.font_title).pack(side="left")
        tk.Label(header, text="  //  PERSONAL FEED TERMINAL", bg=COLORS["panel"], fg=COLORS["dim"], font=self.font_small).pack(side="left", pady=(4, 0))
        self._button(header, "FEEDS", self.manage_feeds).pack(side="right")

        feed_panel = self._panel(outer, padx=8, pady=7)
        feed_panel.pack(fill="x", pady=(8, 0))
        self._label(feed_panel, "TARGET FEED", fg=COLORS["dim"]).pack(anchor="w")
        self.feed_var = tk.StringVar()
        self.feed_box = ttk.Combobox(feed_panel, textvariable=self.feed_var, state="readonly", style="Pocket.TCombobox")
        self.feed_box.pack(fill="x", pady=(4, 3))
        self.feed_box.bind("<<ComboboxSelected>>", self._feed_selected)
        self.site_label = self._label(feed_panel, "", fg=COLORS["dim"], font=self.font_small, anchor="w")
        self.site_label.pack(fill="x")

        editor = self._panel(outer, padx=8, pady=7)
        editor.pack(fill="x", pady=(8, 0))
        self._label(editor, "NEW ENTRY", fg=COLORS["dim"]).pack(anchor="w")
        self.title_var = tk.StringVar()
        self.link_var = tk.StringVar()
        self._field(editor, "TITLE", self.title_var)
        self._field(editor, "LINK", self.link_var)
        self._label(editor, "DESCRIPTION", fg=COLORS["dim"], font=self.font_small).pack(anchor="w", pady=(6, 2))
        self.description = tk.Text(editor, height=4, wrap="word", bg=COLORS["panel2"], fg=COLORS["bright"], insertbackground=COLORS["bright"], selectbackground=COLORS["select"], selectforeground=COLORS["select_text"], relief="flat", highlightthickness=1, highlightbackground=COLORS["line"], font=self.font_mono, padx=6, pady=5)
        self.description.pack(fill="x")

        actions = tk.Frame(outer, bg=COLORS["black"])
        actions.pack(fill="x", pady=8)
        self._button(actions, "+ ADD DRAFT", self.add_entry, active=True).pack(side="left")
        self._button(actions, "CLEAR", self.clear_entry).pack(side="left", padx=5)
        self._button(actions, "PREVIEW", self.preview).pack(side="right")
        self._button(actions, "PUBLISH", self.publish, active=True).pack(side="right", padx=5)

        recent = self._panel(outer, padx=8, pady=7)
        recent.pack(fill="both", expand=True)
        self._label(recent, "RECENT ENTRIES", fg=COLORS["dim"]).pack(anchor="w")
        self.entries = tk.Listbox(recent, height=6, bg=COLORS["panel2"], fg=COLORS["white"], selectbackground=COLORS["select"], selectforeground=COLORS["select_text"], relief="flat", highlightthickness=1, highlightbackground=COLORS["line"], font=self.font_mono, activestyle="none")
        self.entries.pack(fill="both", expand=True, pady=(4, 0))
        footer = tk.Frame(outer, bg=COLORS["black"])
        footer.pack(fill="x", pady=(6, 0))
        self.status = tk.Label(footer, text="[ READY ]", bg=COLORS["black"], fg=COLORS["dim"], font=self.font_small, anchor="w")
        self.status.pack(side="left")
        tk.Label(footer, text="F1 HELP   ESC CLEAR", bg=COLORS["black"], fg=COLORS["dim"], font=self.font_small).pack(side="right")
        self.bind("<Escape>", lambda _event: self.clear_entry())

    def _field(self, parent: tk.Misc, label: str, variable: tk.StringVar) -> None:
        self._label(parent, label, fg=COLORS["dim"], font=self.font_small).pack(anchor="w", pady=(5, 2))
        tk.Entry(parent, textvariable=variable, bg=COLORS["panel2"], fg=COLORS["bright"], insertbackground=COLORS["bright"], selectbackground=COLORS["select"], selectforeground=COLORS["select_text"], relief="flat", highlightthickness=1, highlightbackground=COLORS["line"], font=self.font_mono).pack(fill="x")

    def _refresh_feed_list(self) -> None:
        names = [f.get("name", "Unnamed") for f in self.feeds]
        self.feed_box["values"] = names
        if names:
            self.feed_index = min(self.feed_index, len(names) - 1)
            self.feed_box.current(self.feed_index)
            self._show_feed()

    def _feed_selected(self, _event=None) -> None:
        self.feed_index = self.feed_box.current()
        self._show_feed()

    def _show_feed(self) -> None:
        feed = self.feeds[self.feed_index]
        self.site_label.configure(text=f"{feed.get('site_url', '')}  //  {len(feed.get('entries', []))} ENTRIES")
        self.entries.delete(0, tk.END)
        for entry in feed.get("entries", [])[:30]:
            self.entries.insert(tk.END, "> " + entry.get("title", "Untitled"))

    def _pulse_status(self) -> None:
        if hasattr(self, "status"):
            current = self.status.cget("text")
            if current in ("[ READY ]", "[ READY .]", "[ READY ..]"):
                self.status.configure(text={"[ READY ]": "[ READY .]", "[ READY .]": "[ READY ..]", "[ READY ..]": "[ READY ]"}[current])
        self.after(700, self._pulse_status)

    def clear_entry(self) -> None:
        self.title_var.set("")
        self.link_var.set("")
        self.description.delete("1.0", tk.END)
        if hasattr(self, "status"):
            self.status.configure(text="[ CLEARED ]")

    def add_entry(self) -> None:
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("Missing title", "Give the entry a title first.")
            return
        entry = {"title": title, "link": self.link_var.get().strip(), "description": self.description.get("1.0", tk.END).strip(), "pubDate": datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")}
        self.feeds[self.feed_index].setdefault("entries", []).insert(0, entry)
        save_config(self.feeds)
        self._show_feed(); self.clear_entry(); self.status.configure(text="[ DRAFT SAVED ]")

    def preview(self) -> None:
        preview = tk.Toplevel(self); preview.title("RSS Pilot // Preview"); preview.geometry("680x440"); preview.configure(bg=COLORS["black"])
        text = tk.Text(preview, wrap="none", bg=COLORS["panel2"], fg=COLORS["white"], relief="flat", font=self.font_mono, padx=10, pady=10)
        text.pack(fill="both", expand=True, padx=10, pady=10); text.insert("1.0", rss_xml(self.feeds[self.feed_index])); text.configure(state="disabled")

    def publish(self) -> None:
        feed = self.feeds[self.feed_index]
        raw_path = str(feed.get("output_path", "")).strip()
        if not raw_path:
            messagebox.showerror("No output path", "Open FEEDS and set an output path first."); return
        path = Path(raw_path).expanduser()
        if not messagebox.askyesno("Publish feed", f"WRITE {feed['name']} RSS TO:\n{path}\n\nCONTINUE?"): return
        try:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_text(rss_xml(feed), encoding="utf-8")
            command = feed.get("publish_command", "").strip()
            if command: subprocess.run(shlex.split(command), cwd=path.parent, check=True, timeout=120)
            self.status.configure(text=f"[ PUBLISHED {datetime.now().strftime('%H:%M:%S')} ]")
            messagebox.showinfo("Published", f"Wrote {path}")
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            messagebox.showerror("Publish failed", str(exc))

    def manage_feeds(self) -> None:
        dialog = tk.Toplevel(self); dialog.title("RSS Pilot // Feeds"); dialog.geometry("520x410"); dialog.configure(bg=COLORS["black"]); dialog.transient(self)
        frame = self._panel(dialog, padx=10, pady=10); frame.pack(fill="both", expand=True, padx=10, pady=10)
        self._label(frame, "FEED DIRECTORY", fg=COLORS["dim"]).pack(anchor="w")
        listbox = tk.Listbox(frame, height=5, bg=COLORS["panel2"], fg=COLORS["white"], selectbackground=COLORS["select"], selectforeground=COLORS["select_text"], relief="flat", font=self.font_mono)
        listbox.pack(fill="x", pady=6)
        for feed in self.feeds: listbox.insert(tk.END, "> " + feed.get("name", "Unnamed"))
        name, site, output, command = (tk.StringVar() for _ in range(4))
        for label, variable in (("NAME", name), ("SITE URL", site), ("OUTPUT RSS PATH", output), ("OPTIONAL DEPLOY COMMAND", command)):
            self._label(frame, label, fg=COLORS["dim"], font=self.font_small).pack(anchor="w", pady=(4, 1))
            tk.Entry(frame, textvariable=variable, bg=COLORS["panel2"], fg=COLORS["bright"], insertbackground=COLORS["bright"], relief="flat", font=self.font_mono).pack(fill="x")

        def select(_event=None):
            picked = listbox.curselection()
            if picked:
                feed = self.feeds[picked[0]]
                name.set(feed.get("name", "")); site.set(feed.get("site_url", "")); output.set(feed.get("output_path", "")); command.set(feed.get("publish_command", ""))

        def save_feed():
            if not name.get().strip() or not output.get().strip():
                messagebox.showwarning("Incomplete feed", "Name and output path are required.", parent=dialog); return
            values = {"name": name.get().strip(), "site_url": site.get().strip(), "output_path": output.get().strip(), "publish_command": command.get().strip(), "entries": []}
            picked = listbox.curselection()
            if picked:
                values["entries"] = self.feeds[picked[0]].get("entries", []); self.feeds[picked[0]] = values; listbox.delete(picked[0]); listbox.insert(picked[0], "> " + values["name"])
            else:
                self.feeds.append(values); listbox.insert(tk.END, "> " + values["name"])
            save_config(self.feeds); self._refresh_feed_list(); self.status.configure(text="[ FEED SAVED ]")

        listbox.bind("<<ListboxSelect>>", select)
        actions = tk.Frame(frame, bg=COLORS["panel"]); actions.pack(fill="x", pady=10)
        self._button(actions, "NEW", lambda: (listbox.selection_clear(0, tk.END), name.set(""), site.set(""), output.set(""), command.set(""))).pack(side="left")
        self._button(actions, "SAVE FEED", save_feed, active=True).pack(side="right")


if __name__ == "__main__":
    Widget().mainloop()
