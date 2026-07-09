# main_ui.py
import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import threading
import os
import sys
from PIL import Image

# នាំចូល Logic
from downloader_logic import DownloaderLogic

# --- មុខងារពិសេសទាញយក Path រូបភាពដែលបង្កប់ក្នុង .exe ---
def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

ctk.set_appearance_mode("Dark")

class ProfessionalDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.logic = DownloaderLogic()

        self.title("P Download Pro v3.0")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.geometry(f"{screen_width}x{screen_height}+0+0")
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 1. កំណត់ Icon លើ Title Bar កម្មវិធី
        logo_path = get_resource_path("logo.ico")
        if os.path.exists(logo_path):
            try:
                self.iconbitmap(logo_path)
            except Exception:
                pass

        self.color_sidebar = ("#F0F2F5", "#1A1A1A")
        self.color_main_bg = ("#FFFFFF", "#121212")
        self.color_card = ("#F8F9FA", "#1E1E1E")
        self.color_border = ("#E4E6EB", "#2D2D2D")
        self.color_text_main = ("#050505", "#FFFFFF")
        self.color_primary = ("#007AFF", "#3B8ED0")

        self.configure(fg_color=self.color_main_bg)

        self.create_sidebar()
        self.create_main_content()
        self.create_history_table()

        self.select_page("Home")

    def create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color=self.color_sidebar, border_width=1, border_color=self.color_border)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(5, weight=1)

        # 2. បង្ហាញរូបភាព Logo លើ Sidebar
        logo_path = get_resource_path("logo.ico")
        if os.path.exists(logo_path):
            try:
                logo_img = ctk.CTkImage(light_image=Image.open(logo_path), dark_image=Image.open(logo_path), size=(80, 80))
                self.logo_label = ctk.CTkLabel(self.sidebar_frame, image=logo_img, text="")
                self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 10))
                
                self.title_label = ctk.CTkLabel(self.sidebar_frame, text="P DOWNLOAD", font=ctk.CTkFont(family="Cascadia Code", size=18, weight="bold"), text_color=self.color_primary)
                self.title_label.grid(row=0, column=0, padx=20, pady=(130, 20))
            except Exception:
                self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="P\nDOWNLOAD", font=ctk.CTkFont(family="Cascadia Code", size=24, weight="bold"), text_color=self.color_primary)
                self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 40))
        else:
            self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="P\nDOWNLOAD", font=ctk.CTkFont(family="Cascadia Code", size=24, weight="bold"), text_color=self.color_primary)
            self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 40))

        # Menu Buttons
        self.home_btn = ctk.CTkButton(self.sidebar_frame, text="🏠 ទំព័រដើម", font=ctk.CTkFont(family="Khmer OS Battambang", size=14), fg_color="transparent", text_color=self.color_text_main, hover_color=("#E4E6EB", "#333333"), anchor="w", command=lambda: self.select_page("Home"))
        self.home_btn.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        self.history_btn = ctk.CTkButton(self.sidebar_frame, text="📜 ប្រវត្តិទាញយក", font=ctk.CTkFont(family="Khmer OS Battambang", size=14), fg_color="transparent", text_color=self.color_text_main, hover_color=("#E4E6EB", "#333333"), anchor="w", command=lambda: self.select_page("History"))
        self.history_btn.grid(row=2, column=0, padx=10, pady=5, sticky="ew")

        self.theme_label = ctk.CTkLabel(self.sidebar_frame, text="រចនាប័ទ្មពណ៌:", font=ctk.CTkFont(family="Khmer OS Battambang", size=12), text_color=self.color_text_main)
        self.theme_label.grid(row=6, column=0, padx=20, pady=(10, 0), sticky="w")
        self.theme_optionmenu = ctk.CTkOptionMenu(self.sidebar_frame, values=["Dark", "Light", "System"], command=self.change_appearance_mode, font=ctk.CTkFont(size=12), fg_color=self.color_primary, button_color=self.color_primary)
        self.theme_optionmenu.grid(row=7, column=0, padx=20, pady=(0, 20), sticky="ew")

    def create_main_content(self):
        self.home_frame = ctk.CTkFrame(self, fg_color="transparent")
        
        self.main_label = ctk.CTkLabel(self.home_frame, text="ទាញយកវីដេអូកម្រិត Professional", font=ctk.CTkFont(family="Khmer OS Battambang", size=28, weight="bold"), text_color=self.color_text_main)
        self.main_label.pack(pady=(60, 40))

        self.url_frame = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        self.url_frame.pack(pady=20, padx=100, fill="x")

        self.url_entry = ctk.CTkEntry(self.url_frame, placeholder_text="បិទភ្ជាប់ URL វីដេអូនៅទីនេះ (YouTube, FB, TikTok, IG...)", font=ctk.CTkFont(size=14), height=45, fg_color=self.color_card, text_color=self.color_text_main, border_color=self.color_border)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.paste_btn = ctk.CTkButton(self.url_frame, text="📋 Paste", width=100, height=45, font=ctk.CTkFont(family="Khmer OS Battambang", size=12), fg_color=self.color_primary, text_color="white", command=self.paste_from_clipboard)
        self.paste_btn.pack(side="right")

        self.adv_frame = ctk.CTkFrame(self.home_frame, fg_color=self.color_card, border_width=1, border_color=self.color_border, corner_radius=12)
        self.adv_frame.pack(pady=30, padx=100, fill="x")

        self.adv_title = ctk.CTkLabel(self.adv_frame, text="⚙️ ការកំណត់កម្រិតខ្ពស់", font=ctk.CTkFont(family="Khmer OS Battambang", size=14, weight="bold"), text_color=self.color_primary)
        self.adv_title.grid(row=0, column=0, columnspan=4, padx=20, pady=(15, 5), sticky="w")

        self.format_label = ctk.CTkLabel(self.adv_frame, text="ប្រភេទ File Output:", font=ctk.CTkFont(family="Khmer OS Battambang", size=12), text_color=self.color_text_main)
        self.format_label.grid(row=1, column=0, padx=20, pady=15, sticky="w")
        self.format_option = ctk.CTkOptionMenu(self.adv_frame, values=["MP4 (Video)", "MKV (Video)", "MP3 (Audio)", "M4A (Audio)"], command=self.update_quality_options, fg_color=self.color_sidebar, button_color=self.color_sidebar, text_color=self.color_text_main, button_hover_color=self.color_border)
        self.format_option.grid(row=1, column=1, padx=20, pady=15, sticky="ew")

        self.quality_label = ctk.CTkLabel(self.adv_frame, text="Resolution/Quality:", font=ctk.CTkFont(family="Khmer OS Battambang", size=12), text_color=self.color_text_main)
        self.quality_label.grid(row=1, column=2, padx=20, pady=15, sticky="w")
        self.quality_option = ctk.CTkOptionMenu(self.adv_frame, values=["Best Available", "1080p", "720p"], fg_color=self.color_sidebar, button_color=self.color_sidebar, text_color=self.color_text_main, button_hover_color=self.color_border)
        self.quality_option.grid(row=1, column=3, padx=20, pady=15, sticky="ew")

        self.path_label = ctk.CTkLabel(self.adv_frame, text="ទីតាំងរក្សាទុក:", font=ctk.CTkFont(family="Khmer OS Battambang", size=12), text_color=self.color_text_main)
        self.path_label.grid(row=2, column=0, padx=20, pady=(0, 15), sticky="w")
        
        self.path_entry = ctk.CTkEntry(self.adv_frame, font=ctk.CTkFont(size=12), fg_color=self.color_sidebar, text_color=self.color_text_main, border_color=self.color_border)
        self.path_entry.insert(0, self.logic.get_default_path())
        self.path_entry.grid(row=2, column=1, columnspan=2, padx=20, pady=(0, 15), sticky="ew")

        self.browse_btn = ctk.CTkButton(self.adv_frame, text="📁 ជ្រើសរើស Folder", width=120, font=ctk.CTkFont(family="Khmer OS Battambang", size=11), fg_color=self.color_sidebar, text_color=self.color_text_main, hover_color=self.border_color, border_width=1, border_color=self.color_border, command=self.browse_folder)
        self.browse_btn.grid(row=2, column=3, padx=20, pady=(0, 15))

        self.download_section_frame = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        self.download_section_frame.pack(pady=40, padx=100, fill="x")

        self.download_btn = ctk.CTkButton(self.download_section_frame, text="🚀 ចាប់ផ្តើមទាញយក", font=ctk.CTkFont(family="Khmer OS Battambang", size=18, weight="bold"), height=55, corner_radius=10, fg_color=self.color_primary, text_color="white", command=self.start_download_thread)
        self.download_btn.pack(fill="x", pady=(0, 20))

        self.progress_info_frame = ctk.CTkFrame(self.download_section_frame, fg_color=self.color_card, border_width=1, border_color=self.color_border, corner_radius=12)
        
        self.prog_title_label = ctk.CTkLabel(self.progress_info_frame, text="កំពុងទាញយក៖ -", font=ctk.CTkFont(size=13, weight="bold"), anchor="w", text_color=self.color_text_main)
        self.prog_title_label.pack(fill="x", padx=15, pady=(10, 5))

        self.progress_bar = ctk.CTkProgressBar(self.progress_info_frame, height=12, progress_color=self.color_primary)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=15, pady=5)

        self.prog_stats_label = ctk.CTkLabel(self.progress_info_frame, text="0% | 0 MB / 0 MB | Speed: 0 KB/s", font=ctk.CTkFont(size=11), text_color="gray")
        self.prog_stats_label.pack(fill="x", padx=15, pady=(0, 10))

    def create_history_table(self):
        self.history_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.history_title = ctk.CTkLabel(self.history_frame, text="📊 របាយការណ៍ និងប្រវត្តិទាញយកវីដេអូ", font=ctk.CTkFont(family="Khmer OS Battambang", size=24, weight="bold"), text_color=self.color_text_main)
        self.history_title.pack(pady=(40, 10))

        self.table_container = ctk.CTkFrame(self.history_frame, fg_color="transparent")
        self.table_container.pack(fill="both", expand=True, padx=20)

        columns = ("id", "title", "type", "resolution", "path", "date")
        self.tree = ttk.Treeview(self.table_container, columns=columns, show="headings")
        
        self.tree.heading("id", text="ល.រ")
        self.tree.heading("title", text="ចំណងជើងវីដេអូ / បទចម្រៀង")
        self.tree.heading("type", text="ប្រភេទឯកសារ")
        self.tree.heading("resolution", text="កម្រិតច្បាស់")
        self.tree.heading("path", text="ទីតាំងរក្សាទុក")
        self.tree.heading("date", text="កាលបរិច្ឆេទ និងម៉ោង")

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("title", width=450, anchor="w")
        self.tree.column("type", width=120, anchor="center")
        self.tree.column("resolution", width=130, anchor="center")
        self.tree.column("path", width=350, anchor="w")
        self.tree.column("date", width=180, anchor="center")

        self.scrollbar_y = ttk.Scrollbar(self.table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.scrollbar_y.set)
        
        self.scrollbar_x = ttk.Scrollbar(self.table_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(xscrollcommand=self.scrollbar_x.set)

        self.tree.pack(fill="both", expand=True, side="top")
        self.scrollbar_y.pack(fill="y", side="right", before=self.tree)
        self.scrollbar_x.pack(fill="x", side="bottom")

        self.clear_btn = ctk.CTkButton(self.history_frame, text="🗑️ លុបប្រវត្តិទាំងអស់", font=ctk.CTkFont(family="Khmer OS Battambang", size=12, weight="bold"), fg_color="#E74C3C", hover_color="#C0392B", text_color="white", width=160, height=38, command=self.clear_history_action)
        self.clear_btn.pack(pady=15, anchor="e", padx=20)

    def clear_history_action(self):
        if not self.logic.download_history:
            messagebox.showinfo("ព័ត៌មាន", "មិនមានប្រវត្តិទាញយកសម្រាប់លុបទេ!")
            return
        confirm = messagebox.askyesno("បញ្ជាក់", "តើអ្នកពិតជាចង់លុបប្រវត្តិទាញយកទាំងអស់មែនទេ?")
        if confirm:
            self.logic.clear_all_history()
            self.refresh_history_table()
            messagebox.showinfo("ជោគជ័យ", "បានលុបប្រវត្តិទាញយករួចរាល់!")

    def refresh_history_table(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        for i, (title, file_type, resolution, save_path, date_str) in enumerate(self.logic.download_history):
            self.tree.insert("", "end", values=(i + 1, title, file_type, resolution, save_path, date_str))

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                p_str = d.get('_percent_str', '0%').replace('%', '')
                p_float = float(p_str) / 100
                self.progress_bar.set(p_float)
                filename = os.path.basename(d.get('filename', '-'))
                self.prog_title_label.configure(text=f"កំពុងទាញយក៖ {filename[:50]}..")
                stats = f"{int(p_float*100)}% | {d.get('_downloaded_bytes_str', '0MB')} / {d.get('_total_bytes_str', '?MB')} | ល្បឿន: {d.get('_speed_str', '0KB/s')}"
                self.prog_stats_label.configure(text=stats)
            except: pass

    def download_success(self, title):
        self.prog_title_label.configure(text=f"បានបញ្ចប់៖ {title}", text_color="#2ECC71")
        self.prog_stats_label.configure(text="ទាញយកជោគជ័យ! 🎉", text_color="#2ECC71")
        self.download_btn.configure(state="normal", text="🚀 ចាប់ផ្តើមទាញយក")
        messagebox.showinfo("ជោគជ័យ", "ការទាញយកបានសម្រេចជាស្ថាពរ!")

    def download_error(self, err_msg):
        self.prog_title_label.configure(text="ការទាញយកបរាជ័យ!", text_color="#E74C3C")
        self.prog_stats_label.configure(text=f"កំហុស៖ ប្រព័ន្ធជួបបញ្ហា", text_color="#E74C3C")
        self.download_btn.configure(state="normal", text="🚀 ចាប់ផ្តើមទាញយក")
        messagebox.showerror("កំហុស", f"មានបញ្ហា៖\n{err_msg}")

    def start_download_thread(self):
        self.download_btn.configure(state="disabled", text="កំពុងដំណើរការ...")
        self.progress_info_frame.pack(pady=10, padx=15, fill="x")
        self.progress_bar.set(0)
        self.prog_title_label.configure(text="កំពុងទាក់ទងទៅកាន់ Server...")

        threading.Thread(target=self.logic.process_download, args=(
            self.url_entry.get().strip(),
            self.path_entry.get().strip(),
            self.format_option.get(),
            self.quality_option.get(),
            self.progress_hook,
            self.download_success,
            self.download_error
        ), daemon=True).start()

    def select_page(self, page_name):
        self.home_frame.grid_forget(); self.history_frame.grid_forget()
        active_bg = ("#E4E6EB", "#1F6AA5")
        self.home_btn.configure(fg_color=active_bg if page_name == "Home" else "transparent")
        self.history_btn.configure(fg_color=active_bg if page_name == "History" else "transparent")

        if page_name == "Home":
            self.home_frame.grid(row=0, column=1, rowspan=4, sticky="nsew", padx=20, pady=20)
        elif page_name == "History":
            self.history_frame.grid(row=0, column=1, rowspan=4, sticky="nsew", padx=20, pady=20)
            style = ttk.Style(); style.theme_use("clam")
            if ctk.get_appearance_mode() == "Light":
                style.configure("Treeview", background="#FFFFFF", foreground="#050505", fieldbackground="#FFFFFF")
                style.configure("Treeview.Heading", background="#F0F2F5", foreground="#050505")
            else:
                style.configure("Treeview", background="#1E1E1E", foreground="#FFFFFF", fieldbackground="#1E1E1E")
                style.configure("Treeview.Heading", background="#333333", foreground="#FFFFFF")
            self.refresh_history_table()

    def update_quality_options(self, choice):
        if "Audio" in choice: self.quality_option.configure(values=["Best Audio", "320kbps", "192kbps"]); self.quality_option.set("Best Audio")
        else: self.quality_option.configure(values=["Best Available", "1080p", "720p"]); self.quality_option.set("Best Available")

    def browse_folder(self):
        f = filedialog.askdirectory()
        if f: self.path_entry.delete(0, 'end'); self.path_entry.insert(0, f)

    def paste_from_clipboard(self):
        try: self.url_entry.delete(0, 'end'); self.url_entry.insert(0, self.clipboard_get())
        except: pass

    def change_appearance_mode(self, mode):
        ctk.set_appearance_mode(mode)
        self.select_page("Home")

if __name__ == "__main__":
    app = ProfessionalDownloaderApp()
    app.mainloop()