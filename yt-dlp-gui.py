import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import threading
import os
import sys
import shutil
 
# ===== 設定 =====
DEFAULT_FORMAT = 'bestvideo*+bestaudio/best'
DEFAULT_OUTPUT = os.path.join(os.path.expanduser('~'), 'Downloads')
 
class YtDlpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('yt-dlp ダウンローダー')
        self.root.geometry('640x720')
        self.root.resizable(True, True)
        self.root.configure(bg='#1a1a2e')
 
        self.process = None
        self.downloading = False
 
        self._build_ui()
        self._check_ytdlp()
 
    def _build_ui(self):
        bg = '#1a1a2e'
        card = '#16213e'
        accent = '#0f3460'
        highlight = '#e94560'
        text = '#eaeaea'
        sub = '#a0a0b0'
        entry_bg = '#0d1b2a'
 
        # タイトル
        title_frame = tk.Frame(self.root, bg=bg)
        title_frame.pack(fill='x', padx=20, pady=(18, 6))
        tk.Label(title_frame, text='▶  yt-dlp GUI', font=('Consolas', 18, 'bold'),
                 bg=bg, fg=highlight).pack(side='left')
        self.status_dot = tk.Label(title_frame, text='●', font=('Consolas', 12),
                                   bg=bg, fg='#44ff88')
        self.status_dot.pack(side='right', padx=4)
        self.status_label = tk.Label(title_frame, text='準備完了', font=('Consolas', 10),
                                     bg=bg, fg=sub)
        self.status_label.pack(side='right')
 
        sep = tk.Frame(self.root, bg=highlight, height=2)
        sep.pack(fill='x', padx=20, pady=(0, 14))
 
        # メインカード
        card_frame = tk.Frame(self.root, bg=card, bd=0, relief='flat')
        card_frame.pack(fill='both', expand=True, padx=20, pady=(0, 10))
 
        inner = tk.Frame(card_frame, bg=card)
        inner.pack(fill='both', expand=True, padx=16, pady=14)
 
        # URL入力
        tk.Label(inner, text='URL', font=('Consolas', 10, 'bold'),
                 bg=card, fg=sub).grid(row=0, column=0, sticky='w', pady=(0, 2))
        self.url_var = tk.StringVar()
        url_entry = tk.Entry(inner, textvariable=self.url_var, font=('Consolas', 11),
                             bg=entry_bg, fg=text, insertbackground=text,
                             relief='flat', bd=6, width=52)
        url_entry.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(0, 12), ipady=5)
        url_entry.bind('<Return>', lambda e: self._start_download())
 
        # フォーマット（日本語説明付き）
        tk.Label(inner, text='画質・音質設定', font=('Consolas', 10, 'bold'),
                 bg=card, fg=sub).grid(row=2, column=0, columnspan=2, sticky='w', pady=(0, 4))
 
        # プリセット定義: (コマンド値, 表示名, 説明)
        self.fmt_presets = [
            (
                'bestvideo*+bestaudio/best',
                '最高画質＋最高音質（おすすめ）',
                '映像・音声それぞれ最高品質を選んで合成。サイト問わず基本はこれ。'
            ),
            (
                'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
                '最高画質＋最高音質（MP4限定）',
                'MP4・M4A形式に絞って取得。互換性重視だがサイトによっては画質が落ちる。'
            ),
            (
                'bestvideo[height<=1080]+bestaudio/best[height<=1080]',
                '1080p以下の最高画質＋最高音質',
                '4K等の超高解像度は除外。ファイルサイズを抑えたいときに。'
            ),
            (
                'bestaudio/best',
                '音声のみ（最高音質）',
                '映像は不要で音楽・ラジオなどを保存したいとき。mp3/m4aに変換可。'
            ),
        ]
 
        self.fmt_var = tk.StringVar(value=self.fmt_presets[0][0])
        self.fmt_frame = tk.Frame(inner, bg=card)
        self.fmt_frame.grid(row=3, column=0, columnspan=2, sticky='ew', pady=(0, 10))
 
        for cmd_val, label, desc in self.fmt_presets:
            row_f = tk.Frame(self.fmt_frame, bg=accent, pady=5, padx=8)
            row_f.pack(fill='x', pady=2)
            tk.Radiobutton(
                row_f, text=label, variable=self.fmt_var, value=cmd_val,
                bg=accent, fg=text, selectcolor='#1a1a2e',
                activebackground=accent, activeforeground=highlight,
                font=('Consolas', 10, 'bold'), cursor='hand2', anchor='w'
            ).pack(fill='x')
            tk.Label(
                row_f, text=desc, bg=accent, fg=sub,
                font=('Consolas', 9), anchor='w', wraplength=520, justify='left'
            ).pack(fill='x', padx=(20, 0))
 
        # 出力形式
        tk.Label(inner, text='出力形式', font=('Consolas', 10, 'bold'),
                 bg=card, fg=sub).grid(row=4, column=0, sticky='w', pady=(0, 2))
        self.ext_var = tk.StringVar(value='mkv')
        ext_frame = tk.Frame(inner, bg=card)
        ext_frame.grid(row=5, column=0, columnspan=2, sticky='w', pady=(0, 12))
        for ext in ['mkv', 'mp4', 'webm', 'mp3', 'm4a']:
            rb = tk.Radiobutton(ext_frame, text=ext, variable=self.ext_var, value=ext,
                                bg=card, fg=text, selectcolor=accent,
                                activebackground=card, activeforeground=highlight,
                                font=('Consolas', 10), cursor='hand2')
            rb.pack(side='left', padx=(0, 12))
 
        # 保存先
        tk.Label(inner, text='保存先', font=('Consolas', 10, 'bold'),
                 bg=card, fg=sub).grid(row=6, column=0, sticky='w', pady=(0, 2))
        dir_frame = tk.Frame(inner, bg=card)
        dir_frame.grid(row=7, column=0, columnspan=2, sticky='ew', pady=(0, 14))
        self.dir_var = tk.StringVar(value=DEFAULT_OUTPUT)
        dir_entry = tk.Entry(dir_frame, textvariable=self.dir_var, font=('Consolas', 10),
                             bg=entry_bg, fg=text, insertbackground=text,
                             relief='flat', bd=6)
        dir_entry.pack(side='left', fill='x', expand=True, ipady=4)
        tk.Button(dir_frame, text='…', command=self._browse_dir,
                  bg=accent, fg=text, relief='flat', font=('Consolas', 10),
                  cursor='hand2', padx=8).pack(side='left', padx=(6, 0))
 
        inner.columnconfigure(0, weight=1)
 
        # ダウンロードボタン
        self.dl_btn = tk.Button(inner, text='⬇  ダウンロード開始',
                                command=self._start_download,
                                bg=highlight, fg='white',
                                font=('Consolas', 13, 'bold'),
                                relief='flat', cursor='hand2',
                                activebackground='#c73652', activeforeground='white',
                                pady=8)
        self.dl_btn.grid(row=8, column=0, columnspan=2, sticky='ew', pady=(0, 8))
 
        self.stop_btn = tk.Button(inner, text='■  中止',
                                  command=self._stop_download,
                                  bg='#333355', fg=sub,
                                  font=('Consolas', 10),
                                  relief='flat', cursor='hand2',
                                  state='disabled', pady=4)
        self.stop_btn.grid(row=9, column=0, columnspan=2, sticky='ew', pady=(0, 10))
 
        # ログ出力
        log_label = tk.Label(card_frame, text='ログ', font=('Consolas', 9),
                             bg=card, fg=sub)
        log_label.pack(anchor='w', padx=16)
 
        log_frame = tk.Frame(card_frame, bg='#0a0f1e')
        log_frame.pack(fill='both', expand=True, padx=16, pady=(0, 14))
 
        self.log_text = tk.Text(log_frame, font=('Consolas', 9), bg='#0a0f1e',
                                fg='#88ffaa', insertbackground='white',
                                relief='flat', bd=4, wrap='word', height=8)
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview, bg=accent)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.log_text.pack(fill='both', expand=True)
 
        # プログレスバー
        style = ttk.Style()
        style.theme_use('default')
        style.configure('Red.Horizontal.TProgressbar',
                        background=highlight, troughcolor='#0d1b2a', thickness=6)
        self.progress = ttk.Progressbar(self.root, mode='indeterminate',
                                         style='Red.Horizontal.TProgressbar')
        self.progress.pack(fill='x', padx=20, pady=(0, 14))
 
    def _style_combobox(self, cb):
        style = ttk.Style()
        style.configure('TCombobox', fieldbackground='#0d1b2a',
                        background='#0d1b2a', foreground='#eaeaea',
                        selectbackground='#0f3460')
 
    def _browse_dir(self):
        d = filedialog.askdirectory(initialdir=self.dir_var.get())
        if d:
            self.dir_var.set(d)
 
    def _log(self, msg, color=None):
        self.log_text.configure(state='normal')
        self.log_text.insert('end', msg + '\n')
        self.log_text.see('end')
        self.log_text.configure(state='disabled')
 
    def _check_ytdlp(self):
        if shutil.which('yt-dlp') is None:
            self._log('⚠ yt-dlp が見つかりません。pip install yt-dlp でインストールしてください。', 'red')
            self.status_dot.configure(fg='#ff4444')
            self.status_label.configure(text='yt-dlp 未検出')
        else:
            self._log('✓ yt-dlp を検出しました。URLを入力してダウンロードできます。')
 
    def _start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning('URL未入力', 'URLを入力してください。')
            return
        if self.downloading:
            return
 
        fmt = self.fmt_var.get().strip() or DEFAULT_FORMAT
        ext = self.ext_var.get()
        outdir = self.dir_var.get().strip() or DEFAULT_OUTPUT
        output_tmpl = os.path.join(outdir, '%(title)s.%(ext)s')
 
        cmd = [
            'yt-dlp',
            '--add-header', 'Origin:https://www.bilibili.com',
            '-f', fmt,
            '--merge-output-format', ext,
            '-o', output_tmpl,
            url
        ]
 
        self._log(f'\n▶ 開始: {url}')
        self._log('$ ' + ' '.join(cmd))
        self.downloading = True
        self.dl_btn.configure(state='disabled', text='ダウンロード中…')
        self.stop_btn.configure(state='normal')
        self.status_dot.configure(fg='#ffcc00')
        self.status_label.configure(text='ダウンロード中')
        self.progress.start(12)
 
        thread = threading.Thread(target=self._run, args=(cmd,), daemon=True)
        thread.start()
 
    def _run(self, cmd):
        try:
            self.process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            for line in self.process.stdout:
                line = line.rstrip()
                if line:
                    self.root.after(0, self._log, line)
            self.process.wait()
            rc = self.process.returncode
            if rc == 0:
                self.root.after(0, self._on_success)
            else:
                self.root.after(0, self._on_error, rc)
        except Exception as e:
            self.root.after(0, self._log, f'エラー: {e}')
            self.root.after(0, self._on_error, -1)
 
    def _on_success(self):
        self._log('✓ ダウンロード完了！')
        self.status_dot.configure(fg='#44ff88')
        self.status_label.configure(text='完了')
        self._reset_ui()
        messagebox.showinfo('完了', 'ダウンロードが完了しました！')
 
    def _on_error(self, rc):
        self._log(f'✗ エラー (終了コード: {rc})')
        self.status_dot.configure(fg='#ff4444')
        self.status_label.configure(text='エラー')
        self._reset_ui()
 
    def _stop_download(self):
        if self.process:
            self.process.terminate()
            self._log('■ 中止しました。')
        self._reset_ui()
        self.status_dot.configure(fg='#a0a0b0')
        self.status_label.configure(text='中止')
 
    def _reset_ui(self):
        self.downloading = False
        self.dl_btn.configure(state='normal', text='⬇  ダウンロード開始')
        self.stop_btn.configure(state='disabled')
        self.progress.stop()
 
 
if __name__ == '__main__':
    root = tk.Tk()
    app = YtDlpGUI(root)
    root.mainloop()
