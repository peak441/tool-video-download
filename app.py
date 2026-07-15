import tkinter as tk
from tkinter import messagebox
from downloader import download_video
import re


def start_download():

    raw_input = url_entry.get().strip()

    # Regex to extract the actual URL from the text (handles cases where error logs are pasted)
    url_match = re.search(r'(https?://[^\s\'"]+)', raw_input)

    if not url_match:
        messagebox.showerror("Error", "No valid URL found. Please paste a link starting with http or https.")
        return

    url = url_match.group(1)

    try:
        download_path = download_video(url)
        messagebox.showinfo("Success", f"Video Download Complete!\nLocation: {download_path}")

    except Exception as e:
        messagebox.showerror("Error", str(e))


# Create Window
root = tk.Tk()
root.title("Universal Video Downloader")
root.geometry("500x300")
root.resizable(False, False)

# Title
title_label = tk.Label(
    root,
    text="Video Downloader",
    font=("Arial", 18, "bold")
)

title_label.pack(pady=20)

# URL Label
url_label = tk.Label(
    root,
    text="Paste Video URL (YouTube, DramaTV, NetShort, etc.)"
)

url_label.pack()

# URL Entry
url_entry = tk.Entry(
    root,
    width=50,
    font=("Arial", 12)
)

url_entry.pack(pady=10)

# Download Button
download_btn = tk.Button(
    root,
    text="Download Video",
    font=("Arial", 12),
    bg="red",
    fg="white",
    command=start_download
)

download_btn.pack(pady=20)

# Run App
root.mainloop()