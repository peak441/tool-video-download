import re, os, threading, yt_dlp
import tkinter as tk
from tkinter import filedialog, messagebox
from io import BytesIO
from PIL import Image, ImageTk

BG        = "#0d1b2a"
BG_GRID   = "#08121d"
TILE_OFF  = "#1a2a3a"
TILE_ON   = "#00b4d8"
VIP_BADGE = "#e91e8c"
TEXT_W    = "#ffffff"
TEXT_G    = "#8899aa"
DIV       = "#1e3a5f"
C_CYAN    = "#00cfff"
C_PINK    = "#e91e8c"
C_GOLD    = "#f5a623"
C_GREEN   = "#00c853"
C_PURPLE  = "#7b2ff7"
C_BLUE    = "#1565c0"


class ReelShortWindow(tk.Toplevel):
    def __init__(self, master, logic, save_path=""):
        super().__init__(master)
        self.logic     = logic
        self.save_path = save_path or os.path.join(os.path.expanduser("~"), "Downloads")
        self._series   = None
        self._ep_vars  = {}   # chapter_id -> (BooleanVar, chapter_dict, paid_start)
        self._ep_btns  = {}   # chapter_id -> Button
        self._thumb_ref= None
        self._busy     = False
        self.title("Drama Downloader")
        self.configure(bg=BG)
        self.geometry("1100x730")
        self.minsize(860, 580)
        self._build()

    # ── helpers ────────────────────────────────────────────────────────────
    def _mk_btn(self, parent, text, color, cmd, fg=None):
        return tk.Button(parent, text=text, bg=color, fg=fg or TEXT_W,
                         font=("Segoe UI", 10, "bold"), relief="flat",
                         activebackground=color, cursor="hand2", command=cmd)

    def _set_status(self, msg):
        self._status.set(msg)
        self.update_idletasks()

    def _lock(self):
        self._busy = True
        for b in (self._btn_sel, self._btn_all, self._btn_thb):
            b.configure(state="disabled")

    def _unlock(self):
        self._busy = False
        for b in (self._btn_sel, self._btn_all, self._btn_thb):
            b.configure(state="normal")

    # ── build UI ───────────────────────────────────────────────────────────
    def _build(self):
        # top bar
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=12, pady=(10, 4))
        self.url_var = tk.StringVar()
        self._url_e = tk.Entry(top, textvariable=self.url_var, bg="#0a1d2e",
            fg=TEXT_W, insertbackground=TEXT_W, relief="flat",
            font=("Segoe UI", 11), bd=0, highlightthickness=1,
            highlightbackground=DIV, highlightcolor=C_CYAN)
        self._url_e.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self._url_e.bind("<Return>", lambda _: self._do_fetch())
        self._mk_btn(top, "Paste URL",   C_PURPLE, self._paste    ).pack(side="left", padx=(0, 5))
        self._mk_btn(top, "Fetch Video", C_BLUE,   self._do_fetch ).pack(side="left")

        tk.Frame(self, bg=DIV, height=2).pack(fill="x")

        # section header
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=12, pady=(5, 2))
        tk.Label(hdr, text="Episode Selector", bg=BG, fg=TEXT_W,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Label(hdr, text="Detailed Video Information", bg=BG, fg=TEXT_W,
                 font=("Segoe UI", 11, "bold")).pack(side="right")
        tk.Frame(self, bg=DIV, height=1).pack(fill="x")

        # body: grid | divider | info panel
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=12, pady=4)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(2, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # episode grid
        gf = tk.Frame(body, bg=BG_GRID, highlightthickness=1, highlightbackground=DIV)
        gf.grid(row=0, column=0, sticky="nsew")
        self._canvas = tk.Canvas(gf, bg=BG_GRID, highlightthickness=0)
        vsb = tk.Scrollbar(gf, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)
        self._inner = tk.Frame(self._canvas, bg=BG_GRID)
        self._cwin  = self._canvas.create_window((0, 0), window=self._inner, anchor="nw")
        self._inner.bind("<Configure>",
                         lambda _: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", self._on_resize)
        self._canvas.bind_all("<MouseWheel>",
                              lambda e: self._canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        # divider
        tk.Frame(body, bg=DIV, width=2).grid(row=0, column=1, sticky="ns", padx=4)

        # info panel
        info = tk.Frame(body, bg=BG, width=280)
        info.grid(row=0, column=2, sticky="nsew")
        info.pack_propagate(False)
        self._build_info(info)

        # selection buttons
        sel = tk.Frame(self, bg=BG)
        sel.pack(fill="x", padx=12, pady=(4, 0))
        self._mk_btn(sel, "Select All",   C_GREEN,   self._sel_all ).pack(side="left", padx=(0, 6))
        self._mk_btn(sel, "Unselect All", C_PINK,    self._sel_none).pack(side="left", padx=(0, 6))
        self._mk_btn(sel, "Reset",        "#445566",  self._sel_none).pack(side="left")

        # download buttons
        tk.Frame(self, bg=DIV, height=1).pack(fill="x", pady=(6, 0))
        tk.Label(self, text="Download Actions", bg=BG, fg=TEXT_W,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(5, 3))
        dl = tk.Frame(self, bg=BG)
        dl.pack(fill="x", padx=12, pady=(0, 6))
        self._btn_sel = self._mk_btn(dl, "Download Selected",  C_CYAN, self._dl_selected, fg=BG)
        self._btn_all = self._mk_btn(dl, "Download All",       C_PINK, self._dl_all)
        self._btn_thb = self._mk_btn(dl, "Download Thumbnail", C_GOLD, self._dl_thumbnail, fg=BG)
        for b in (self._btn_sel, self._btn_all, self._btn_thb):
            b.pack(side="left", fill="x", expand=True, padx=(0, 5), ipady=8)

        # status bar
        tk.Frame(self, bg=DIV, height=1).pack(fill="x")
        self._status = tk.StringVar(value="Paste a ReelShort or DramaBox URL and click Fetch Video")
        tk.Label(self, textvariable=self._status, bg=BG, fg=TEXT_G,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=12, pady=3)

    def _build_info(self, p):
        self._lbl_title  = tk.Label(p, text="Title:\n-", bg=BG, fg=TEXT_W,
                                    font=("Segoe UI", 11, "bold"), justify="left",
                                    wraplength=260, anchor="nw")
        self._lbl_title.pack(anchor="w", padx=10, pady=(14, 4))
        self._lbl_site   = tk.Label(p, text="", bg=BG, fg=C_CYAN,
                                    font=("Segoe UI", 10, "bold"), anchor="w")
        self._lbl_site.pack(anchor="w", padx=10, pady=2)
        self._lbl_total  = tk.Label(p, text="Total Episodes: -", bg=BG, fg=TEXT_G,
                                    font=("Segoe UI", 10), anchor="w")
        self._lbl_total.pack(anchor="w", padx=10, pady=2)
        self._lbl_sel    = tk.Label(p, text="Selected: 0", bg=BG, fg=C_CYAN,
                                    font=("Segoe UI", 10, "bold"), anchor="w")
        self._lbl_sel.pack(anchor="w", padx=10, pady=2)
        self._thumb_lbl  = tk.Label(p, bg=BG, text="", font=("Segoe UI", 36), fg=TEXT_G)
        self._thumb_lbl.pack(padx=10, pady=(12, 4))

    # ── episode grid ───────────────────────────────────────────────────────
    def _on_resize(self, event):
        self._canvas.itemconfig(self._cwin, width=event.width)
        self._rebuild_grid()

    def _rebuild_grid(self):
        for w in self._inner.winfo_children():
            w.destroy()
        self._ep_btns.clear()
        if not self._ep_vars:
            return
        W = self._canvas.winfo_width() or 600
        TW = 74; GAP = 5
        cols = max(1, (W - GAP) // (TW + GAP))
        for idx, (cid, (var, ch, ps)) in enumerate(self._ep_vars.items()):
            serial  = ch["serial_number"]
            is_vip  = ps and serial >= ps and serial != 0
            label   = "T" if serial == 0 else str(serial)
            r, c    = divmod(idx, cols)
            cell = tk.Frame(self._inner, bg=BG_GRID, width=TW, height=TW)
            cell.grid(row=r, column=c, padx=GAP//2, pady=GAP//2)
            cell.pack_propagate(False)
            bg  = TILE_ON if var.get() else TILE_OFF
            btn = tk.Button(cell, text=label, bg=bg, fg=TEXT_W,
                            font=("Segoe UI", 10, "bold"), relief="flat",
                            activebackground=TILE_ON, cursor="hand2",
                            command=lambda i=cid: self._toggle(i))
            btn.place(relwidth=1, relheight=1)
            self._ep_btns[cid] = btn
            if is_vip:
                tk.Label(cell, text="VIP", bg=VIP_BADGE, fg=TEXT_W,
                         font=("Segoe UI", 7, "bold"), padx=2).place(relx=0, rely=0, anchor="nw")

    def _toggle(self, cid):
        if cid not in self._ep_vars:
            return
        var, _, __ = self._ep_vars[cid]
        var.set(not var.get())
        btn = self._ep_btns.get(cid)
        if btn:
            btn.configure(bg=TILE_ON if var.get() else TILE_OFF)
        self._upd_sel_lbl()

    def _sel_all(self):
        for cid, (var, _, __) in self._ep_vars.items():
            var.set(True)
            if cid in self._ep_btns:
                self._ep_btns[cid].configure(bg=TILE_ON)
        self._upd_sel_lbl()

    def _sel_none(self):
        for cid, (var, _, __) in self._ep_vars.items():
            var.set(False)
            if cid in self._ep_btns:
                self._ep_btns[cid].configure(bg=TILE_OFF)
        self._upd_sel_lbl()

    def _count_sel(self):
        return sum(1 for (v, _, __) in self._ep_vars.values() if v.get())

    def _upd_sel_lbl(self):
        self._lbl_sel.configure(text=f"Selected: {self._count_sel()}")

    # ── fetch ──────────────────────────────────────────────────────────────
    def _paste(self):
        try:
            self.url_var.set(self.clipboard_get())
        except Exception:
            pass

    def _do_fetch(self):
        url = self.url_var.get().strip()
        if not url:
            return
        self._lock()
        self._set_status("Fetching series info...")
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def _fetch_worker(self, url):
        try:
            series = self.logic.get_series_info(url)
            self.after(0, self._on_fetched, series)
        except Exception as e:
            self.after(0, self._on_fetch_err, str(e))

    def _on_fetch_err(self, msg):
        self._set_status(f"Error: {msg}")
        self._unlock()

    # PUBLIC alias so main_ui can call win._on_fetched(series) directly
    def _on_fetched(self, series):
        self._series = series
        chapters   = series["chapter_list"]
        paid_start = series.get("paid_start") or 0
        site       = series.get("site", "reelshort")
        site_label = "ReelShort" if site == "reelshort" else "DramaBox"

        self._ep_vars.clear()
        self._ep_btns.clear()
        self._lbl_title.configure(text=f"Title:\n{series['book_title']}")
        self._lbl_site.configure(text=f"📺  {site_label}")
        self._lbl_total.configure(text=f"Total Episodes: {len(chapters)}")
        self._upd_sel_lbl()

        # update window title
        self.title(f"{site_label} Downloader — {series['book_title']}")

        # thumbnail
        tb = series.get("thumb_bytes")
        if tb:
            try:
                tb.seek(0)
                pil = Image.open(tb).resize((260, 165), Image.LANCZOS)
                self._thumb_ref = ImageTk.PhotoImage(pil)
                self._thumb_lbl.configure(image=self._thumb_ref, text="")
            except Exception:
                pass

        for ch in chapters:
            var = tk.BooleanVar(value=False)
            self._ep_vars[ch["chapter_id"]] = (var, ch, paid_start)

        self._rebuild_grid()
        self._unlock()
        self._set_status(f"Loaded {len(chapters)} episode(s)  [{site_label}]")

    # keep old name for compatibility (main_ui called _on_fetch_done in prev version)
    _on_fetch_done = _on_fetched

    # ── download ───────────────────────────────────────────────────────────
    def _pick_folder(self):
        f = filedialog.askdirectory(title="Choose save folder", initialdir=self.save_path)
        if f:
            self.save_path = f
        return self.save_path

    def _dl_selected(self):
        if not self._series or self._busy:
            return
        chosen = [ch for (_, (var, ch, __)) in self._ep_vars.items() if var.get()]
        if not chosen:
            messagebox.showwarning("No Selection", "Select at least one episode.")
            return
        folder = self._pick_folder()
        if folder:
            self._start_dl(chosen, folder)

    def _dl_all(self):
        if not self._series or self._busy:
            return
        all_eps = [ch for (_, (var, ch, __)) in self._ep_vars.items()]
        folder  = self._pick_folder()
        if folder:
            self._start_dl(all_eps, folder)

    def _dl_thumbnail(self):
        if not self._series:
            return
        tb = self._series.get("thumb_bytes")
        if not tb:
            messagebox.showinfo("No Thumbnail", "No thumbnail available.")
            return
        folder = self._pick_folder()
        if not folder:
            return
        safe = re.sub(r'[\\/:*?"<>|]', '_', self._series["book_title"])
        out  = os.path.join(folder, f"{safe}_thumbnail.jpg")
        try:
            tb.seek(0)
            Image.open(tb).save(out, "JPEG")
            messagebox.showinfo("Saved", f"Thumbnail saved:\n{out}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _start_dl(self, chapters, folder):
        self._lock()
        threading.Thread(target=self._dl_worker, args=(chapters, folder), daemon=True).start()

    def _dl_worker(self, chapters, folder):
        series = self._series
        title  = series["book_title"]
        safe   = re.sub(r'[\\/:*?"<>|]', '_', title)
        out_dir = os.path.join(folder, safe)
        os.makedirs(out_dir, exist_ok=True)
        total = len(chapters); done = 0; skipped = 0

        for i, ch in enumerate(chapters):
            serial = ch["serial_number"]
            label  = "Trailer" if serial == 0 else f"Episode {serial:03d}"
            out_f  = os.path.join(out_dir, f"{label} - {safe}.mp4")

            self.after(0, self._set_status, f"Downloading [{i+1}/{total}] {label}...")

            if os.path.exists(out_f):
                skipped += 1
                continue

            try:
                vurl, _ = self.logic.get_episode_video_url(series, ch)
                if not vurl:
                    skipped += 1
                    continue

                def _hook(d, _l=label, _i=i):
                    if d["status"] == "downloading":
                        pct = d.get("_percent_str", "").strip()
                        spd = d.get("_speed_str",   "").strip()
                        self.after(0, self._set_status,
                                   f"[{_i+1}/{total}] {_l}  {pct}  {spd}")

                opts = {
                    "outtmpl":        out_f.replace(".mp4", ".%(ext)s"),
                    "format":         "bestvideo+bestaudio/best",
                    "postprocessors": [{"key": "FFmpegVideoConvertor",
                                        "preferedformat": "mp4"}],
                    "progress_hooks": [_hook],
                    "quiet":          True,
                    "no_warnings":    True,
                }
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([vurl])
                done += 1

            except Exception:
                skipped += 1

        site_name = "ReelShort" if series.get("site") == "reelshort" else "DramaBox"
        self.logic.add_to_history(f"{title} ({done} ep)", "Video (MP4)", "Best", out_dir)
        self.after(0, self._dl_done, done, skipped)

    def _dl_done(self, done, skipped):
        self._unlock()
        self._set_status(f"Done — {done} downloaded, {skipped} skipped")
        messagebox.showinfo("Complete",
                            f"Done!\n\nDownloaded : {done}\nSkipped    : {skipped}")
