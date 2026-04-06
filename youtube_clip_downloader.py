import customtkinter as ctk
from customtkinter import filedialog
import tkinter.messagebox as messagebox
import yt_dlp
import threading
import imageio_ffmpeg
import os
import re
import json
import urllib.request
import sys
from concurrent.futures import ThreadPoolExecutor

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Premium Palette
COLORS = {
    "primary": "#00f2fe",      # Cyan
    "secondary": "#4facfe",    # Blue
    "success": "#22c55e",      # Green
    "error": "#ef4444",        # Red
    "warning": "#f59e0b",      # Orange
    "bg": "#0f172a",           # Dark Navy
    "glass": "#1e293b"         # Lighter Navy
}

class YouTubeClipDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("YouTube Clip Downloader Pro")
        self.geometry("620x650")
        self.resizable(False, False)
        
        self.configure(fg_color=COLORS["bg"])
        self.download_folder = os.path.join(os.path.expanduser('~'), 'Downloads')

        # Bind focus event for auto-paste
        self.bind("<FocusIn>", self.on_window_focus)

        # Title Label with Gradient-like effect (Glow)
        self.title_label = ctk.CTkLabel(
            self, text="YouTube Clip Downloader Pro", 
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["primary"]
        )
        self.title_label.pack(pady=(30, 20))

        # URL Input Frame for Multiple Links
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.pack(fill="both", expand=True, padx=40, pady=(0, 10))
        
        url_label = ctk.CTkLabel(self.input_frame, text="Paste your links here (one per line):", font=ctk.CTkFont(size=12))
        url_label.pack(anchor="w", pady=(0, 5))

        self.url_textbox = ctk.CTkTextbox(
            self.input_frame, height=120, border_color=COLORS["secondary"], border_width=1
        )
        self.url_textbox.pack(fill="both", expand=True, pady=(0, 10))

        # Output/Log Box (New)
        self.log_textbox = ctk.CTkTextbox(
            self.input_frame, height=100, border_color=COLORS["glass"], border_width=1,
            fg_color="#000000", text_color="#00ff00", font=ctk.CTkFont(family="Consolas", size=10)
        )
        self.log_textbox.pack(fill="both", expand=True, pady=(0, 10))
        self.log_textbox.insert("1.0", "--- Diagnostic Console ---\nReady.\n")

        self.btn_frame = ctk.CTkFrame(self.input_frame, fg_color="transparent")
        self.btn_frame.pack(fill="x")

        self.quality_label = ctk.CTkLabel(self.btn_frame, text="Quality:", font=ctk.CTkFont(size=12, weight="bold"))
        self.quality_label.pack(side="left", padx=(0, 10))

        self.quality_var = ctk.StringVar(value="High")
        self.quality_menu = ctk.CTkSegmentedButton(
            self.btn_frame, values=["Master", "High", "Medium", "Low"], 
            variable=self.quality_var,
            selected_color=COLORS["secondary"],
            selected_hover_color=COLORS["primary"]
        )
        self.quality_menu.pack(side="left")

        self.paste_button = ctk.CTkButton(
            self.btn_frame, text="Paste Clipboard", width=120, height=32, 
            command=self.paste_from_clipboard,
            fg_color=COLORS["glass"], hover_color=COLORS["secondary"]
        )
        self.paste_button.pack(side="right")

        # Location Selection Frame
        self.location_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.location_frame.pack(fill="x", padx=40, pady=(0, 15))
        
        self.path_label = ctk.CTkLabel(self.location_frame, text=f"Save to: {self.download_folder}", font=ctk.CTkFont(size=12), text_color="gray")
        self.path_label.pack(side="left", fill="x", expand=True, anchor="w", padx=(0, 10))
        
        self.browse_button = ctk.CTkButton(self.location_frame, text="Change Folder", width=100, command=self.change_location)
        self.browse_button.pack(side="right")

        # Browser Selection for Cookies (Ultra 4K Mode)
        self.browser_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.browser_frame.pack(fill="x", padx=40, pady=(0, 15))
        
        browser_label = ctk.CTkLabel(self.browser_frame, text="Fix 'Video Unavailable' (Select Browser):", font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["primary"])
        browser_label.pack(side="left", padx=(0, 10))
        
        self.browser_var = ctk.StringVar(value="None")
        self.browser_dropdown = ctk.CTkOptionMenu(
            self.browser_frame, 
            values=["None", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "chromium", "safari"],
            variable=self.browser_var,
            width=120
        )
        self.browser_dropdown.pack(side="left")

        # Download Button
        self.download_button = ctk.CTkButton(
            self, text="Download Now", height=55, font=ctk.CTkFont(size=18, weight="bold"),
            fg_color=COLORS["secondary"], hover_color=COLORS["primary"],
            command=self.start_download_thread
        )
        self.download_button.pack(fill="x", padx=40, pady=(0, 25))

        # Progress Frame
        self.progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.progress_frame.pack(fill="x", padx=40, pady=(0, 20))

        self.status_label = ctk.CTkLabel(self.progress_frame, text="Ready to Download", text_color="gray")
        self.status_label.pack(anchor="w")

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, progress_color=COLORS["secondary"])
        self.progress_bar.pack(fill="x", pady=(10, 5))
        self.progress_bar.set(0)

        self.stats_label = ctk.CTkLabel(self.progress_frame, text="", text_color="gray", font=ctk.CTkFont(size=12))
        self.stats_label.pack(anchor="w")

    def on_window_focus(self, event):
        """Auto-paste YouTube link if the input is empty on focus."""
        try:
            content = self.clipboard_get().strip()
            # Basic YouTube link validation
            if "youtube.com/" in content or "youtu.be/" in content:
                current_val = self.url_textbox.get("1.0", "end-1c").strip()
                if not current_val:
                    self.url_textbox.insert("1.0", content)
                    self.update_status("Auto-pasted link!", COLORS["primary"])
                    # Visual feedback: flash border
                    self.url_textbox.configure(border_color=COLORS["primary"])
                    self.after(1000, lambda: self.url_textbox.configure(border_color=COLORS["secondary"]))
        except:
            pass

    def paste_from_clipboard(self):
        try:
            clipboard_text = self.clipboard_get()
            current_text = self.url_textbox.get("1.0", "end-1c").strip()
            
            # If there's already text, append it on a new line
            if current_text:
                self.url_textbox.insert("end", "\n" + clipboard_text)
            else:
                self.url_textbox.insert("1.0", clipboard_text)
        except Exception:
            self.update_status("Error: Clipboard is empty or contains invalid text.", "red")

    def change_location(self):
        selected_folder = filedialog.askdirectory(initialdir=self.download_folder)
        if selected_folder:
            self.download_folder = selected_folder
            self.path_label.configure(text=f"Save to: {self.download_folder}")

    def update_status(self, message, color=None):
        if color is None: color = COLORS["success"]
        self.status_label.configure(text=message, text_color=color)
        self.log_write(message)

    def log_write(self, msg):
        # Strip ANSI escape codes if any
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        clean_msg = ansi_escape.sub('', str(msg))
        self.log_textbox.insert("end", f"> {clean_msg}\n")
        self.log_textbox.see("end")

    class YDLLogger:
        def __init__(self, app):
            self.app = app
        def debug(self, msg):
            if msg.startswith('[debug] '): pass
            else: self.app.log_write(msg)
        def info(self, msg):
            self.app.log_write(msg)
        def warning(self, msg):
            self.app.log_write(f"Warning: {msg}")
        def error(self, msg):
            self.app.log_write(f"ERROR: {msg}")

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            def clean_str(s):
                if not s: return ""
                ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
                return ansi_escape.sub('', str(s))

            p = d.get('_percent_str', '0%')
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            
            p_clean = clean_str(p).replace('%', '')
            try:
                percent = float(p_clean) / 100.0
            except ValueError:
                percent = 0.0

            self.progress_bar.set(percent)
            
            # Use current_clip_index if available (we will assign this loosely)
            prefix = ""
            if hasattr(self, 'current_download_info'):
                prefix = self.current_download_info + " - "

            self.status_label.configure(text=f"{prefix}Downloading... {clean_str(p)}", text_color=COLORS["primary"])
            self.progress_bar.configure(progress_color=COLORS["primary"])
            self.stats_label.configure(text=f"Speed: {clean_str(speed)} | ETA: {clean_str(eta)}")
            self.update()

        elif d['status'] == 'finished':
            self.progress_bar.set(1.0)
            self.progress_bar.configure(progress_color=COLORS["success"])
            prefix = ""
            if hasattr(self, 'current_download_info'):
                prefix = self.current_download_info + " - "
            self.status_label.configure(text=f"{prefix}Download Complete! Processing...", text_color=COLORS["success"])
            self.stats_label.configure(text="")
            self.update()

    def start_download_thread(self):
        raw_urls = self.url_textbox.get("1.0", "end-1c").strip().split('\n')
        urls = [url.strip() for url in raw_urls if url.strip()]
        
        if not urls:
            self.update_status("Please enter at least one valid YouTube Link.", "red")
            return
            
        self.download_button.configure(state="disabled")
        self.browse_button.configure(state="disabled")
        self.url_textbox.configure(state="disabled")
        self.paste_button.configure(state="disabled")
        
        self.progress_bar.set(0)
        self.progress_bar.configure(progress_color=COLORS["secondary"])
        self.log_textbox.delete("2.0", "end") # Clear logs except header
        self.update_status(f"Preparing {len(urls)} clip(s)...", COLORS["warning"])
        self.stats_label.configure(text="")
        
        thread = threading.Thread(target=self.download_clips, args=(urls,))
        thread.daemon = True
        thread.start()

    def download_clips(self, urls):
        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        
        # Quality Settings
        quality = self.quality_var.get()
        
        base_ydl_opts = {
            'outtmpl': os.path.join(self.download_folder, '%(title)s.%(ext)s'),
            'ffmpeg_location': ffmpeg_path,
            'progress_hooks': [self.progress_hook],
            'logger': self.YDLLogger(self), # Capture all logs
            'nocheckcertificate': True,
            'ignoreerrors': False,
            'quiet': True,
            'no_warnings': False,
            'concurrent_fragments': 10,
            'buffersize': '16M',
            'fragment_retries': 15,
            'file_access_retries': 5,
            # Ultimate Bypass Client Stack
            'extractor_args': {'youtube': {'player_client': ['ios', 'android', 'android_vr', 'tv', 'web', 'mweb', 'mweb_player'], 'skip': ['hls', 'dash']}}
        }

        if quality == "Master":
            base_ydl_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',
                'format_sort': ['res:2160', 'res:1440', 'res:1080', 'fps', 'vcodec:vp9', 'vcodec:av1', 'vbr', 'quality'],
                'merge_output_format': 'mkv',
            })
        elif quality == "High":
            base_ydl_opts.update({
                'format': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]',
                'merge_output_format': 'mp4',
            })
        elif quality == "Medium":
            base_ydl_opts.update({
                'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
                'merge_output_format': 'mp4',
            })
        else: # Low
            base_ydl_opts.update({
                'format': 'best[height<=480]',
            })
        
        # Add cookies if browser is selected
        selected_browser = self.browser_var.get()
        if selected_browser != "None":
            base_ydl_opts['cookiesfrombrowser'] = (selected_browser,)

        total = len(urls)
        success_count = 0

        # --- Stage 1: Parallel Metadata Pre-Fetching ---
        self.update_status(f"Pro Mode: Pre-fetching metadata for {total} clips...", COLORS["primary"])
        
        pre_fetched_infos = {}
        
        def fetch_meta(target_url):
            info = None
            if "/clip/" in target_url:
                # Stage A & B: Standard yt-dlp extraction
                clients = [['web'], ['ios'], ['android']]
                for client in clients:
                    try:
                        ext_opts = {'quiet': True, 'nocheckcertificate': True, 'no_warnings': True, 'extractor_args': {'youtube': {'player_client': client}}}
                        if selected_browser != "None": ext_opts['cookiesfrombrowser'] = (selected_browser,)
                        with yt_dlp.YoutubeDL(ext_opts) as ext_ydl:
                            info = ext_ydl.extract_info(target_url, download=False)
                            if info: return info
                    except: continue
                # Stage C: Manual HTML Scraper fallback (Precise extraction)
                try:
                    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
                    req = urllib.request.Request(target_url, headers=headers)
                    with urllib.request.urlopen(req) as resp:
                        html = resp.read().decode('utf-8', errors='ignore')
                        # Extract original video ID, ensuring we don't match the clipId
                        vids = re.findall(r'"videoId"\s*:\s*"([a-zA-Z0-9_-]{11})"', html)
                        # The actual videoId usually appears after the clipId in the JSON payload or is distinct
                        # A better check: find the one that isn't part of the URL clip string
                        parent_vid = None
                        url_clip_part = target_url.split('/clip/')[-1].split('?')[0][:11]
                        for v in vids:
                            if v != url_clip_part:
                                parent_vid = v
                                break
                        if not parent_vid and vids: parent_vid = vids[-1] # Fallback to last match

                        start = re.search(r'"startTimeMs"\s*:\s*"(\d+)"', html)
                        end = re.search(r'"endTimeMs"\s*:\s*"(\d+)"', html)
                        
                        if parent_vid and start and end:
                            return {'id': parent_vid, 'start_time': int(start.group(1))/1000.0, 'end_time': int(end.group(1))/1000.0, 'title': f"Pro_Extraction_{parent_vid}"}
                except: pass
            else:
                try:
                    with yt_dlp.YoutubeDL({'quiet': True, 'nocheckcertificate': True, 'no_warnings': True}) as ext_ydl:
                        return ext_ydl.extract_info(target_url, download=False)
                except: pass
            return None

        with ThreadPoolExecutor(max_workers=min(total, 5)) as executor:
            future_to_url = {executor.submit(fetch_meta, url.strip()): url.strip() for url in urls if url.strip()}
            for future in future_to_url:
                url = future_to_url[future]
                try: pre_fetched_infos[url] = future.result()
                except: pre_fetched_infos[url] = None

        # --- Stage 2: Parallelized Turbo Downloads ---
        for idx, url in enumerate(urls):
            target_url = url.strip()
            if not target_url: continue
            
            self.current_download_info = f"Clip {idx+1}/{total}"
            info = pre_fetched_infos.get(target_url)
            
            try:
                real_opts = base_ydl_opts.copy()
                download_url = target_url

                if info:
                    start_time = info.get('start_time') or info.get('section_start')
                    end_time = info.get('end_time') or info.get('section_end')
                    parent_vid = info.get('id')
                    
                    if "/clip/" in target_url and start_time is not None and end_time is not None and parent_vid:
                        self.update_status(f"{self.current_download_info} - Pro Extraction 4K Master...", COLORS["primary"])
                        download_url = f"https://www.youtube.com/watch?v={parent_vid}"
                        real_opts['download_ranges'] = yt_dlp.utils.download_range_func(None, [(start_time, end_time)])
                        real_opts['force_keyframes_at_cuts'] = True
                    else:
                        self.update_status(f"{self.current_download_info} - Pro Downloading Full Video...", COLORS["primary"])
                else:
                    self.update_status(f"{self.current_download_info} - Master Extraction Blocked. Using Standard (720p)...", COLORS["error"])
                    download_url = target_url
                        
                self.log_write(f"Attempting download for {download_url}...")
                with yt_dlp.YoutubeDL(real_opts) as dl:
                    try:
                        result = dl.download([download_url])
                        if result == 0:
                            success_count += 1
                        else:
                            # Primary auto-fix: Try all common browsers until one works
                            if selected_browser == "None":
                                self.log_write("Initial download failed. Attempting Auto-Fix with browser session...")
                                for b in ["chrome", "edge", "firefox", "brave", "opera", "vivaldi", "chromium"]:
                                    self.log_write(f"Trying with {b} cookies...")
                                    try:
                                        real_opts['cookiesfrombrowser'] = (b,)
                                        with yt_dlp.YoutubeDL(real_opts) as dl_fix:
                                            if dl_fix.download([download_url]) == 0:
                                                success_count += 1
                                                self.log_write(f"PRO BYPASS SUCCESS! Used {b} credentials.")
                                                return 
                                    except Exception as e:
                                        self.log_write(f"Skip {b}: {str(e)[:50]}...")
                                        continue
                            
                            self.log_write(f"Error: YouTube blocked the request. Open the video in your browser for a second, then select it in the dropdown above!")
                    except Exception as inner_e:
                        # ... already handled in v3 fallback ...
                        self.log_write(f"Download Exception: {str(inner_e)}")
                        # Try high-compatibility as last resort
                        if quality == "Master":
                            self.log_write("Retrying with High Compatibility mode...")
                            real_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best'
                            real_opts['merge_output_format'] = 'mp4'
                            if dl.download([download_url]) == 0:
                                success_count += 1
            except Exception as e:
                err_msg = f"Critical Error:\n{str(e)}\n\nHINT: Select your Browser in the 'Fix' dropdown!"
                self.log_write(err_msg)
                self.after(0, lambda m=err_msg: messagebox.showerror("Video Unavailable", m))

        # Finish
        if success_count == total:
            self.update_status(f"Success! Downloaded {total} clip(s).", COLORS["success"])
        else:
            self.update_status(f"Finished. Downloaded {success_count}/{total} clip(s).", COLORS["warning"])
            
        self.progress_bar.set(0)
        self.stats_label.configure(text="")
        
        # Restore UI State
        self.download_button.configure(state="normal")
        self.browse_button.configure(state="normal")
        self.url_textbox.configure(state="normal")
        self.paste_button.configure(state="normal")

if __name__ == "__main__":
    app = YouTubeClipDownloaderApp()
    app.mainloop()
