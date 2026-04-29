import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import threading
import os
import sys
import shutil
import re
 
DEFAULT_FORMAT = 'bestvideo*+bestaudio/best'
DEFAULT_OUTPUT = os.path.join(os.path.expanduser('~'), 'Downloads')
 
BG        = '#f5f5f0'
CARD      = '#ffffff'
BORDER    = '#e0ddd8'
ACCENT    = '#2563eb'
ACCENT_HV = '#1d4ed8'
DANGER    = '#dc2626'
SUCCESS   = '#16a34a'
WARNING   = '#d97706'
TEXT      = '#1a1a1a'
SUBTEXT   = '#6b7280'
ENTRY_BG  = '#fafaf8'
PROG_BG   = '#e5e7eb'
PROG_FG   = '#2563eb'
 
class YtDlpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('yt-dlp ダウンローダー')
        self.root.geometry('660x740')
        self.root.resizable(True, True)
        self.root.configure(bg=BG)
        self.process = None
        self.downloading = False
        self._build_ui()
        self._check_ytdlp()
 
    def _build_ui(self):
        # ヘッダー
        hdr = tk.Frame(self.root, bg=CARD)
        hdr.pack(fill='x')
        tk.Frame(hdr, bg=ACCENT, height=4).pack(fill='x')
        hi = tk.Frame(hdr, bg=CARD)
        hi.pack(fill='x', padx=20, pady=12)
        tk.Label(hi, text='yt-dlp GUI', font=('Yu Gothic UI', 16, 'bold'),
                 bg=CARD, fg=TEXT).pack(side='left')
        self.status_label = tk.Label(hi, text='● 準備完了',
                                     font=('Yu Gothic UI', 9), bg=CARD, fg=SUCCESS)
        self.status_label.pack(side='right')
 
        # スクロールエリア
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill='both', expand=True, padx=16, pady=12)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        vsb = tk.Scrollbar(outer, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        self.sf = tk.Frame(canvas, bg=BG)
        wid = canvas.create_window((0,0), window=self.sf, anchor='nw')
        self.sf.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfig(wid, width=e.width))
        canvas.bind_all('<MouseWheel>', lambda e: canvas.yview_scroll(-1*(e.delta//120), 'units'))
        f = self.sf
 
        # URL
        self._lbl(f, 'URL')
        self.url_var = tk.StringVar()
        ue = tk.Entry(f, textvariable=self.url_var, font=('Consolas', 11),
                      bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT, relief='solid', bd=1)
        ue.pack(fill='x', pady=(2,12), ipady=6)
        ue.bind('<Return>', lambda e: self._start_download())
 
        # 画質設定
        self._lbl(f, '画質・音質設定')
        self.fmt_presets = [
            ('bestvideo*+bestaudio/best',
             '最高画質＋最高音質（おすすめ）',
             '映像・音声それぞれ最高品質を選んで合成。サイト問わず基本はこれ。'),
            ('bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
             '最高画質＋最高音質（MP4限定）',
             'MP4・M4A形式に絞って取得。互換性重視だがサイトによっては画質が落ちる。'),
            ('bestvideo[height<=1080]+bestaudio/best[height<=1080]',
             '1080p以下の最高画質＋最高音質',
             '4K等の超高解像度は除外。ファイルサイズを抑えたいときに。'),
            ('bestaudio/best',
             '音声のみ（最高音質）',
             '映像は不要で音楽・ラジオなどを保存したいとき。'),
        ]
        self.fmt_var = tk.StringVar(value=self.fmt_presets[0][0])
        ff = tk.Frame(f, bg=BG)
        ff.pack(fill='x', pady=(2,12))
        for cv, lb, dc in self.fmt_presets:
            r = tk.Frame(ff, bg=CARD, relief='solid', bd=1)
            r.pack(fill='x', pady=2)
            tk.Radiobutton(r, text=lb, variable=self.fmt_var, value=cv,
                           bg=CARD, fg=TEXT, selectcolor=CARD,
                           activebackground=CARD, activeforeground=ACCENT,
                           font=('Yu Gothic UI', 10, 'bold'),
                           cursor='hand2', anchor='w').pack(fill='x', padx=10, pady=(6,0))
            tk.Label(r, text=dc, bg=CARD, fg=SUBTEXT,
                     font=('Yu Gothic UI', 9), anchor='w', justify='left',
                     wraplength=560).pack(fill='x', padx=26, pady=(0,6))
 
        # 出力形式
        self._lbl(f, '出力形式')
        ef = tk.Frame(f, bg=BG)
        ef.pack(fill='x', pady=(2,12))
        self.ext_var = tk.StringVar(value='mkv')
        for ext in ['mkv', 'mp4', 'webm', 'mp3', 'm4a']:
            tk.Radiobutton(ef, text=ext, variable=self.ext_var, value=ext,
                           bg=BG, fg=TEXT, selectcolor=BG,
                           activebackground=BG, activeforeground=ACCENT,
                           font=('Consolas', 10), cursor='hand2').pack(side='left', padx=(0,12))
 
        # 保存先
        self._lbl(f, '保存先')
        df = tk.Frame(f, bg=BG)
        df.pack(fill='x', pady=(2,16))
        self.dir_var = tk.StringVar(value=DEFAULT_OUTPUT)
        tk.Entry(df, textvariable=self.dir_var, font=('Yu Gothic UI', 10),
                 bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT,
                 relief='solid', bd=1).pack(side='left', fill='x', expand=True, ipady=5)
        tk.Button(df, text='…', command=self._browse_dir,
                  bg=BORDER, fg=TEXT, relief='flat', font=('Yu Gothic UI', 10),
                  cursor='hand2', padx=10).pack(side='left', padx=(6,0))
 
        # ボタン
        self.dl_btn = tk.Button(f, text='⬇  ダウンロード開始',
                                command=self._start_download,
                                bg=ACCENT, fg='white',
                                font=('Yu Gothic UI', 13, 'bold'),
                                relief='flat', cursor='hand2',
                                activebackground=ACCENT_HV, activeforeground='white',
                                pady=10)
        self.dl_btn.pack(fill='x', pady=(0,6))
        self.stop_btn = tk.Button(f, text='■  中止', command=self._stop_download,
                                  bg=BORDER, fg=SUBTEXT, font=('Yu Gothic UI', 10),
                                  relief='flat', cursor='hand2', state='disabled', pady=5)
        self.stop_btn.pack(fill='x', pady=(0,14))
 
        # ===== 進捗カード =====
        pc = tk.Frame(f, bg=CARD, relief='solid', bd=1)
        pc.pack(fill='x', pady=(0,12))
        pi = tk.Frame(pc, bg=CARD)
        pi.pack(fill='x', padx=14, pady=10)
 
        # パーセント＋フェーズ
        pr = tk.Frame(pi, bg=CARD)
        pr.pack(fill='x', pady=(0,8))
        self.pct_label = tk.Label(pr, text='0 %',
                                  font=('Yu Gothic UI', 24, 'bold'), bg=CARD, fg=TEXT)
        self.pct_label.pack(side='left')
        self.phase_label = tk.Label(pr, text='待機中',
                                    font=('Yu Gothic UI', 9), bg=CARD, fg=SUBTEXT)
        self.phase_label.pack(side='left', padx=(12,0), pady=(8,0))
 
        # プログレスバー（Canvas自前）
        self.prog_canvas = tk.Canvas(pi, height=16, bg=PROG_BG,
                                     highlightthickness=0)
        self.prog_canvas.pack(fill='x', pady=(0,8))
        self.prog_bar = self.prog_canvas.create_rectangle(0, 0, 0, 16,
                                                          fill=PROG_FG, width=0)
 
        # 詳細ラベル行
        dr = tk.Frame(pi, bg=CARD)
        dr.pack(fill='x')
        self.size_label  = tk.Label(dr, text='サイズ: —',  font=('Consolas', 9), bg=CARD, fg=SUBTEXT)
        self.speed_label = tk.Label(dr, text='速度: —',    font=('Consolas', 9), bg=CARD, fg=SUBTEXT)
        self.eta_label   = tk.Label(dr, text='残り時間: —', font=('Consolas', 9), bg=CARD, fg=SUBTEXT)
        self.size_label.pack(side='left')
        self.speed_label.pack(side='left', padx=(20,0))
        self.eta_label.pack(side='left', padx=(20,0))
 
        # ログ
        self._lbl(f, 'ログ')
        lf = tk.Frame(f, bg='#1e1e1e', relief='solid', bd=1)
        lf.pack(fill='both', expand=True, pady=(2,4))
        self.log_text = tk.Text(lf, font=('Consolas', 9), bg='#1e1e1e', fg='#d4d4d4',
                                insertbackground='white', relief='flat',
                                bd=6, wrap='word', height=9, state='disabled')
        sb = tk.Scrollbar(lf, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        self.log_text.pack(fill='both', expand=True)
 
    def _lbl(self, p, t):
        tk.Label(p, text=t, font=('Yu Gothic UI', 9, 'bold'),
                 bg=BG, fg=SUBTEXT).pack(anchor='w')
 
    def _browse_dir(self):
        d = filedialog.askdirectory(initialdir=self.dir_var.get())
        if d:
            self.dir_var.set(d)
 
    def _log(self, msg):
        self.log_text.configure(state='normal')
        self.log_text.insert('end', msg + '\n')
        self.log_text.see('end')
        self.log_text.configure(state='disabled')
 
    def _set_status(self, text, color=SUCCESS):
        self.status_label.configure(text=f'● {text}', fg=color)
 
    def _check_ytdlp(self):
        if shutil.which('yt-dlp') is None:
            self._log('⚠ yt-dlp が見つかりません。pip install yt-dlp でインストールしてください。')
            self._set_status('yt-dlp 未検出', DANGER)
        else:
            self._log('✓ yt-dlp を検出しました。URLを入力してダウンロードできます。')
 
    def _update_progress(self, pct, size='', speed='', eta='', phase=''):
        self.pct_label.configure(text=f'{pct:.1f} %')
        if phase:
            self.phase_label.configure(text=phase)
        w = self.prog_canvas.winfo_width()
        if w > 1:
            bar_w = int(w * pct / 100)
            self.prog_canvas.coords(self.prog_bar, 0, 0, bar_w, 16)
        if size:
            self.size_label.configure(text=f'サイズ: {size}')
        if speed:
            self.speed_label.configure(text=f'速度: {speed}')
        if eta:
            self.eta_label.configure(text=f'残り時間: {eta}')
 
    def _reset_progress(self):
        self.pct_label.configure(text='0 %')
        self.phase_label.configure(text='開始中…')
        self.prog_canvas.coords(self.prog_bar, 0, 0, 0, 16)
        self.size_label.configure(text='サイズ: —')
        self.speed_label.configure(text='速度: —')
        self.eta_label.configure(text='残り時間: —')
 
    def _parse_progress(self, line):
        # フル形式: 38.9% of 151.70MiB at 839.52KiB/s ETA 01:53
        m = re.search(
            r'\[download\]\s+([\d.]+)%\s+of\s+([\d.]+\s*\S+)\s+at\s+([\S]+)\s+ETA\s+(\S+)',
            line)
        if m:
            return float(m.group(1)), m.group(2).strip(), m.group(3), m.group(4)
        # パーセントのみ
        m2 = re.search(r'\[download\]\s+([\d.]+)%', line)
        if m2:
            return float(m2.group(1)), '', '', ''
        return None
 
    def _start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning('URL未入力', 'URLを入力してください。')
            return
        if self.downloading:
            return
 
        fmt    = self.fmt_var.get().strip() or DEFAULT_FORMAT
        ext    = self.ext_var.get()
        outdir = self.dir_var.get().strip() or DEFAULT_OUTPUT
        tmpl   = os.path.join(outdir, '%(title)s.%(ext)s')
 
        cmd = [
            'yt-dlp',
            '--add-header', 'Origin:https://www.bilibili.com',
            '--newline',
            '-f', fmt,
            '--merge-output-format', ext,
            '-o', tmpl,
            url
        ]
 
        self._log(f'\n▶ 開始: {url}')
        self.downloading = True
        self.dl_btn.configure(state='disabled', text='ダウンロード中…')
        self.stop_btn.configure(state='normal')
        self._set_status('ダウンロード中', WARNING)
        self._reset_progress()
 
        threading.Thread(target=self._run, args=(cmd,), daemon=True).start()
 
    def _run(self, cmd):
        try:
            self.process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            phase = 'ダウンロード中'
            for line in self.process.stdout:
                line = line.rstrip()
                if not line:
                    continue
 
                # フェーズ判定
                if '[download] Destination:' in line:
                    name = line.split('Destination:')[-1].strip().lower()
                    if any(x in name for x in ['.mp4', '.webm', '.m4v', 'video']):
                        phase = '映像 ダウンロード中'
                    elif any(x in name for x in ['.m4a', '.mp3', '.opus', 'audio']):
                        phase = '音声 ダウンロード中'
                    else:
                        phase = 'ダウンロード中'
                    self.root.after(0, self.phase_label.configure, {'text': phase})
 
                if '[ffmpeg]' in line or 'Merging' in line:
                    phase = 'マージ中（ffmpeg）'
                    self.root.after(0, self._update_progress, 100, '', '', '', phase)
 
                parsed = self._parse_progress(line)
                if parsed:
                    pct, size, speed, eta = parsed
                    self.root.after(0, self._update_progress, pct, size, speed, eta, phase)
                else:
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
        self._update_progress(100, phase='完了 ✓')
        self._log('✓ ダウンロード完了！')
        self._set_status('完了', SUCCESS)
        self._reset_ui()
        messagebox.showinfo('完了', 'ダウンロードが完了しました！')
 
    def _on_error(self, rc):
        self._log(f'✗ エラー (終了コード: {rc})')
        self._set_status('エラー', DANGER)
        self._reset_ui()
 
    def _stop_download(self):
        if self.process:
            self.process.terminate()
            self._log('■ 中止しました。')
        self._set_status('中止', SUBTEXT)
        self._reset_ui()
 
    def _reset_ui(self):
        self.downloading = False
        self.dl_btn.configure(state='normal', text='⬇  ダウンロード開始')
        self.stop_btn.configure(state='disabled')
 
 
if __name__ == '__main__':
    root = tk.Tk()
    app = YtDlpGUI(root)
    root.mainloop()
