#!/usr/bin/env python3
"""
PCloud Browser - Application graphique pour parcourir PCloud et extraire les liens streaming
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import requests
import json
import re
from urllib.parse import urljoin, urljoin as url_join

DEFAULT_TIMEOUT = 15

class StreamFormatPanel(ttk.Frame):
    """Panneau pour sélectionner les formats vidéo et audio"""
    
    def __init__(self, parent, mode="hls"):
        super().__init__(parent)
        self.mode = mode
        self.hls_url = None
        self.filename = None
        self.video_formats = []
        self.audio_formats = []
        self.subtitle_tracks = []
        self.selected_video = tk.StringVar()
        self.selected_audio = []
        self.output_format = tk.StringVar(value="mkv")
        self.output_dir = tk.StringVar(value=self.default_output_dir())
        self.cleanup_sources_var = tk.BooleanVar(value=True)
        self.last_output_path = None
        self.download_in_progress = False
        
        self.create_widgets()

    def load_hls(self, hls_url, filename):
        """Charger un lien HLS dans le panneau"""
        self.hls_url = hls_url
        self.filename = filename
        if hasattr(self, 'file_label'):
            self.file_label.config(text=f"Fichier: {filename}")
        if hasattr(self, 'loading_label'):
            self.loading_label.config(text="Chargement des formats...")
        self.clear_panel_content()
        self.clear_logs()
        self.load_formats_async()

    def load_formats_async(self):
        """Charger les formats dans un thread pour ne pas bloquer l'UI"""
        import threading

        def worker():
            try:
                self.parse_master_m3u8()
            except Exception as e:
                self.after(0, lambda: messagebox.showerror(
                    "Erreur", f"Impossible de récupérer les formats:\n{str(e)}"
                ))
                self.after(0, self.destroy)

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
    
    def create_widgets(self):
        # Frame principal
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Label principal
        ttk.Label(main_frame, text="Formats disponibles (style yt-dlp)", font=("Arial", 12, "bold")).pack(pady=5)
        self.file_label = ttk.Label(main_frame, text="Fichier: -", font=("Arial", 9))
        self.file_label.pack(pady=2)
        self.loading_label = ttk.Label(main_frame, text="Chargement des formats...", font=("Arial", 9))
        self.loading_label.pack(pady=2)
        self.meta_label = ttk.Label(main_frame, text="", font=("Arial", 9))
        self.meta_label.pack(pady=2)

        output_frame = ttk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=5)
        ttk.Label(output_frame, text="Dossier de sortie:").pack(side=tk.LEFT)
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_dir)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(output_frame, text="Parcourir", command=self.browse_output_dir).pack(side=tk.LEFT)

        if self.mode == "mkvmerge":
            options_frame = ttk.Frame(main_frame)
            options_frame.pack(fill=tk.X, pady=2)
            ttk.Checkbutton(
                options_frame,
                text="Nettoyer sources apres MKV Merge",
                variable=self.cleanup_sources_var
            ).pack(side=tk.LEFT)
        
        # Frame pour les formats
        format_frame = ttk.Frame(main_frame)
        format_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Section vidéo
        video_label = ttk.Label(format_frame, text="📹 Qualités Vidéo:", font=("Arial", 10, "bold"))
        video_label.pack(anchor=tk.W, pady=5)
        
        # Treeview pour les formats vidéo
        video_scroll = ttk.Scrollbar(format_frame)
        video_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.video_tree = ttk.Treeview(format_frame, 
                                        columns=('select', 'id', 'resolution', 'fps', 'tbr', 'vcodec'),
                                        show='headings',
                                        height=4,
                                        yscrollcommand=video_scroll.set)
        
        self.video_tree.heading('select', text='Sélection')
        self.video_tree.heading('id', text='ID')
        self.video_tree.heading('resolution', text='Résolution')
        self.video_tree.heading('fps', text='FPS')
        self.video_tree.heading('tbr', text='Bitrate')
        self.video_tree.heading('vcodec', text='Codec')
        
        self.video_tree.column('select', width=60)
        self.video_tree.column('id', width=60)
        self.video_tree.column('resolution', width=100)
        self.video_tree.column('fps', width=50)
        self.video_tree.column('tbr', width=80)
        self.video_tree.column('vcodec', width=100)
        
        self.video_tree.pack(fill=tk.BOTH, expand=True)
        video_scroll.config(command=self.video_tree.yview)
        
        # Bind pour sélection vidéo
        self.video_tree.bind('<ButtonRelease-1>', self.on_video_select)
        
        # Section audio
        ttk.Separator(format_frame, orient='horizontal').pack(fill=tk.X, pady=10)

        audio_sub_frame = ttk.Frame(format_frame)
        audio_sub_frame.pack(fill=tk.BOTH, expand=True)
        audio_sub_frame.columnconfigure(0, weight=1)
        audio_sub_frame.columnconfigure(1, weight=1)

        audio_frame = ttk.LabelFrame(audio_sub_frame, text="🔊 Pistes Audio:")
        audio_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        subtitle_frame = ttk.LabelFrame(audio_sub_frame, text="💬 Sous-titres:")
        subtitle_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        audio_scroll_y = ttk.Scrollbar(audio_frame)
        audio_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        self.audio_listbox = tk.Listbox(audio_frame,
                         selectmode=tk.MULTIPLE,
                         height=6,
                         exportselection=False,
                         yscrollcommand=audio_scroll_y.set)
        self.audio_listbox.pack(fill=tk.BOTH, expand=True)
        audio_scroll_y.config(command=self.audio_listbox.yview)
        self.audio_listbox.bind('<<ListboxSelect>>', lambda event: self.generate_command())

        subtitle_scroll_y = ttk.Scrollbar(subtitle_frame)
        subtitle_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        self.subtitle_listbox = tk.Listbox(subtitle_frame,
                   selectmode=tk.MULTIPLE,
                   height=6,
                   exportselection=False,
                   yscrollcommand=subtitle_scroll_y.set)
        self.subtitle_listbox.pack(fill=tk.BOTH, expand=True)
        subtitle_scroll_y.config(command=self.subtitle_listbox.yview)
        self.subtitle_listbox.bind('<<ListboxSelect>>', lambda event: self.generate_command())
        
        # Frame pour les commandes
        cmd_frame = ttk.LabelFrame(main_frame, text="Commande de téléchargement", padding="10")
        cmd_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.cmd_text = scrolledtext.ScrolledText(cmd_frame, wrap=tk.WORD, height=5)
        self.cmd_text.pack(fill=tk.BOTH, expand=True)
        
        # Frame pour la progression (caché par défaut)
        self.progress_frame = ttk.LabelFrame(main_frame, text="Progression du téléchargement", padding="10")
        
        self.progress_status = ttk.Label(self.progress_frame, text="En attente...", font=('Arial', 9))
        self.progress_status.pack(pady=5)
        
        self.progress_bar = ttk.Progressbar(self.progress_frame, length=400, mode='determinate')
        self.progress_bar.pack(pady=5)
        
        self.progress_percent = ttk.Label(self.progress_frame, text="0%", font=('Arial', 10, 'bold'))
        self.progress_percent.pack(pady=2)
        
        self.cancel_button = ttk.Button(self.progress_frame, text="Annuler le téléchargement")
        self.cancel_button.pack(pady=5)

        # Frame pour les logs
        log_frame = ttk.LabelFrame(main_frame, text="Logs", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=False, pady=5)

        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=4)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Boutons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=5)

        ttk.Label(button_frame, text="Format:").pack(side=tk.LEFT, padx=5)
        format_combo = ttk.Combobox(button_frame,
                        values=["mkv", "mp4"],
                        state="readonly",
                        width=6,
                        textvariable=self.output_format)
        format_combo.pack(side=tk.LEFT)
        format_combo.bind('<<ComboboxSelected>>', lambda event: self.generate_command())
        if self.mode == "mkvmerge":
            self.output_format.set("mkv")
            format_combo.config(state="disabled")
        
        ttk.Button(button_frame, text="Générer commande", command=self.generate_command).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Copier commande", command=self.copy_command).pack(side=tk.LEFT, padx=5)
        self.download_btn = ttk.Button(button_frame, text="Télécharger", command=self.download)
        self.download_btn.pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Ouvrir dossier", command=self.open_output_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Effacer", command=self.clear_panel).pack(side=tk.RIGHT, padx=5)

    def default_output_dir(self):
        downloads_dir = os.path.expanduser("~/Downloads")
        if os.path.isdir(downloads_dir):
            return downloads_dir
        return os.getcwd()

    def browse_output_dir(self):
        start_dir = self.output_dir.get().strip() or os.getcwd()
        chosen = filedialog.askdirectory(initialdir=start_dir, title="Choisir un dossier de sortie")
        if chosen:
            self.output_dir.set(chosen)
            self.generate_command()

    def get_output_dir(self):
        return self.output_dir.get().strip() or os.getcwd()

    def ensure_output_dir(self):
        output_dir = self.get_output_dir()
        try:
            os.makedirs(output_dir, exist_ok=True)
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible de creer le dossier de sortie:\n{output_dir}\n\n{exc}")
            return None
        return output_dir

    def open_output_folder(self):
        target_path = self.last_output_path
        output_dir = os.path.dirname(target_path) if target_path else self.get_output_dir()
        if not output_dir or not os.path.isdir(output_dir):
            messagebox.showinfo("Info", "Aucun dossier de sortie disponible")
            return
        try:
            import subprocess
            import sys
            if sys.platform.startswith("linux"):
                subprocess.run(["xdg-open", output_dir], check=False)
            elif sys.platform == "darwin":
                subprocess.run(["open", output_dir], check=False)
            elif sys.platform.startswith("win"):
                os.startfile(output_dir)
        except Exception as exc:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir le dossier:\n{output_dir}\n\n{exc}")
        
    def parse_master_m3u8(self):
        """Parser les formats disponibles via yt-dlp -J (JSON)"""
        import subprocess

        self.video_formats = []
        self.audio_formats = []
        self.subtitle_tracks = []
        self.hls_meta = {}

        self.log("Chargement des formats via yt-dlp -J...")

        cmd = ['yt-dlp', '-J', self.hls_url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode != 0:
            raise Exception(f"Erreur yt-dlp: {result.stderr.strip()}")

        data = json.loads(result.stdout)
        formats = data.get('formats', [])
        subtitles = data.get('subtitles', {})
        auto_captions = data.get('automatic_captions', {})
        self.hls_meta = {
            'duration': data.get('duration_string') or data.get('duration'),
            'format_count': len(formats)
        }

        def add_subtitles(src, is_auto=False):
            for lang, tracks in (src or {}).items():
                for track in tracks:
                    ext = track.get('ext') or 'vtt'
                    name = track.get('name') or lang
                    self.subtitle_tracks.append({
                        'lang': lang,
                        'name': name,
                        'ext': ext,
                        'is_auto': is_auto
                    })

        add_subtitles(subtitles, is_auto=False)
        add_subtitles(auto_captions, is_auto=True)

        for fmt in formats:
            format_id = fmt.get('format_id')
            if not format_id:
                continue

            vcodec = (fmt.get('vcodec') or '').lower()
            acodec = (fmt.get('acodec') or '').lower()
            height = fmt.get('height')
            width = fmt.get('width')
            resolution = fmt.get('resolution')

            # Audio-only (robuste)
            is_audio_only = (vcodec == 'none' and acodec and acodec != 'none')
            if not is_audio_only and resolution == 'audio only':
                is_audio_only = True
            if not is_audio_only and re.match(r'^[vV]\d+a-', format_id):
                is_audio_only = True
            if not is_audio_only and acodec and acodec != 'none' and not height and not width:
                is_audio_only = True

            if is_audio_only:
                language = fmt.get('language') or '??'
                name = fmt.get('format_note') or language or format_id
                id_lang_match = re.match(r'^[vV]\d+a-(.+)$', format_id)
                if id_lang_match and language == '??':
                    language = id_lang_match.group(1)
                    name = name if name != '??' else language

                audio_info = {
                    'id': format_id,
                    'name': name,
                    'language': language,
                    'channels': fmt.get('audio_channels'),
                    'quality': (fmt.get('format_note') or '').lower()
                }
                abr = fmt.get('abr')
                if abr:
                    audio_info['bandwidth'] = int(abr * 1000)
                self.audio_formats.append(audio_info)

            # Video-only
            elif vcodec and vcodec != 'none' and (acodec == 'none' or not acodec):
                width = fmt.get('width')
                height = fmt.get('height')
                resolution = fmt.get('resolution')
                if not resolution and width and height:
                    resolution = f"{width}x{height}"

                if not resolution:
                    continue

                tbr = fmt.get('tbr')
                video_info = {
                    'id': format_id,
                    'resolution': resolution,
                    'fps': fmt.get('fps'),
                    'tbr': f"{int(tbr)}k" if tbr else '?',
                    'bandwidth': int(tbr * 1000) if tbr else 0,
                    'vcodec': vcodec
                }
                self.video_formats.append(video_info)

        self.video_formats.sort(key=lambda x: x.get('bandwidth', 0), reverse=True)

        self.after(0, self.display_formats)

    def log(self, message):
        """Ajouter un message dans la zone de logs"""
        if not hasattr(self, 'log_text'):
            return
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def clear_logs(self):
        """Effacer les logs"""
        if hasattr(self, 'log_text'):
            self.log_text.delete(1.0, tk.END)

    def clear_panel_content(self):
        """Nettoyer les listes et la zone de commande"""
        self.video_tree.delete(*self.video_tree.get_children())
        self.audio_listbox.delete(0, tk.END)
        if hasattr(self, 'subtitle_listbox'):
            self.subtitle_listbox.delete(0, tk.END)
        self.cmd_text.delete(1.0, tk.END)
        self.selected_video.set("")
        if hasattr(self, 'meta_label'):
            self.meta_label.config(text="")

    def clear_panel(self):
        """Réinitialiser l'affichage du panneau"""
        if self.download_in_progress:
            messagebox.showwarning("Téléchargement en cours", "Impossible d'effacer pendant un téléchargement")
            return
        self.clear_panel_content()
        self.hls_url = None
        self.filename = None
        if hasattr(self, 'file_label'):
            self.file_label.config(text="Fichier: -")
        if hasattr(self, 'loading_label'):
            self.loading_label.config(text="En attente d'un lien HLS")
        self.progress_frame.pack_forget()
    
    def display_formats(self):
        """Afficher les formats dans l'interface"""
        self.video_tree.delete(*self.video_tree.get_children())
        self.audio_listbox.delete(0, tk.END)
        if hasattr(self, 'subtitle_listbox'):
            self.subtitle_listbox.delete(0, tk.END)
        if hasattr(self, 'loading_label'):
            self.loading_label.config(text="Formats chargés")
        if hasattr(self, 'meta_label'):
            duration = self.hls_meta.get('duration') if hasattr(self, 'hls_meta') else None
            count = self.hls_meta.get('format_count') if hasattr(self, 'hls_meta') else None
            meta_parts = []
            if duration:
                meta_parts.append(f"Duree: {duration}")
            if count is not None:
                meta_parts.append(f"Formats: {count}")
            self.meta_label.config(text=" | ".join(meta_parts))
        # Afficher les vidéos
        for idx, fmt in enumerate(self.video_formats):
            values = (
                '○',  # Radio button visual
                fmt.get('id', '?'),
                fmt.get('resolution', '?'),
                fmt.get('fps', '25'),
                fmt.get('tbr', '?'),
                fmt.get('vcodec', 'unknown')
            )
            item_id = self.video_tree.insert('', 'end', values=values, tags=(str(idx),))
            
            # Sélectionner la meilleure qualité par défaut
            if idx == 0:
                self.video_tree.selection_set(item_id)
                self.selected_video.set(str(idx))
        
        # Afficher les audios
        for idx, audio in enumerate(self.audio_formats):
            # ID
            audio_id = audio.get('id', '?')
            
            # Calculer la qualité basée sur le bitrate
            quality = ""
            bandwidth = audio.get('bandwidth', 0)
            
            if bandwidth > 0:
                # Convertir en kbps
                kbps = bandwidth // 1000
                
                # Déterminer la qualité
                if kbps < 128:
                    quality = "low"
                elif kbps < 256:
                    quality = "medium"
                else:
                    quality = "high"
                
                # Affichage avec ID, bitrate et qualité
                bitrate_str = f"{kbps}k"
                display_text = f"[{audio_id}] {audio.get('name', 'Unknown')} ({audio.get('language', '??')}) - {bitrate_str}, {quality}"
            else:
                # Pas d'info de bitrate disponible
                display_text = f"[{audio_id}] {audio.get('name', 'Unknown')} ({audio.get('language', '??')})"
            
            # Ajouter info des channels si disponible
            if 'channels' in audio:
                channels = audio['channels']
                if channels is not None:
                    channels = str(channels)
                    if channels == "2":
                        display_text += " [Stereo]"
                    elif channels.startswith("6"):
                        display_text += " [5.1]"
                    elif channels.startswith("8"):
                        display_text += " [7.1]"
            
            self.audio_listbox.insert(tk.END, display_text)

        # Afficher les sous-titres
        for idx, sub in enumerate(self.subtitle_tracks):
            auto_flag = "auto" if sub.get('is_auto') else "" 
            label = f"[{sub.get('lang', '??')}] {sub.get('name', 'Unknown')} ({sub.get('ext', 'vtt')})"
            if auto_flag:
                label += " - auto"
            self.subtitle_listbox.insert(tk.END, label)

        if self.mode == "mkvmerge" and self.subtitle_tracks:
            self.subtitle_listbox.selection_set(0, tk.END)

        # Sélectionner le meilleur audio FR par défaut
        best_idx = None
        best_score = -1
        for idx, audio in enumerate(self.audio_formats):
            lang = (audio.get('language') or '').lower()
            if 'french' not in lang and 'fr' not in lang:
                continue
            score = audio.get('bandwidth', 0)
            quality = (audio.get('quality') or '').lower()
            if 'high' in quality:
                score += 100000
            elif 'medium' in quality:
                score += 50000
            if score > best_score:
                best_score = score
                best_idx = idx

        if best_idx is None and self.audio_formats:
            best_idx = 0

        if best_idx is not None:
            self.audio_listbox.selection_set(best_idx)
        
        # Générer la commande initiale
        self.generate_command()
        self.log("Formats affichés dans l'interface")
    
    def on_video_select(self, event):
        """Gérer la sélection d'un format vidéo"""
        selection = self.video_tree.selection()
        if selection:
            item = selection[0]
            tags = self.video_tree.item(item, 'tags')
            if tags:
                self.selected_video.set(tags[0])
                
                # Mettre à jour les symboles radio
                for child in self.video_tree.get_children():
                    values = list(self.video_tree.item(child, 'values'))
                    child_tags = self.video_tree.item(child, 'tags')
                    if child_tags and child_tags[0] == tags[0]:
                        values[0] = '●'  # Selected
                    else:
                        values[0] = '○'  # Unselected
                    self.video_tree.item(child, values=values)
                
                self.generate_command()
    
    def generate_command(self):
        """Générer la commande yt-dlp"""
        self.cmd_text.delete(1.0, tk.END)

        if self.mode == "mkvmerge":
            self.generate_command_mkvmerge()
            return

        if not self.hls_url or not self.filename:
            self.cmd_text.insert(tk.END, "⚠️ Ouvrez un lien HLS pour afficher les formats\n")
            return
        
        # Obtenir les sélections
        video_idx = self.selected_video.get()
        audio_indices = self.audio_listbox.curselection()
        subtitle_indices = self.subtitle_listbox.curselection() if hasattr(self, 'subtitle_listbox') else []
        
        if not video_idx:
            self.cmd_text.insert(tk.END, "⚠️ Veuillez sélectionner une qualité vidéo\n")
            return
        
        # Informations sur la sélection
        video_fmt = self.video_formats[int(video_idx)]
        video_id = video_fmt.get('id', '')
        self.cmd_text.insert(tk.END, f"📹 Sélection Vidéo:\n")
        self.cmd_text.insert(tk.END, f"   Résolution: {video_fmt.get('resolution')}\n")
        self.cmd_text.insert(tk.END, f"   Bitrate: {video_fmt.get('tbr')}\n")
        self.cmd_text.insert(tk.END, f"   Codec: {video_fmt.get('vcodec')}\n\n")
        
        if audio_indices:
            self.cmd_text.insert(tk.END, f"🔊 Pistes Audio sélectionnées:\n")
            for idx in audio_indices:
                audio = self.audio_formats[idx]
                bandwidth = audio.get('bandwidth', 0)
                quality_info = ""
                
                if bandwidth > 0:
                    kbps = bandwidth // 1000
                    if kbps < 128:
                        quality = "low"
                    elif kbps < 256:
                        quality = "medium"
                    else:
                        quality = "high"
                    quality_info = f" - {kbps}k ({quality})"
                
                channels_info = ""
                if 'channels' in audio:
                    channels = audio['channels']
                    if channels is not None:
                        channels = str(channels)
                        if channels == "2":
                            channels_info = " [Stereo]"
                        elif channels.startswith("6"):
                            channels_info = " [5.1]"
                        elif channels.startswith("8"):
                            channels_info = " [7.1]"
                
                self.cmd_text.insert(tk.END, f"   - {audio.get('id')} {audio.get('name')} ({audio.get('language')}){quality_info}{channels_info}\n")
            self.cmd_text.insert(tk.END, "\n")

        if subtitle_indices:
            self.cmd_text.insert(tk.END, f"💬 Sous-titres sélectionnés:\n")
            for idx in subtitle_indices:
                sub = self.subtitle_tracks[idx]
                auto_flag = " (auto)" if sub.get('is_auto') else ""
                self.cmd_text.insert(tk.END, f"   - {sub.get('lang')} {sub.get('name')} ({sub.get('ext')}){auto_flag}\n")
            self.cmd_text.insert(tk.END, "\n")
        
        output_format = self.output_format.get() or "mkv"
        if output_format == "mp4" and (len(audio_indices) > 1 or subtitle_indices):
            self.cmd_text.insert(tk.END, "⚠️ MP4 ne garde qu'une seule piste audio et ne supporte pas l'integration des sous-titres.\n")
            self.cmd_text.insert(tk.END, "   Pour plusieurs pistes audio/sous-titres, utilisez MKV.\n\n")

        # Construire le format selector
        audio_ids = [self.audio_formats[idx].get('id', '') for idx in audio_indices]
        if output_format == "mp4" and audio_ids:
            audio_ids = [audio_ids[0]]

        if audio_ids:
            format_selector = video_id + '+' + '+'.join(audio_ids)
        else:
            format_selector = video_id + '+bestaudio'

        # Préparer le nom de fichier
        import os
        base_name = os.path.splitext(self.filename)[0]  # Retirer l'extension existante
        safe_filename = base_name.replace(' ', '_').replace("'", "").replace('"', '')
        output_filename = f"{safe_filename}.{output_format}"
        output_dir = self.get_output_dir()
        output_path = os.path.join(output_dir, output_filename)
        
        # Obtenir l'URL du variant vidéo sélectionné
        from urllib.parse import urljoin
        variant_url = video_fmt.get('url', '')
        if variant_url:
            selected_stream_url = urljoin(self.hls_url, variant_url)
        else:
            selected_stream_url = self.hls_url
        self.cmd_text.insert(tk.END, f"📝 Fichier de sortie: {output_path}\n")
        self.cmd_text.insert(tk.END, f"🎯 URL du stream sélectionné:\n{selected_stream_url}\n\n")

        self.cmd_text.insert(tk.END, f"{'='*70}\n")
        self.cmd_text.insert(tk.END, f"🎬 COMMANDES DE TÉLÉCHARGEMENT\n")
        self.cmd_text.insert(tk.END, f"{'='*70}\n\n")
        
        # Commande yt-dlp optimisée (recommandée)
        self.cmd_text.insert(tk.END, f"📥 Avec yt-dlp -N 8 (recommandé - 8 connexions parallèles):\n")
        yt_dlp_cmd = f"yt-dlp -N 8 --merge-output-format {output_format}"
        if output_format == "mkv":
            yt_dlp_cmd += " --audio-multistreams"
        if subtitle_indices:
            sub_langs = ",".join([self.subtitle_tracks[i].get('lang') for i in subtitle_indices])
            yt_dlp_cmd += f" --write-subs --sub-langs '{sub_langs}' --sub-format best"
            if output_format == "mkv":
                yt_dlp_cmd += " --embed-subs"
        yt_dlp_cmd += f" -f '{format_selector}' '{selected_stream_url}' -o '{output_path}'"
        self.cmd_text.insert(tk.END, f"{yt_dlp_cmd}\n\n")
        
        # Commande yt-dlp avec format spécifique
        self.cmd_text.insert(tk.END, f"📥 Avec yt-dlp -N 8 (contrôle qualité):\n")
        yt_dlp_format_cmd = f"yt-dlp -N 8 --merge-output-format {output_format}"
        if output_format == "mkv":
            yt_dlp_format_cmd += " --audio-multistreams"
        yt_dlp_format_cmd += f" -f '{format_selector}'"
        if subtitle_indices:
            sub_langs = ",".join([self.subtitle_tracks[i].get('lang') for i in subtitle_indices])
            yt_dlp_format_cmd += f" --write-subs --sub-langs '{sub_langs}' --sub-format best"
            if output_format == "mkv":
                yt_dlp_format_cmd += " --embed-subs"
        yt_dlp_format_cmd += f" '{selected_stream_url}' -o '{output_path}'"
        self.cmd_text.insert(tk.END, f"{yt_dlp_format_cmd}\n\n")
        
        # Commande ffmpeg
        self.cmd_text.insert(tk.END, f"📥 Avec ffmpeg (copie directe):\n")
        ffmpeg_cmd = f"ffmpeg -i '{selected_stream_url}' -c copy '{output_path}'"
        self.cmd_text.insert(tk.END, f"{ffmpeg_cmd}\n\n")
        
        # Commande ffmpeg avec ré-encodage
        self.cmd_text.insert(tk.END, f"📥 Avec ffmpeg (ré-encodage si nécessaire):\n")
        ffmpeg_reencode_cmd = f"ffmpeg -i '{selected_stream_url}' -c:v libx264 -c:a aac '{output_path}'"
        self.cmd_text.insert(tk.END, f"{ffmpeg_reencode_cmd}\n\n")
        # Commande wget + ffmpeg (alternative)
        self.cmd_text.insert(tk.END, f"📥 Alternative avec aria2c (téléchargement multi-connexions):\n")
        aria2_cmd = f"aria2c -x 8 -s 8 '{selected_stream_url}' -o segments.m3u8 && ffmpeg -i segments.m3u8 -c copy '{output_path}'"
        self.cmd_text.insert(tk.END, f"{aria2_cmd}\n\n")
        
        # Commandes de lecture
        self.cmd_text.insert(tk.END, f"{'='*70}\n")
        self.cmd_text.insert(tk.END, f"📺 COMMANDES DE LECTURE\n")
        self.cmd_text.insert(tk.END, f"{'='*70}\n\n")
        
        self.cmd_text.insert(tk.END, f"VLC:    vlc '{selected_stream_url}'\n")
        self.cmd_text.insert(tk.END, f"MPV:    mpv '{selected_stream_url}'\n")
        self.cmd_text.insert(tk.END, f"ffplay: ffplay '{selected_stream_url}'\n")
        
        # Stocker le nom de fichier pour le téléchargement
        self.output_filename = output_path

    def normalize_lang(self, lang_value):
        """Normaliser le code langue pour mkvmerge"""
        if not lang_value:
            return None
        lang = str(lang_value).strip().lower()
        tokens = re.findall(r"[a-z]+", lang)
        if "french" in tokens or "fr" in tokens or "fra" in tokens:
            return "fr"
        if "english" in tokens or "en" in tokens or "eng" in tokens:
            return "en"
        if "spanish" in tokens or "es" in tokens or "spa" in tokens:
            return "es"
        for token in tokens:
            if len(token) == 2:
                return token
        return None

    def generate_command_mkvmerge(self):
        """Générer la commande mkvmerge + téléchargements séparés"""
        if not self.hls_url or not self.filename:
            self.cmd_text.insert(tk.END, "⚠️ Ouvrez un lien HLS pour afficher les formats\n")
            return

        video_idx = self.selected_video.get()
        audio_indices = self.audio_listbox.curselection()
        subtitle_indices = self.subtitle_listbox.curselection() if hasattr(self, 'subtitle_listbox') else []

        if not video_idx:
            self.cmd_text.insert(tk.END, "⚠️ Veuillez sélectionner une qualité vidéo\n")
            return

        video_fmt = self.video_formats[int(video_idx)]
        video_id = video_fmt.get('id', '')

        import os
        base_name = os.path.splitext(self.filename)[0]
        safe_filename = base_name.replace(' ', '_').replace("'", "").replace('"', '')
        output_dir = self.get_output_dir()

        video_file = os.path.join(output_dir, f"{safe_filename}.video.mp4")
        audio_items = []
        for idx in audio_indices:
            audio = self.audio_formats[idx]
            audio_id = audio.get('id', '')
            audio_file = os.path.join(output_dir, f"{safe_filename}.audio.{audio_id}.m4a")
            audio_items.append((audio_id, audio.get('language'), audio_file))

        subtitle_langs = [self.subtitle_tracks[i].get('lang') for i in subtitle_indices]
        subtitle_template = os.path.join(output_dir, f"{safe_filename}.sub.%(language)s.%(ext)s")

        self.cmd_text.insert(tk.END, "📦 Mode MKV Merge (téléchargements séparés)\n\n")
        self.cmd_text.insert(tk.END, f"📝 Sortie MKV: {os.path.join(output_dir, f'{safe_filename}.mkv')}\n")
        self.cmd_text.insert(tk.END, f"🎯 URL du stream:\n{self.hls_url}\n\n")

        self.cmd_text.insert(tk.END, f"{'='*70}\n")
        self.cmd_text.insert(tk.END, "⬇️ TÉLÉCHARGEMENT SÉPARÉ\n")
        self.cmd_text.insert(tk.END, f"{'='*70}\n\n")

        self.cmd_text.insert(tk.END, "1) Vidéo (mp4)\n")
        self.cmd_text.insert(tk.END, f"yt-dlp -N 8 -f '{video_id}' --remux-video mp4 '{self.hls_url}' -o '{video_file}'\n\n")

        if audio_items:
            self.cmd_text.insert(tk.END, "2) Audio (m4a)\n")
            for audio_id, _lang, audio_file in audio_items:
                self.cmd_text.insert(tk.END, f"yt-dlp -N 8 -f '{audio_id}' --extract-audio --audio-format m4a '{self.hls_url}' -o '{audio_file}'\n")
            self.cmd_text.insert(tk.END, "\n")

        if subtitle_langs:
            sub_langs_str = ",".join(subtitle_langs)
            self.cmd_text.insert(tk.END, "3) Sous-titres (vtt)\n")
            self.cmd_text.insert(tk.END, "yt-dlp -N 8 --write-subs --skip-download --sub-format vtt ")
            self.cmd_text.insert(tk.END, f"--sub-langs '{sub_langs_str}' '{self.hls_url}' -o '{subtitle_template}'\n\n")

        self.cmd_text.insert(tk.END, f"{'='*70}\n")
        self.cmd_text.insert(tk.END, "🧩 ASSEMBLAGE MKVMERGE\n")
        self.cmd_text.insert(tk.END, f"{'='*70}\n\n")

        mkv_cmd = ["mkvmerge", "-o", os.path.join(output_dir, f"{safe_filename}.mkv"), video_file]
        for _audio_id, lang, audio_file in audio_items:
            lang_code = self.normalize_lang(lang)
            if lang_code:
                mkv_cmd.extend(["--language", f"0:{lang_code}"])
            mkv_cmd.append(audio_file)

        if subtitle_langs:
            mkv_cmd.append(f"{safe_filename}.sub.*.vtt")

        self.cmd_text.insert(tk.END, " ".join(mkv_cmd) + "\n")

        self.output_filename = os.path.join(output_dir, f"{safe_filename}.mkv")
        
    def copy_command(self):
        """Copier la première commande dans le presse-papier"""
        content = self.cmd_text.get(1.0, tk.END)
        
        # Extraire la première commande yt-dlp
        for line in content.split('\n'):
            if line.startswith('yt-dlp'):
                self.clipboard_clear()
                self.clipboard_append(line)
                messagebox.showinfo("Succès", "Commande copiée dans le presse-papier!")
                return
        
        messagebox.showwarning("Attention", "Aucune commande à copier")
    
    def download(self):
        """Lancer le téléchargement directement avec yt-dlp"""
        if self.mode == "mkvmerge":
            self.download_mkvmerge()
            return
        video_idx = self.selected_video.get()
        if not video_idx:
            messagebox.showwarning("Attention", "Veuillez sélectionner une qualité vidéo")
            return
        
        # Obtenir le format vidéo sélectionné
        video_fmt = self.video_formats[int(video_idx)]
        video_id = video_fmt.get('id', '')
        
        # Obtenir les pistes audio sélectionnées
        audio_indices = self.audio_listbox.curselection()
        audio_ids = []
        for idx in audio_indices:
            audio_ids.append(self.audio_formats[idx].get('id', ''))

        output_format = self.output_format.get() or "mkv"
        if output_format == "mp4" and audio_ids:
            audio_ids = [audio_ids[0]]
        
        # Construire le format selector
        if audio_ids:
            # Format: video_id+audio_id1+audio_id2...
            format_selector = video_id + '+' + '+'.join(audio_ids)
        else:
            # Video + meilleure piste audio
            format_selector = video_id + '+bestaudio'
        
        # Préparer le nom de fichier
        import os
        base_name = os.path.splitext(self.filename)[0]
        safe_filename = base_name.replace(' ', '_').replace("'", "").replace('"', '')
        output_filename = f"{safe_filename}.{output_format}"
        output_dir = self.ensure_output_dir()
        if not output_dir:
            return
        output_path = os.path.join(output_dir, output_filename)

        # Sélectionner les sous-titres
        subtitle_indices = self.subtitle_listbox.curselection() if hasattr(self, 'subtitle_listbox') else []
        subtitle_langs = [self.subtitle_tracks[i].get('lang') for i in subtitle_indices]
        extra_args = ['--merge-output-format', output_format]
        if output_format == "mkv":
            extra_args.append('--audio-multistreams')
        if subtitle_langs:
            extra_args += ['--write-subs', '--sub-langs', ','.join(subtitle_langs), '--sub-format', 'best']
            if output_format == "mkv":
                extra_args.append('--embed-subs')
        
        self.start_download(output_path, format_selector, extra_args)

    def download_mkvmerge(self):
        """Télécharger séparément puis assembler avec mkvmerge"""
        video_idx = self.selected_video.get()
        if not video_idx:
            messagebox.showwarning("Attention", "Veuillez sélectionner une qualité vidéo")
            return

        video_fmt = self.video_formats[int(video_idx)]
        video_id = video_fmt.get('id', '')

        audio_indices = self.audio_listbox.curselection()
        audio_items = []
        for idx in audio_indices:
            audio = self.audio_formats[idx]
            audio_id = audio.get('id', '')
            audio_items.append((audio_id, audio.get('language')))

        subtitle_indices = self.subtitle_listbox.curselection() if hasattr(self, 'subtitle_listbox') else []
        subtitle_langs = [self.subtitle_tracks[i].get('lang') for i in subtitle_indices]

        import os
        base_name = os.path.splitext(self.filename)[0]
        safe_filename = base_name.replace(' ', '_').replace("'", "").replace('"', '')

        output_dir = self.ensure_output_dir()
        if not output_dir:
            return
        video_file = os.path.join(output_dir, f"{safe_filename}.video.mp4")
        audio_files = [(audio_id, lang, os.path.join(output_dir, f"{safe_filename}.audio.{audio_id}.m4a")) for audio_id, lang in audio_items]
        subtitle_template = os.path.join(output_dir, f"{safe_filename}.sub.%(language)s.%(ext)s")
        output_mkv = os.path.join(output_dir, f"{safe_filename}.mkv")

        total_stages = 1 + len(audio_files) + (1 if subtitle_langs else 0) + 1

        self.progress_frame.pack(fill=tk.X, pady=10)
        self.download_btn.config(state='disabled')
        self.download_in_progress = True
        self.progress_bar['value'] = 0
        self.progress_percent.config(text="0%")
        self.progress_status.config(text=f"Fichier: {output_mkv}\nInitialisation...")

        import subprocess
        import threading
        self.process = None
        self.cancelled = False

        def cancel_download():
            self.cancelled = True
            if self.process:
                try:
                    self.process.terminate()
                    self.progress_status.config(text="❌ Téléchargement annulé")
                except:
                    pass
            self.cancel_button.config(state='disabled', text="Annulation...")

        self.cancel_button.config(command=cancel_download, state='normal')
        self.cancel_button.config(text="STOP")

        def run_stage(cmd, stage_index, label):
            if self.cancelled:
                return False
            self.after(0, lambda: self.progress_status.config(text=label))
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            for line in self.process.stdout:
                if self.cancelled:
                    break
                line = line.strip()
                if '[download]' in line and '%' in line:
                    percent_match = re.search(r'(\d+\.?\d*)%', line)
                    if percent_match:
                        percent = float(percent_match.group(1))
                        overall = (stage_index + (percent / 100.0)) / total_stages * 100
                        self.after(0, lambda p=overall: self.progress_bar.config(value=p))
                        self.after(0, lambda p=overall: self.progress_percent.config(text=f"{p:.1f}%"))
                    size_match = re.search(r'of\s+~?([\d.]+\w+)', line)
                    speed_match = re.search(r'at\s+([\d.]+\w+/s)', line)
                    status_text = label
                    if speed_match:
                        status_text += f" - Vitesse: {speed_match.group(1)}"
                    if size_match:
                        status_text += f" - Taille: {size_match.group(1)}"
                    self.after(0, lambda t=status_text: self.progress_status.config(text=t))
            self.process.wait()
            return self.process.returncode == 0 and not self.cancelled

        def run_simple(cmd, stage_index, label):
            if self.cancelled:
                return False
            self.after(0, lambda: self.progress_status.config(text=label))
            self.process = subprocess.Popen(cmd)
            self.process.wait()
            overall = (stage_index + 1) / total_stages * 100
            self.after(0, lambda p=overall: self.progress_bar.config(value=p))
            self.after(0, lambda p=overall: self.progress_percent.config(text=f"{p:.1f}%"))
            return self.process.returncode == 0 and not self.cancelled

        def run_download():
            try:
                stage = 0
                video_cmd = ['yt-dlp', '-N', '8', '-f', video_id, '--remux-video', 'mp4', self.hls_url, '-o', video_file]
                if not run_stage(video_cmd, stage, "Téléchargement video (mp4)..."):
                    raise Exception("Echec téléchargement video")
                stage += 1

                for audio_id, _lang, audio_file in audio_files:
                    audio_cmd = ['yt-dlp', '-N', '8', '-f', audio_id, '--extract-audio', '--audio-format', 'm4a', self.hls_url, '-o', audio_file]
                    if not run_stage(audio_cmd, stage, f"Téléchargement audio {audio_id} (m4a)..."):
                        raise Exception("Echec téléchargement audio")
                    stage += 1

                subtitle_files = []
                if subtitle_langs:
                    sub_langs_str = ",".join(subtitle_langs)
                    subs_cmd = ['yt-dlp', '-N', '8', '--write-subs', '--skip-download', '--sub-format', 'vtt', '--sub-langs', sub_langs_str,
                                self.hls_url, '-o', subtitle_template]
                    if not run_stage(subs_cmd, stage, "Téléchargement sous-titres (vtt)..."):
                        raise Exception("Echec téléchargement sous-titres")
                    import glob
                    subtitle_files = sorted(glob.glob(os.path.join(output_dir, f"{safe_filename}.sub.*.vtt")))
                    stage += 1

                mkv_cmd = ['mkvmerge', '-o', output_mkv, video_file]
                for _audio_id, lang, audio_file in audio_files:
                    lang_code = self.normalize_lang(lang)
                    if lang_code:
                        mkv_cmd.extend(['--language', f"0:{lang_code}"])
                    mkv_cmd.append(audio_file)
                for sub_file in subtitle_files:
                    lang_code = self.normalize_lang(sub_file)
                    if lang_code:
                        mkv_cmd.extend(['--language', f"0:{lang_code}"])
                    mkv_cmd.append(sub_file)

                if not run_simple(mkv_cmd, stage, "Assemblage MKV (mkvmerge)..."):
                    raise Exception("Echec mkvmerge")

                def cleanup_sources():
                    if not self.cleanup_sources_var.get():
                        return
                    files_to_remove = [video_file]
                    files_to_remove += [audio_file for _audio_id, _lang, audio_file in audio_files]
                    files_to_remove += subtitle_files
                    removed = 0
                    for path in files_to_remove:
                        try:
                            if path and os.path.exists(path):
                                os.remove(path)
                                removed += 1
                        except Exception:
                            pass
                    if removed:
                        self.log(f"Sources supprimées: {removed} fichier(s)")

                if self.cancelled:
                    self.download_in_progress = False
                    self.after(0, lambda: self.download_btn.config(state='normal'))
                    return

                self.after(0, lambda: self.progress_bar.config(value=100))
                self.after(0, lambda: self.progress_percent.config(text="100%"))
                self.after(0, lambda: self.progress_status.config(text="✅ Téléchargement terminé !"))
                self.after(0, lambda: self.cancel_button.config(text="Masquer", command=self.hide_progress))
                self.download_in_progress = False
                self.after(0, lambda: self.download_btn.config(state='normal'))
                cleanup_sources()
                self.last_output_path = output_mkv
                self.after(0, lambda: messagebox.showinfo("Succès",
                    f"Assemblage terminé !\n\nFichier: {output_mkv}"))
                self.log("Assemblage MKV termine")

            except FileNotFoundError:
                self.download_in_progress = False
                self.after(0, lambda: self.download_btn.config(state='normal'))
                self.after(0, lambda: self.progress_frame.pack_forget())
                self.after(0, lambda: messagebox.showerror("Erreur",
                    "mkvmerge ou yt-dlp non trouvé!\n\n"
                    "Installation:\n"
                    "sudo apt install mkvtoolnix\n"
                    "pip install yt-dlp"))
                self.log("Erreur: mkvmerge ou yt-dlp non trouve")
            except Exception as e:
                self.download_in_progress = False
                self.after(0, lambda: self.download_btn.config(state='normal'))
                self.after(0, lambda: self.progress_frame.pack_forget())
                self.after(0, lambda: messagebox.showerror("Erreur", f"Erreur: {str(e)}"))
                self.log(f"Erreur: {str(e)}")

        thread = threading.Thread(target=run_download, daemon=True)
        thread.start()
    
    def start_download(self, output_filename, format_selector, extra_args=None):
        """Démarrer le téléchargement et afficher la progression"""
        # Afficher la frame de progression
        self.progress_frame.pack(fill=tk.X, pady=10)
        
        # Désactiver le bouton télécharger
        self.download_btn.config(state='disabled')
        self.download_in_progress = True
        
        # Reset de la progression
        self.progress_bar['value'] = 0
        self.progress_percent.config(text="0%")
        self.progress_status.config(text=f"Fichier: {output_filename}\nInitialisation...")
        
        # Variables pour le processus
        import subprocess
        import threading
        self.process = None
        self.cancelled = False
        
        def cancel_download():
            self.cancelled = True
            if self.process:
                try:
                    self.process.terminate()
                    self.progress_status.config(text="❌ Téléchargement annulé")
                except:
                    pass
            self.cancel_button.config(state='disabled', text="Annulation...")
        
        self.cancel_button.config(command=cancel_download, state='normal')
        
        def run_download():
            try:
                # Commande yt-dlp avec le format selector et le master.m3u8
                cmd = ['yt-dlp', '-N', '8', '--newline', '--progress']
                if extra_args:
                    cmd.extend(extra_args)
                cmd.extend(['-f', format_selector, self.hls_url, '-o', output_filename])
                tool_name = "yt-dlp"
                
                # Debug: afficher la commande
                print(f"Commande yt-dlp: {' '.join(cmd)}")
                self.log(f"Telechargement: {' '.join(cmd)}")
                
                self.process = subprocess.Popen(cmd, 
                                          stdout=subprocess.PIPE, 
                                          stderr=subprocess.STDOUT,
                                          universal_newlines=True,
                                          bufsize=1)
                
                error_output = []
                
                # Parser la sortie pour la progression
                for line in self.process.stdout:
                    if self.cancelled:
                        break
                    
                    line = line.strip()
                    error_output.append(line + "\n")
                    
                    # Parser yt-dlp
                    if '[download]' in line and '%' in line:
                            try:
                                # Extraire le pourcentage
                                percent_match = re.search(r'(\d+\.?\d*)%', line)
                                if percent_match:
                                    percent = float(percent_match.group(1))
                                    self.after(0, lambda p=percent: self.progress_bar.config(value=p))
                                    self.after(0, lambda p=percent: self.progress_percent.config(text=f"{p:.1f}%"))
                                    
                                # Extraire la taille et vitesse
                                size_match = re.search(r'of\s+~?([\d.]+\w+)', line)
                                speed_match = re.search(r'at\s+([\d.]+\w+/s)', line)
                                
                                status_text = "Téléchargement en cours"
                                if speed_match:
                                    status_text += f" - Vitesse: {speed_match.group(1)}"
                                if size_match:
                                    status_text += f" - Taille: {size_match.group(1)}"
                                
                                self.after(0, lambda t=status_text: self.progress_status.config(text=t))
                            except:
                                pass
                
                self.process.wait()
                
                stderr_output = ''.join(error_output[-50:])
                
                if self.cancelled:
                    self.download_in_progress = False
                    self.after(0, lambda: self.download_btn.config(state='normal'))
                    return
                
                if self.process.returncode == 0:
                    self.after(0, lambda: self.progress_bar.config(value=100))
                    self.after(0, lambda: self.progress_percent.config(text="100%"))
                    self.after(0, lambda: self.progress_status.config(text=f"✅ Téléchargement terminé !"))
                    self.after(0, lambda: self.cancel_button.config(text="Masquer", command=self.hide_progress))
                    
                    self.download_in_progress = False
                    self.after(0, lambda: self.download_btn.config(state='normal'))
                    self.last_output_path = output_filename
                    self.after(0, lambda: messagebox.showinfo("Succès", 
                        f"Téléchargement terminé avec {tool_name}!\n\nFichier: {output_filename}"))
                    self.log("Telechargement termine")
                else:
                    if not self.cancelled:
                        error_msg = stderr_output if stderr_output else "Erreur inconnue"
                        self.after(0, lambda: self.progress_status.config(text=f"❌ Erreur lors du téléchargement"))
                        self.after(0, lambda: self.cancel_button.config(text="Masquer", command=self.hide_progress))
                        self.download_in_progress = False
                        self.after(0, lambda: self.download_btn.config(state='normal'))
                        self.after(0, lambda: messagebox.showerror("Erreur de téléchargement", 
                            f"Commande: yt-dlp -f {format_selector} ...\n\n"
                            f"Code erreur: {self.process.returncode}\n\n"
                            f"Message:\n{error_msg[:500]}"))
                        self.log(f"Erreur telechargement: {error_msg[:200]}")
                        
            except FileNotFoundError:
                self.download_in_progress = False
                self.after(0, lambda: self.download_btn.config(state='normal'))
                self.after(0, lambda: self.progress_frame.pack_forget())
                self.after(0, lambda: messagebox.showerror("Erreur", 
                    "yt-dlp non trouvé!\n\n"
                    "Installation:\n"
                    "pip install yt-dlp"))
                self.log("Erreur: yt-dlp non trouve")
            except Exception as e:
                self.download_in_progress = False
                self.after(0, lambda: self.download_btn.config(state='normal'))
                self.after(0, lambda: self.progress_frame.pack_forget())
                self.after(0, lambda: messagebox.showerror("Erreur", f"Erreur: {str(e)}"))
                self.log(f"Erreur: {str(e)}")
        
        # Lancer le téléchargement dans un thread
        thread = threading.Thread(target=run_download, daemon=True)
        thread.start()
    
    def hide_progress(self):
        """Masquer la frame de progression"""
        self.progress_frame.pack_forget()
        self.download_btn.config(state='normal')

class PCloudBrowser:
    def __init__(self, root):
        self.root = root
        self.root.title("PCloud Browser & Streamer")
        self.root.geometry("1200x680")
        
        self.token = None
        self.api_base = "https://eapi.pcloud.com/"  # Serveur européen
        self.video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.mpeg', '.mpg'}
        
        self.create_widgets()
        
    def create_widgets(self):
        # Menu
        menubar = tk.Menu(self.root)
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="A propos", command=self.show_about)
        menubar.add_cascade(label="Aide", menu=help_menu)
        self.root.config(menu=menubar)

        # Notebook principal
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.general_tab = ttk.Frame(self.notebook)
        self.hls_tab = ttk.Frame(self.notebook)
        self.mkv_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.general_tab, text="Général")
        self.notebook.add(self.hls_tab, text="HLS")
        self.notebook.add(self.mkv_tab, text="MKV Merge")

        # Frame pour le token (onglet Général)
        token_frame = ttk.Frame(self.general_tab, padding="10")
        token_frame.pack(fill=tk.X)
        
        ttk.Label(token_frame, text="Token PCloud:").pack(side=tk.LEFT, padx=5)
        self.token_entry = ttk.Entry(token_frame, width=50)
        self.token_entry.insert(0, "Bfjw97Zilu0ZsmOSgH5BilksmNzvjVs7vyVEbpJ7")
        self.token_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        ttk.Button(token_frame, text="Se connecter", command=self.connect).pack(side=tk.LEFT, padx=5)
        ttk.Button(token_frame, text="Rafraîchir", command=self.refresh_tree).pack(side=tk.LEFT, padx=5)
        
        # Frame principal avec splitter (onglet Général)
        main_paned = ttk.PanedWindow(self.general_tab, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Frame gauche - Arborescence
        left_frame = ttk.Frame(main_paned)
        main_paned.add(left_frame, weight=3)
        
        ttk.Label(left_frame, text="Arborescence PCloud:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=5)
        
        # Treeview avec scrollbars
        tree_scroll_y = ttk.Scrollbar(left_frame)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        tree_scroll_x = ttk.Scrollbar(left_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.tree = ttk.Treeview(left_frame, 
                                 yscrollcommand=tree_scroll_y.set,
                                 xscrollcommand=tree_scroll_x.set,
                                 selectmode='browse')
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        # Colonnes
        self.tree['columns'] = ('type', 'size', 'id')
        self.tree.column('#0', width=400, minwidth=200)
        self.tree.column('type', width=100, minwidth=80)
        self.tree.column('size', width=100, minwidth=80)
        self.tree.column('id', width=100, minwidth=80)
        
        self.tree.heading('#0', text='Nom', anchor=tk.W)
        self.tree.heading('type', text='Type', anchor=tk.W)
        self.tree.heading('size', text='Taille', anchor=tk.W)
        self.tree.heading('id', text='ID', anchor=tk.W)
        
        # Events
        self.tree.bind('<<TreeviewOpen>>', self.on_folder_expand)
        self.tree.bind('<Double-Button-1>', self.on_item_double_click)
        self.tree.bind('<Button-3>', self.on_right_click)
        
        # Frame droit - Informations et liens
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=2)
        
        ttk.Label(right_frame, text="Informations & Liens Streaming:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=5)
        
        self.info_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, height=20)
        self.info_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Boutons d'action
        action_frame = ttk.Frame(right_frame)
        action_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(action_frame, text="Copier le lien", command=self.copy_link).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="HLS (m3u8)", command=self.get_hls_link).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="MKV Merge", command=lambda: self.get_hls_link(open_tab="mkv")).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Direct", command=self.get_streaming_link).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Effacer", command=lambda: self.info_text.delete(1.0, tk.END)).pack(side=tk.LEFT, padx=5)
        
        # Status bar
        self.status_var = tk.StringVar(value="Prêt. Veuillez entrer votre token PCloud.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.current_link = None

        # Panneau HLS (onglet HLS)
        self.hls_panel = StreamFormatPanel(self.hls_tab, mode="hls")
        self.hls_panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.mkv_panel = StreamFormatPanel(self.mkv_tab, mode="mkvmerge")
        self.mkv_panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def show_about(self):
        """Afficher la boite A propos"""
        messagebox.showinfo(
            "A propos",
            "PCloud Browser & Streamer\n"
            "Copyright (c) 2026 PetiK\n\n"
            "Application graphique pour naviguer dans PCloud,\n"
            "extraire des liens HLS et telecharger des videos."
        )
        
    def connect(self):
        """Se connecter à PCloud avec le token"""
        token = self.token_entry.get().strip()
        if not token:
            messagebox.showwarning("Token manquant", "Veuillez entrer votre token PCloud")
            return
        
        self.token = token
        self.status_var.set("Connexion en cours...")
        
        try:
            # Test de connexion
            response = requests.get(
                f"{self.api_base}userinfo",
                params={'auth': self.token},
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                email = data.get('email', 'Unknown')
                quota = data.get('quota', 0)
                used = data.get('usedquota', 0)
                
                self.status_var.set(f"Connecté: {email} - Utilisé: {self.format_size(used)}/{self.format_size(quota)}")
                self.load_root_folder()
            else:
                error_msg = data.get('error', 'Erreur inconnue')
                messagebox.showerror("Erreur de connexion", f"Impossible de se connecter: {error_msg}")
                self.status_var.set("Erreur de connexion")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur lors de la connexion: {str(e)}")
            self.status_var.set("Erreur de connexion")
    
    def load_root_folder(self):
        """Charger le dossier racine"""
        self.tree.delete(*self.tree.get_children())
        self.status_var.set("Chargement du dossier racine...")
        
        try:
            response = requests.get(
                f"{self.api_base}listfolder",
                params={'auth': self.token, 'folderid': 0},
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                metadata = data.get('metadata', {})
                contents = metadata.get('contents', [])
                
                for item in contents:
                    self.insert_item('', item)
                
                self.status_var.set(f"Dossier racine chargé - {len(contents)} éléments")
            else:
                error_msg = data.get('error', 'Erreur inconnue')
                messagebox.showerror("Erreur", f"Impossible de charger: {error_msg}")
                self.status_var.set("Erreur de chargement")
        except Exception as e:
            messagebox.showerror("Erreur", f"Erreur: {str(e)}")
            self.status_var.set("Erreur")
    
    def insert_item(self, parent, item):
        """Insérer un élément dans l'arborescence"""
        is_folder = item.get('isfolder', False)
        name = item.get('name', 'Unknown')
        item_id = item.get('folderid' if is_folder else 'fileid', 0)
        size = item.get('size', 0) if not is_folder else 0
        
        item_type = '📁 Dossier' if is_folder else '📄 Fichier'
        
        # Vérifier si c'est une vidéo
        if not is_folder:
            ext = '.' + name.split('.')[-1].lower() if '.' in name else ''
            if ext in self.video_extensions:
                item_type = '🎬 Vidéo'
        
        node = self.tree.insert(
            parent, 'end', 
            text=name,
            values=(item_type, self.format_size(size) if not is_folder else '', item_id),
            tags=('folder' if is_folder else 'file',)
        )
        
        # Stocker les métadonnées complètes
        self.tree.set(node, 'id', item_id)
        
        # Si c'est un dossier, ajouter un placeholder pour permettre l'expansion
        if is_folder:
            self.tree.insert(node, 'end', text='Loading...')
        
        return node
    
    def on_folder_expand(self, event):
        """Charger le contenu d'un dossier lors de son expansion"""
        node = self.tree.focus()
        if not node:
            return
        
        # Vérifier si c'est un dossier et s'il n'a pas déjà été chargé
        children = self.tree.get_children(node)
        if len(children) == 1 and self.tree.item(children[0])['text'] == 'Loading...':
            # Supprimer le placeholder
            self.tree.delete(children[0])
            
            # Charger le contenu
            folder_id = self.tree.set(node, 'id')
            self.load_folder_contents(node, folder_id)
    
    def load_folder_contents(self, parent_node, folder_id):
        """Charger le contenu d'un dossier"""
        self.status_var.set(f"Chargement du dossier ID: {folder_id}...")
        
        try:
            response = requests.get(
                f"{self.api_base}listfolder",
                params={'auth': self.token, 'folderid': folder_id},
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                metadata = data.get('metadata', {})
                contents = metadata.get('contents', [])
                
                for item in contents:
                    self.insert_item(parent_node, item)
                
                self.status_var.set(f"Chargé - {len(contents)} éléments")
            else:
                error_msg = data.get('error', 'Erreur inconnue')
                self.status_var.set(f"Erreur: {error_msg}")
        except Exception as e:
            self.status_var.set(f"Erreur: {str(e)}")
    
    def on_item_double_click(self, event):
        """Gérer le double-clic sur un élément"""
        node = self.tree.focus()
        if not node:
            return
        
        item_type = self.tree.set(node, 'type')
        
        # Si c'est une vidéo, obtenir le lien HLS
        if '🎬' in item_type:
            self.get_hls_link()
    
    def on_right_click(self, event):
        """Gérer le clic droit"""
        # Sélectionner l'élément sous le curseur
        node = self.tree.identify_row(event.y)
        if node:
            self.tree.selection_set(node)
            self.tree.focus(node)
            
            # Créer un menu contextuel
            menu = tk.Menu(self.root, tearoff=0)
            
            item_type = self.tree.set(node, 'type')
            if '🎬' in item_type or '📄' in item_type:
                menu.add_command(label="🎬 Obtenir lien HLS (m3u8)", command=self.get_hls_link)
                menu.add_command(label="🧩 Ouvrir MKV Merge", command=lambda: self.get_hls_link(open_tab="mkv"))
                menu.add_command(label="📺 Obtenir lien streaming direct", command=self.get_streaming_link)
                menu.add_command(label="📥 Obtenir lien téléchargement", command=self.get_download_link)
                menu.add_separator()
            
            menu.add_command(label="Afficher infos", command=self.show_item_info)
            menu.add_command(label="Copier ID", command=self.copy_item_id)
            
            menu.post(event.x_root, event.y_root)
    
    def get_hls_link(self, open_tab="hls"):
        """Obtenir le lien HLS (master.m3u8) pour le streaming adaptatif"""
        node = self.tree.focus()
        if not node:
            messagebox.showinfo("Info", "Veuillez sélectionner un fichier")
            return
        
        file_id = self.tree.set(node, 'id')
        filename = self.tree.item(node)['text']
        
        self.info_text.insert(tk.END, f"\n{'='*60}\n")
        self.info_text.insert(tk.END, f"Fichier: {filename}\n")
        self.info_text.insert(tk.END, f"ID: {file_id}\n")
        self.info_text.insert(tk.END, f"{'='*60}\n")
        self.info_text.insert(tk.END, f"🔍 Récupération des formats HLS...\n")
        self.info_text.see(tk.END)
        
        try:
            # Obtenir le lien HLS avec master.m3u8
            response = requests.get(
                f"{self.api_base}getmediatranscodelink",
                params={
                    'auth': self.token,
                    'fileid': file_id,
                    'transcodeahead': 'true',
                    'mediatype': 'video'
                },
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                variants = data.get('variants', [])
                
                # Chercher le variant HLS avec master.m3u8
                hls_variant = None
                original_variant = None
                
                for variant in variants:
                    if variant.get('transcodetype') == 'hls':
                        hls_variant = variant
                    elif variant.get('isoriginal'):
                        original_variant = variant
                
                # Ouvrir le dialogue de sélection si HLS disponible
                if hls_variant:
                    hosts = hls_variant.get('hosts', [])
                    path = hls_variant.get('path', '')
                    
                    if hosts and path:
                        hls_url = f"https://{hosts[0]}{path}"
                        self.current_link = hls_url
                        
                        self.info_text.insert(tk.END, f"✅ Lien HLS trouvé!\n")
                        self.info_text.insert(tk.END, f"🎬 Ouverture du sélecteur de formats...\n\n")
                        self.info_text.see(tk.END)
                        
                        # Charger le panneau HLS dans l'onglet
                        self.hls_panel.load_hls(hls_url, filename)
                        self.mkv_panel.load_hls(hls_url, filename)
                        if open_tab == "mkv":
                            self.notebook.select(self.mkv_tab)
                        else:
                            self.notebook.select(self.hls_tab)
                        
                        # Aussi afficher les infos de base
                        self.info_text.insert(tk.END, f"📄 Lien master.m3u8:\n{hls_url}\n\n")
                        
                        self.status_var.set(f"Sélecteur de formats ouvert pour: {filename}")
                
                # Afficher aussi le lien original si disponible
                if original_variant:
                    hosts = original_variant.get('hosts', [])
                    path = original_variant.get('path', '')
                    
                    if hosts and path:
                        original_url = f"https://{hosts[0]}{path}"
                        
                        self.info_text.insert(tk.END, f"📄 Lien direct (fichier original):\n")
                        self.info_text.insert(tk.END, f"{original_url}\n\n")
                
                if not hls_variant and not original_variant:
                    self.info_text.insert(tk.END, "❌ Aucun lien disponible\n")
            else:
                error_msg = data.get('error', 'Erreur inconnue')
                self.info_text.insert(tk.END, f"❌ Erreur: {error_msg}\n")
        except Exception as e:
            self.info_text.insert(tk.END, f"❌ Erreur: {str(e)}\n")
        
        self.info_text.see(tk.END)
    
    def get_streaming_link(self):
        """Obtenir le lien de streaming pour un fichier vidéo"""
        node = self.tree.focus()
        if not node:
            messagebox.showinfo("Info", "Veuillez sélectionner un fichier")
            return
        
        file_id = self.tree.set(node, 'id')
        filename = self.tree.item(node)['text']
        
        self.info_text.insert(tk.END, f"\n{'='*60}\n")
        self.info_text.insert(tk.END, f"Fichier: {filename}\n")
        self.info_text.insert(tk.END, f"ID: {file_id}\n")
        self.info_text.insert(tk.END, f"{'='*60}\n")
        
        try:
            # Obtenir le lien de streaming
            response = requests.get(
                f"{self.api_base}getfilelink",
                params={'auth': self.token, 'fileid': file_id},
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                hosts = data.get('hosts', [])
                path = data.get('path', '')
                
                if hosts and path:
                    # Construire l'URL de streaming
                    streaming_url = f"https://{hosts[0]}{path}"
                    self.current_link = streaming_url
                    
                    self.info_text.insert(tk.END, f"\n✅ Lien de streaming:\n")
                    self.info_text.insert(tk.END, f"{streaming_url}\n\n")
                    
                    # Commande de téléchargement avec curl
                    self.info_text.insert(tk.END, f"📥 Commande de téléchargement:\n")
                    safe_filename = filename.replace(' ', '_').replace("'", "")
                    self.info_text.insert(tk.END, f"curl -o '{safe_filename}' '{streaming_url}'\n\n")
                    
                    # Commande avec wget
                    self.info_text.insert(tk.END, f"📥 Alternative avec wget:\n")
                    self.info_text.insert(tk.END, f"wget -O '{safe_filename}' '{streaming_url}'\n\n")
                    
                    self.status_var.set(f"Lien de streaming obtenu pour: {filename}")
                else:
                    self.info_text.insert(tk.END, "❌ Aucun lien disponible\n")
            else:
                error_msg = data.get('error', 'Erreur inconnue')
                self.info_text.insert(tk.END, f"❌ Erreur: {error_msg}\n")
        except Exception as e:
            self.info_text.insert(tk.END, f"❌ Erreur: {str(e)}\n")
        
        self.info_text.see(tk.END)
    
    def get_download_link(self):
        """Obtenir le lien de téléchargement direct"""
        node = self.tree.focus()
        if not node:
            return
        
        file_id = self.tree.set(node, 'id')
        filename = self.tree.item(node)['text']
        
        try:
            response = requests.get(
                f"{self.api_base}getfilelink",
                params={'auth': self.token, 'fileid': file_id, 'forcedownload': 1},
                timeout=DEFAULT_TIMEOUT
            )
            data = response.json()
            
            if data.get('result') == 0:
                hosts = data.get('hosts', [])
                path = data.get('path', '')
                
                if hosts and path:
                    download_url = f"https://{hosts[0]}{path}"
                    self.current_link = download_url
                    
                    self.info_text.insert(tk.END, f"\n📥 Lien de téléchargement:\n")
                    self.info_text.insert(tk.END, f"{download_url}\n\n")
        except Exception as e:
            self.info_text.insert(tk.END, f"❌ Erreur: {str(e)}\n")
        
        self.info_text.see(tk.END)
    
    def show_item_info(self):
        """Afficher les informations détaillées d'un élément"""
        node = self.tree.focus()
        if not node:
            return
        
        item = self.tree.item(node)
        values = self.tree.set(node)
        
        self.info_text.insert(tk.END, f"\n{'='*60}\n")
        self.info_text.insert(tk.END, f"Informations:\n")
        self.info_text.insert(tk.END, f"{'='*60}\n")
        self.info_text.insert(tk.END, f"Nom: {item['text']}\n")
        self.info_text.insert(tk.END, f"Type: {values.get('type', '')}\n")
        self.info_text.insert(tk.END, f"Taille: {values.get('size', '')}\n")
        self.info_text.insert(tk.END, f"ID: {values.get('id', '')}\n")
        self.info_text.insert(tk.END, f"\n")
        
        self.info_text.see(tk.END)
    
    def copy_item_id(self):
        """Copier l'ID de l'élément"""
        node = self.tree.focus()
        if not node:
            return
        
        item_id = self.tree.set(node, 'id')
        self.root.clipboard_clear()
        self.root.clipboard_append(item_id)
        self.status_var.set(f"ID copié: {item_id}")
    
    def copy_link(self):
        """Copier le dernier lien généré"""
        if self.current_link:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.current_link)
            self.status_var.set("Lien copié dans le presse-papier")
        else:
            messagebox.showinfo("Info", "Aucun lien à copier")
    
    def refresh_tree(self):
        """Rafraîchir l'arborescence"""
        if self.token:
            self.load_root_folder()
        else:
            messagebox.showwarning("Token manquant", "Veuillez d'abord vous connecter")
    
    @staticmethod
    def format_size(size):
        """Formater la taille en octets vers une forme lisible"""
        for unit in ['o', 'Ko', 'Mo', 'Go', 'To']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} Po"

def main():
    root = tk.Tk()
    app = PCloudBrowser(root)
    root.mainloop()

if __name__ == "__main__":
    main()
