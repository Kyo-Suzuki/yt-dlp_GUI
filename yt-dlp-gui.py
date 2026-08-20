import sys
import os
import subprocess
import re
import shutil
import time
import json
import uuid
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QRadioButton, QButtonGroup,
    QProgressBar, QTextEdit, QFileDialog, QFrame, QScrollArea, QComboBox,
    QCheckBox
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QSettings
from PySide6.QtGui import QFont, QIcon, QColor, QPalette, QIntValidator
import ctypes
from ctypes import wintypes

# Windows タスクバー進捗用の定数と構造体
TBPF_NOPROGRESS = 0x0
TBPF_INDETERMINATE = 0x1
TBPF_NORMAL = 0x2
TBPF_ERROR = 0x4
TBPF_PAUSED = 0x8

# --- デザイン設定 ---
COLORS = {
    'bg': '#E2E8F0',        # 少し深みのあるグレーに変更
    'card': '#FFFFFF',
    'border': '#CBD5E0',    # ボーダーを少し濃く
    'text': '#1E293B',
    'subtext': '#475569',   # サブテキストを少し濃くして読みやすく
    'primary': '#2563EB',   # 少し濃いめのブルー
    'primary_hover': '#1D4ED8',
    'danger': '#DC2626',
    'success': '#059669',
    'warning': '#D97706',
    'input_bg': '#F1F5F9'
}

STYLE_SHEET = f"""
QMainWindow {{
    background-color: {COLORS['bg']};
}}

QFrame#Card {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
}}

QLabel {{
    color: {COLORS['text']};
    font-family: 'Segoe UI Variable Text', 'Yu Gothic UI';
}}

QLabel#Header {{
    font-size: 24px;
    font-weight: 800;
    color: {COLORS['primary']};
}}

QLabel#SectionTitle {{
    font-size: 12px;
    font-weight: bold;
    color: {COLORS['text']};
    padding-left: 8px;
    border-left: 4px solid {COLORS['primary']};
    margin-top: 4px;
    margin-bottom: 2px;
}}

QLabel#StatusBadge {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 10px;
    font-weight: bold;
}}

QLineEdit {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 8px;
    color: {COLORS['text']};
    font-size: 13px;
}}

QLineEdit:focus {{
    border: 2px solid {COLORS['primary']};
    background-color: {COLORS['card']};
}}

QPushButton#PrimaryButton {{
    background-color: {COLORS['primary']};
    color: white;
    border-radius: 8px;
    font-weight: bold;
    font-size: 14px;
    padding: 12px;
    border: none;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {COLORS['primary_hover']};
}}

QPushButton#PrimaryButton:disabled {{
    background-color: #CBD5E0;
    color: #94A3B8;
}}

QPushButton#SecondaryButton {{
    background-color: {COLORS['card']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#SecondaryButton:hover {{
    background-color: {COLORS['input_bg']};
}}

QPushButton#SecondaryButton:disabled {{
    background-color: #F1F5F9;
    color: #CBD5E0;
    border-color: #E2E8F0;
}}

QPushButton#DangerButton {{
    background-color: {COLORS['card']};
    color: {COLORS['danger']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#DangerButton:hover {{
    background-color: #FEF2F2;
    border-color: {COLORS['danger']};
}}

QPushButton#DangerButton:disabled {{
    background-color: #F1F5F9;
    color: #CBD5E0;
    border-color: #E2E8F0;
}}

QProgressBar {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 5px;
    text-align: center;
    height: 10px;
    color: transparent;
}}

QProgressBar::chunk {{
    background-color: {COLORS['primary']};
    border-radius: 4px;
}}

QTextEdit {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    color: {COLORS['text']};
    font-family: 'Consolas', monospace;
    font-size: 11px;
    padding: 8px;
}}

QComboBox {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 6px 12px;
    color: {COLORS['text']};
    font-size: 13px;
}}

QComboBox:focus {{
    border: 2px solid {COLORS['primary']};
}}

QComboBox::drop-down {{
    border: none;
}}

/* タイル型ラジオボタン */
QRadioButton#SelectTile {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    padding: 6px 14px;
    min-height: 50px;
}}

/* インジケーター（〇）を完全に消し去るための設定 */
QRadioButton#SelectTile::indicator {{
    width: 0px;
    height: 0px;
    border: none;
    background: none;
    position: absolute;
    left: -999px;
}}

QRadioButton#SelectTile:hover {{
    background-color: {COLORS['input_bg']};
    border-color: {COLORS['subtext']};
}}

QRadioButton#SelectTile:checked {{
    background-color: #EFF6FF;
    border: 2px solid {COLORS['primary']};
}}

QLabel#TileTitle {{
    font-weight: 800;
    font-size: 14px;
    color: {COLORS['text']};
    background: transparent;
}}

QLabel#TileDesc {{
    font-size: 10px;
    color: {COLORS['subtext']};
    background: transparent;
    line-height: 1.2;
}}
"""

DEFAULT_FORMAT = 'bestvideo*+bestaudio/best'
DEFAULT_OUTPUT = os.path.join(os.path.expanduser('~'), 'Downloads')

class MetadataWorker(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, bin_path, url, fmt, browser=None):
        super().__init__()
        self.bin_path = bin_path
        self.url = url
        self.fmt = fmt
        self.browser = browser

    def run(self):
        try:
            # JSON 形式で全情報を取得
            cmd = [
                self.bin_path,
                '-j',
                '--no-playlist',
                '--extractor-args', 'youtube:player_client=web_embedded,default',
            ]
            
            if 'bilibili.com' in self.url:
                cmd.extend(['--add-header', 'Origin:https://www.bilibili.com'])
                
            cmd.extend(['-f', self.fmt])
            
            if self.browser:
                cmd.extend(['--cookies-from-browser', self.browser])
            
            cmd.append(self.url)
            
            process = subprocess.run(
                cmd, capture_output=True, text=True, 
                encoding='utf-8',
                errors='ignore',
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            if process.returncode != 0 or not process.stdout.strip():
                err_msg = process.stderr.strip() if process.stderr else "メタデータの取得に失敗しました"
                self.error.emit(f"yt-dlp 解析エラー:\n{err_msg}")
                return

            info = json.loads(process.stdout.strip())
            
            # 必要な情報を直接抽出
            # yt-dlp は -f 指定がある場合、requested_formats に選択されたストリーム情報を入れる
            req_formats = info.get('requested_formats', [])
            
            # 映像・音声情報の取得（DASH形式などの場合は連結された情報がトップレベルにあることもある）
            vcodec = info.get('vcodec') or 'none'
            acodec = info.get('acodec') or 'none'
            resolution = info.get('resolution') or 'audio only'
            fps = info.get('fps')
            
            # ビットレート
            vbr = info.get('vbr') or info.get('tbr')
            abr = info.get('abr')
            
            # サイズ計算の簡素化
            fs = info.get('filesize') or info.get('filesize_approx')
            if not fs and req_formats:
                fs = sum(f.get('filesize') or f.get('filesize_approx') or 0 for f in req_formats)
            
            def format_size(s):
                if not s or s == 0: return "不明"
                for unit in ['B', 'KB', 'MB', 'GB']:
                    if s < 1024: return f"{s:.1f}{unit}"
                    s /= 1024
                return f"{s:.1f}TB"

            size_str = format_size(fs)
            
            # 再生時間を HH:MM:SS 形式に変換
            d = info.get('duration')
            d_str = "不明"
            if d:
                m, s = divmod(int(d), 60)
                h, m = divmod(m, 60)
                d_str = f"{h:02d}:{m:}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"

            # 利用可能な全音声トラックを検出・括弧タグ（言語）とDRCでグループ化
            audio_tracks_map = {}
            formats = info.get('formats', [])
            for f in formats:
                if f.get('acodec') != 'none' and f.get('vcodec') == 'none':
                    lang = f.get('language') or ''
                    note = f.get('format_note') or ''
                    
                    # 1. 括弧付きの言語タグ（例: [en], [ja], [ja-desc]）を抽出
                    lang_match = re.search(r'(\[[^\]]+\])', note)
                    lang_tag = lang_match.group(1) if lang_match else (f"[{lang}]" if lang else "[audio]")
                    
                    # 2. DRC判定
                    has_drc = 'drc' in note.lower()
                    
                    if has_drc:
                        label = f"{lang_tag} DRC"
                    else:
                        label = lang_tag
                    
                    # 3. グループ振り分け
                    if label not in audio_tracks_map:
                        audio_tracks_map[label] = {
                            'label': label,
                            'formats': []
                        }
                    audio_tracks_map[label]['formats'].append(f)

            audio_tracks = []
            for label, data in audio_tracks_map.items():
                audio_tracks.append({
                    'label': label,
                    'formats': data['formats']
                })

            self.finished.emit({
                'title': info.get('title', '不明'),
                'resolution': resolution,
                'ext': info.get('ext', '不明'),
                'vcodec': vcodec,
                'acodec': acodec,
                'abr': abr,
                'has_audio': acodec != 'none' or any(f.get('acodec') != 'none' for f in req_formats),
                'vbr': vbr,
                'fps': fps,
                'duration': d,
                'duration_str': d_str,
                'asr': info.get('asr'),
                'filesize': fs,
                'filesize_str': size_str,
                'audio_tracks': audio_tracks
            })
            
        except Exception as e:
            self.error.emit(f"解析システムエラー: {str(e)}")

class DownloadWorker(QThread):
    progress = Signal(float, str, str, str, str)  # pct, size, speed, eta, phase
    log = Signal(str)
    finished = Signal(int, bool)  # rc, is_duplicate
    total_progress = Signal(float, str) # total_pct, total_phase
    phase_changed = Signal(str)
    video_index_changed = Signal(int, int) # index, total

    def __init__(self, cmd, is_audio_only=False, vbr=None, abr=None, item_index=1, total_items=1):
        super().__init__()
        self.cmd = cmd
        self.is_audio_only = is_audio_only
        self.vbr = vbr
        self.abr = abr
        self.item_index = item_index
        self.total_items = total_items
        self.process = None
        self.is_running = True
        self.is_duplicate = False

    def run(self):
        try:
            self.process = subprocess.Popen(
                self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='cp932' if sys.platform == 'win32' else 'utf-8', 
                errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            # ダウンロード予定のフェーズを管理するキュー
            phase_queue = []
            phase = '準備中'
            playlist_info = None # (current, total)
            last_destination = None # リトライ時の重複カウント防止用
            
            for line in self.process.stdout:
                if not self.is_running:
                    break
                line = line.rstrip()
                if not line:
                    continue

                # ダウンロード形式の解析 (DASH等の複数ストリーム対応)
                if 'Downloading 1 format(s):' in line:
                    fmt_part = line.split(':')[-1].strip()
                    if '+' in fmt_part:
                        # 映像+音声のセット (通常は映像が先)
                        phase_queue = ['映像をダウンロード中', '音声をダウンロード中']
                    elif '--extract-audio' in ' '.join(self.cmd) or '-x' in ' '.join(self.cmd):
                        phase_queue = ['音声をダウンロード中']
                    else:
                        phase_queue = []

                # 重複チェック (スキップ時もキューを消化)
                if 'has already been downloaded' in line:
                    self.is_duplicate = True
                    if phase_queue:
                        phase = phase_queue.pop(0)

                # 動画の順番情報を解析
                if '[download] Downloading' in line:
                    m = re.search(r'(?:video|item)\s+(\d+)\s+of\s+(\d+)', line)
                    if m:
                        curr = int(m.group(1))
                        total = int(m.group(2))
                        self.video_index_changed.emit(curr, total)
                        playlist_info = (curr, total) # プレイリスト情報を更新
                    self.log.emit(line)
                    continue

                # フェーズ判定
                if '[download] Destination:' in line:
                    dest = line.split('Destination:')[-1].strip()
                    # 同じファイル名（リトライ）の場合はフェーズを進めない
                    if dest != last_destination:
                        last_destination = dest
                        if phase_queue:
                            phase = phase_queue.pop(0)
                        else:
                            name = dest.lower()
                            audio_exts = ['.m4a', '.mp3', '.opus', '.flac', '.wav', '.aac', 'audio']
                            video_exts = ['.mp4', '.mkv', '.webm', '.m4v', '.flv', 'video']
                            
                            if (getattr(self, 'is_audio_only', False) or 
                                any(x in name for x in audio_exts)):
                                phase = '音声をダウンロード中'
                            elif any(x in name for x in video_exts):
                                phase = '映像をダウンロード中'
                            else:
                                phase = 'ダウンロード中'
                    self.phase_changed.emit(phase)


                # 全体進捗の計算
                item_pct = self._calculate_total_progress(line, phase)
                if item_pct is not None:
                    # 全本数の中での進捗率に変換
                    # プレイリストの場合はさらにその中で按分する
                    if playlist_info:
                        curr, total = playlist_info
                        # このアイテム(URL)の重みをプレイリスト内で分割
                        sub_pct = ((curr - 1) * 100.0 + item_pct) / total
                        overall_pct = ((self.item_index - 1) * 100.0 + sub_pct) / self.total_items
                        phase_display = f"{phase} ({curr}/{total})"
                    else:
                        overall_pct = ((self.item_index - 1) * 100.0 + item_pct) / self.total_items
                        phase_display = phase
                        
                    self.total_progress.emit(overall_pct, phase_display)

                if '[ffmpeg]' in line or 'Merging' in line:
                    phase = '変換・マージ中 (ffmpeg)'
                    self.progress.emit(100, '', '', '', phase)
                    # マージ開始時 (95%) を全体進捗に反映
                    item_merge_pct = 95.0
                    if playlist_info:
                        curr, total = playlist_info
                        sub_pct = ((curr - 1) * 100.0 + item_merge_pct) / total
                        overall_pct = ((self.item_index - 1) * 100.0 + sub_pct) / self.total_items
                        phase_display = f"{phase} ({curr}/{total})"
                    else:
                        overall_pct = ((self.item_index - 1) * 100.0 + item_merge_pct) / self.total_items
                        phase_display = phase
                    
                    self.total_progress.emit(overall_pct, phase_display)

                parsed = self._parse_progress(line)
                if parsed:
                    pct, size, speed, eta = parsed
                    self.progress.emit(pct, size, speed, eta, phase)
                else:
                    self.log.emit(line)

            if self.process:
                self.process.wait()
                # この動画の完了 (100%) を全体進捗に反映
                overall_pct = (self.item_index * 100.0) / self.total_items
                self.total_progress.emit(overall_pct, '完了' if self.item_index == self.total_items else f'{self.item_index}本目完了')
                self.finished.emit(self.process.returncode, self.is_duplicate)
        except Exception as e:
            self.log.emit(f'エラー: {e}')
            self.finished.emit(-1, False)

    def _calculate_total_progress(self, line, phase):
        # 比率の計算
        v_bitrate = float(self.vbr) if self.vbr and str(self.vbr) != 'NA' else 8000
        a_bitrate = float(self.abr) if self.abr and str(self.abr) != 'NA' else 2000
        
        # マージに5%を割り当てる
        total_weight = v_bitrate + a_bitrate
        v_w = (v_bitrate / total_weight) * 95.0
        a_w = (a_bitrate / total_weight) * 95.0
        m_w = 5.0

        m = re.search(r'\[download\]\s+([\d.]+)%', line)
        if not m:
            return None
        
        current_pct = float(m.group(1))
        
        if phase == '映像をダウンロード中':
            return (current_pct / 100.0) * v_w
        elif phase == '音声をダウンロード中':
            # 映像が既にある（またはダウンロード済み）と仮定して加算
            return v_w + (current_pct / 100.0) * a_w
        elif 'マージ' in phase or '変換' in phase:
            return 95.0 + (current_pct / 100.0) * m_w
            
        return None

    def stop(self):
        self.is_running = False
        if self.process:
            self.process.terminate()

    def _parse_progress(self, line):
        # ~ (概算) や空白に対応した強化版正規表現
        m = re.search(
            r'\[download\]\s+([\d.]+)%\s+of\s+(?:~\s*)?([\d.]+\s*\S+)\s+at\s+([\S]+)\s+ETA\s+(\S+)',
            line)
        if m:
            return float(m.group(1)), m.group(2).strip(), m.group(3), m.group(4)
        m2 = re.search(r'\[download\]\s+([\d.]+)%', line)
        if m2:
            return float(m2.group(1)), '', '', ''
        return None

def resource_path(relative_path):
    """PyInstaller の一時フォルダ（内部リソース）からパスを取得"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def app_path(relative_path):
    """実行ファイル（.exe）と同じ階層の外部ファイルからパスを取得"""
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class YtDlpGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # version.json から情報を読み込み
        try:
            v_path = resource_path('version.json')
            with open(v_path, 'r', encoding='utf-8') as f:
                self.ver_info = json.load(f)
        except:
            self.ver_info = {"version": "0.0.0", "description": "yt-dlp GUI"}

        self.setWindowTitle(f"{self.ver_info['description']} v{self.ver_info['version']}")
        self.setWindowIcon(QIcon(resource_path('icon/icon.ico')))
        self.resize(720, 960)
        self.setStyleSheet(STYLE_SHEET)

        # 画面中央に配置
        self._center_window()

        # config.ini に保存する設定に変更（実行ファイルと同じ階層）
        config_path = app_path('config.ini')
        self.settings = QSettings(config_path, QSettings.IniFormat)
        
        self.start_time = 0
        self.worker = None
        self.meta_worker = None
        self.analysis_queue = []
        self.current_analysis_idx = 0
        self.download_queue = []
        self.current_download_idx = 0
        self.ytdlp_bin = 'yt-dlp' # デフォルト
        self.metadata_cache = {} # URLごとの解析結果を保存
        
        # Windows タスクバー連携の初期化
        self._taskbar_list = None
        if sys.platform == 'win32':
            try:
                self._taskbar_list = ctypes.windll.ole32.CoCreateInstance(
                    ctypes.byref(ctypes.wintypes.GUID.from_string("{56FDF344-FD6D-11d0-958A-006097C9A090}")), # CLSID_TaskbarList
                    None, 1,
                    ctypes.byref(ctypes.wintypes.GUID.from_string("{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}")), # IID_ITaskbarList3
                )
                # 簡易的な実装のため ctypes.pythonapi 等を使わず直接呼び出せるよう初期化
                # (実際には VTable 経由だが、ここではシンプルに保持)
                pass
            except: pass

        self._build_ui()
        self._check_ytdlp()
        self._auto_paste_url()

    def _center_window(self):
        """ウィンドウを画面中央に配置"""
        qr = self.frameGeometry()
        cp = QApplication.primaryScreen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def _auto_paste_url(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text().strip()
        if text.startswith(('http://', 'https://')):
            self.url_input.setPlainText(text)
            self._append_log(f'ℹ クリップボードからURLを自動入力しました: {text}')

    def _build_ui(self):
        # 早期生成（currentIndexChanged 等のシグナル対策）
        self.analyze_btn = QPushButton('動画を分析する')
        self.dl_btn = QPushButton('ダウンロード開始')
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # --- 上部固定エリア ---
        top_container = QWidget()
        top_layout = QVBoxLayout(top_container)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)

        # URL
        url_header = QHBoxLayout()
        url_header.addWidget(self._create_section_title('動画URL (複数入力時は改行区切り)'))
        
        self.status_badge = QLabel('● 準備完了')
        self.status_badge.setObjectName('StatusBadge')
        self.status_badge.setStyleSheet(f"color: {COLORS['success']};")
        url_header.addWidget(self.status_badge, 0, Qt.AlignRight)
        top_layout.addLayout(url_header)
        self.url_input = QTextEdit()
        self.url_input.setPlaceholderText('ここにURLを貼り付け (複数行可)...')
        self.url_input.setFixedHeight(80) # 約3〜4行分の高さ
        self.url_input.setObjectName('UrlInput')
        self.url_input.textChanged.connect(self._reset_confirmation) # 変更でリセット
        top_layout.addWidget(self.url_input)
        
        # --- 追加オプション ---
        options_layout = QHBoxLayout()
        self.single_video_cb = QCheckBox('常にこの動画のみダウンロード (プレイリストを除外)')
        self.single_video_cb.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
        
        self.load_cookies_cb = QCheckBox('FirefoxのCookieを読み込む (要ログイン動画など)')
        self.load_cookies_cb.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
        # 設定から読み込み
        self.load_cookies_cb.setChecked(self.settings.value('load_cookies', False, type=bool))
        self.load_cookies_cb.toggled.connect(lambda checked: self.settings.setValue('load_cookies', checked))
        
        options_layout.addWidget(self.single_video_cb)
        options_layout.addWidget(self.load_cookies_cb)
        options_layout.addStretch()
        top_layout.addLayout(options_layout)

        # --- 速度制限設定 ---
        limit_layout = QHBoxLayout()
        self.limit_cb = QCheckBox('速度制限を有効にする')
        self.limit_cb.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
        
        self.limit_input = QLineEdit()
        self.limit_input.setFixedWidth(80)
        self.limit_input.setValidator(QIntValidator(1, 999999))
        
        limit_unit = QLabel('KB/s')
        limit_unit.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
        
        # 設定から読み込み
        self.limit_cb.setChecked(self.settings.value('use_ratelimit', False, type=bool))
        self.limit_input.setText(self.settings.value('ratelimit_value', ''))
        self.limit_input.setEnabled(self.limit_cb.isChecked())
        
        # シグナル接続
        self.limit_cb.toggled.connect(self.limit_input.setEnabled)
        self.limit_cb.toggled.connect(lambda checked: self.settings.setValue('use_ratelimit', checked))
        self.limit_input.textChanged.connect(lambda text: self.settings.setValue('ratelimit_value', text))
        
        limit_layout.addWidget(self.limit_cb)
        limit_layout.addWidget(self.limit_input)
        limit_layout.addWidget(limit_unit)

        # 音声トラック選択 (速度制限の右に配置)
        self.audio_track_label = QLabel('音声トラック:')
        self.audio_track_label.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px; margin-left: 15px;")
        
        self.audio_track_combo = QComboBox()
        self.audio_track_combo.setMinimumWidth(160)
        self.audio_track_combo.addItem('デフォルト', None)
        self.audio_track_combo.currentIndexChanged.connect(self._reset_confirmation)

        limit_layout.addWidget(self.audio_track_label)
        limit_layout.addWidget(self.audio_track_combo)
        limit_layout.addStretch()
        top_layout.addLayout(limit_layout)

        # 品質設定 (タイル型)
        top_layout.addWidget(self._create_section_title('品質設定'))
        presets_layout = QHBoxLayout()
        presets_layout.setSpacing(10)
        self.fmt_group = QButtonGroup(self)
        self.fmt_group.buttonClicked.connect(self._update_ext_list) 
        self.fmt_group.buttonClicked.connect(self._reset_confirmation) # 変更でリセット
        
        presets = [
            ('bestvideo*+bestaudio/best', '最高画質', '4K/8K対応・最高品質'),
            ('bestvideo[vcodec^=vp9]+bestaudio/best', 'VP9最高画質', '効率的な高品質保存'),
            ('bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]/best[ext=mp4]', 'MP4互換', '汎用的なMP4形式'),       
            ('bestvideo[height<=1080]+bestaudio/best[height<=1080]', 'フルHD', '1080p制限・容量節約'),    
            ('bestaudio/best', '音楽のみ', '高音質で音声抽出')
        ]
        
        for i, (val, label, desc) in enumerate(presets):
            tile = QRadioButton()
            tile.setText("") # 文字を消してインジケーターも消す
            tile.setObjectName('SelectTile')
            tile.setProperty('value', val)
            tile.setCursor(Qt.PointingHandCursor)
            
            t_layout = QVBoxLayout(tile)
            t_layout.setContentsMargins(12, 8, 12, 8)
            t_layout.setSpacing(1)
            
            t_title = QLabel(label)
            t_title.setObjectName('TileTitle')
            t_title.setAttribute(Qt.WA_TransparentForMouseEvents)
            
            t_desc = QLabel(desc)
            t_desc.setObjectName('TileDesc')
            t_desc.setWordWrap(True)
            t_desc.setAttribute(Qt.WA_TransparentForMouseEvents)
            
            t_layout.addWidget(t_title)
            t_layout.addWidget(t_desc)
            
            if i == 0: tile.setChecked(True)
            self.fmt_group.addButton(tile)
            presets_layout.addWidget(tile, 1)
            
        top_layout.addLayout(presets_layout)

        # フォーマット & 保存先
        f_s_layout = QHBoxLayout()
        f_s_layout.setSpacing(15)
        
        # フォーマット
        f_v = QVBoxLayout()
        f_v.addWidget(self._create_section_title('出力形式'))
        self.ext_combo = QComboBox()
        self.ext_combo.setFixedWidth(100)
        self.ext_combo.currentIndexChanged.connect(self._reset_confirmation) # 変更でリセット
        f_v.addWidget(self.ext_combo)
        self._update_ext_list() # 初回の形式リスト設定
        f_s_layout.addLayout(f_v)
        
        # 保存先
        s_v = QVBoxLayout()
        s_v.addWidget(self._create_section_title('保存先フォルダ'))
        path_layout = QHBoxLayout()
        saved_path = self.settings.value('download_path', os.path.join(os.path.expanduser('~'), 'Downloads'))
        self.path_input = QLineEdit(saved_path)
        self.path_input.setReadOnly(True)
        
        browse_btn = QPushButton('選択')
        browse_btn.setObjectName('SecondaryButton')
        browse_btn.clicked.connect(self._browse_dir)
        
        open_btn = QPushButton('開く')
        open_btn.setObjectName('SecondaryButton')
        open_btn.clicked.connect(self._open_dir)
        
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(browse_btn)
        path_layout.addWidget(open_btn)
        s_v.addLayout(path_layout)
        f_s_layout.addLayout(s_v, 1)
        top_layout.addLayout(f_s_layout) # 保存先エリアを復活
        
        # アクションボタンの設定
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        self.analyze_btn.setObjectName('SecondaryButton')
        self.analyze_btn.setCursor(Qt.PointingHandCursor)
        self.analyze_btn.clicked.connect(self._start_analyze)
        
        self.dl_btn.setObjectName('PrimaryButton')
        self.dl_btn.setCursor(Qt.PointingHandCursor)
        self.dl_btn.clicked.connect(self._start_download)
        
        # ダウンロードを左、分析を右に入れ替え
        btn_layout.addWidget(self.dl_btn, 2)
        btn_layout.addWidget(self.analyze_btn, 1)
        top_layout.addLayout(btn_layout)

        # 進捗
        self.prog_card = self._create_card()
        prog_layout = QVBoxLayout(self.prog_card)
        prog_layout.setContentsMargins(15, 12, 15, 12)
        prog_layout.setSpacing(8)
        
        prog_header = QHBoxLayout()
        self.pct_label = QLabel('0%')
        self.pct_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.phase_label = QLabel('待機中')
        self.phase_label.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 12px;")
        prog_header.addWidget(self.pct_label)
        prog_header.addStretch()
        prog_header.addWidget(self.phase_label, 0, Qt.AlignBottom)
        prog_layout.addLayout(prog_header)
        
        self.prog_bar = QProgressBar()
        prog_layout.addWidget(self.prog_bar)
        
        info_layout = QHBoxLayout()
        self.size_label = QLabel('サイズ: -')
        self.speed_label = QLabel('速度: -')
        self.eta_label = QLabel('残り: -')
        for l in [self.size_label, self.speed_label, self.eta_label]:
            l.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
            info_layout.addWidget(l)
        prog_layout.addLayout(info_layout)
        
        # --- 全体進捗 ---
        total_header = QHBoxLayout()
        self.total_pct_label = QLabel('0%')
        self.total_pct_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #2563EB;")
        self.total_phase_label = QLabel('待機中')
        self.total_phase_label.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 11px;")
        
        total_header.addWidget(self.total_pct_label)
        total_header.addStretch()
        total_header.addWidget(self.total_phase_label)
        prog_layout.addLayout(total_header)

        self.total_prog_bar = QProgressBar()
        self.total_prog_bar.setFixedHeight(6) # 少し細めに
        self.total_prog_bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {COLORS['success']}; }}")
        prog_layout.addWidget(self.total_prog_bar)

        top_layout.addWidget(self.prog_card)

        # 中止ボタン (アクションボタンの下に配置)
        self.stop_btn = QPushButton('ダウンロードを中止')
        self.stop_btn.setObjectName('DangerButton')
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_download)
        top_layout.addWidget(self.stop_btn)

        main_layout.addWidget(top_container)

        # --- 伸縮エリア (ログ) ---
        main_layout.addWidget(self._create_section_title('詳細ログ'))
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        main_layout.addWidget(self.log_output, 1) # stretch=1

    def _create_card(self):
        card = QFrame()
        card.setObjectName('Card')
        return card

    def _create_section_title(self, text):
        lbl = QLabel(text)
        lbl.setObjectName('SectionTitle')
        return lbl

    def _update_ext_list(self):
        """画質設定に基づいて出力形式のリストを更新する"""
        selected_fmt = self.fmt_group.checkedButton().property('value')
        
        self.ext_combo.clear()
        if 'bestaudio' in selected_fmt and 'bestvideo' not in selected_fmt:
            # 音声のみの設定
            formats = ['ソース形式', 'mp3', 'm4a', 'wav', 'flac', 'opus']
            self.ext_combo.addItems(formats)
        elif '[ext=mp4]' in selected_fmt:
            # MP4互換設定
            formats = ['mp4']
            self.ext_combo.addItems(formats)
        else:
            # 通常の動画設定
            formats = ['ソース形式', 'mp4', 'mkv', 'webm']
            self.ext_combo.addItems(formats)
        
        # 常に一番上（通常はソース形式）を選択
        self.ext_combo.setCurrentIndex(0)

    def _browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, '保存先を選択', self.path_input.text())
        if d:
            self.path_input.setText(d)
            self.settings.setValue('download_path', d)

    def _open_dir(self):
        """保存先フォルダをエクスプローラーで開く"""
        path = self.path_input.text()
        if os.path.exists(path):
            os.startfile(path)
        else:
            self._append_log(f'⚠ フォルダが見つかりません: {path}')

    def _check_ytdlp(self):
        # 実行ファイルと同じ階層にあるか、またはPATHが通っているかを確認
        local_bin = app_path('yt-dlp.exe')
        if os.path.exists(local_bin):
            self.ytdlp_bin = local_bin
        elif shutil.which('yt-dlp'):
            self.ytdlp_bin = 'yt-dlp'
        else:
            self._append_log('✗ yt-dlp が見つかりません。アプリと同じフォルダに yt-dlp.exe を配置してください。')
            self._set_status('エラー', COLORS['danger'])
            return
            
        self._append_log(f'ℹ 使用バイナリ: {self.ytdlp_bin}')
        
        # バージョン情報の取得
        try:
            res = subprocess.run(
                [self.ytdlp_bin, '--version'], 
                capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            v_str = res.stdout.strip()
            self._append_log(f'ℹ yt-dlp バージョン: {v_str}')
        except Exception as e:
            self._append_log(f'⚠ バージョン取得失敗: {e}')

    def _set_status(self, text, color):
        self.status_badge.setText(f'● {text}')
        self.status_badge.setStyleSheet(f"color: {color};")

    def _append_log(self, msg):
        self.log_output.append(msg)
        self.log_output.verticalScrollBar().setValue(self.log_output.verticalScrollBar().maximum())

    def _reset_confirmation(self):
        """設定変更時のUIリセット（必要に応じて）"""
        self.dl_btn.setText('ダウンロード開始')
        self.dl_btn.setStyleSheet("")
        self._set_status('準備完了', COLORS['success'])

    def _start_analyze(self):
        """入力されたすべてのURLを順番に解析する"""
        urls = [u.strip() for u in self.url_input.toPlainText().splitlines() if u.strip()]
        if not urls:
            self._append_log('⚠ URLを入力してください。')
            return
            
        self.analysis_queue = urls
        self.current_analysis_idx = 0
        
        self.analyze_btn.setEnabled(False)
        self.dl_btn.setEnabled(False)
        self._process_analysis_queue()

    def _process_analysis_queue(self):
        """解析キューを一つずつ処理"""
        if self.current_analysis_idx >= len(self.analysis_queue):
            self._append_log("\n✅ すべての解析が完了しました。")
            self.analyze_btn.setEnabled(True)
            self.analyze_btn.setText("動画を分析する")
            self.dl_btn.setEnabled(True)
            self.stop_btn.setEnabled(False) # 中止ボタンを無効化
            self._set_status('準備完了', COLORS['success'])
            return

        url = self.analysis_queue[self.current_analysis_idx]
        fmt_btn = self.fmt_group.checkedButton()
        fmt_val = fmt_btn.property('value')
        
        prefix = f"[{self.current_analysis_idx + 1}/{len(self.analysis_queue)}] "
        self._append_log(f"\n--- {prefix}動画を分析中... ---")
        self.analyze_btn.setText(f"分析中 {self.current_analysis_idx + 1}/{len(self.analysis_queue)}")
        self.stop_btn.setEnabled(True) # 解析中も中止できるようにする
        self._set_status(f'分析中 {self.current_analysis_idx + 1}/{len(self.analysis_queue)}', COLORS['warning'])

        browser = 'firefox' if self.load_cookies_cb.isChecked() else None
        self.meta_worker = MetadataWorker(self.ytdlp_bin, url, fmt_val, browser=browser)
        # 解析完了時の接続を少し変更（引数を渡すため）
        self.meta_worker.finished.connect(lambda data: self._on_metadata_fetched_batch(data))
        self.meta_worker.error.connect(self._on_metadata_error_batch)
        self.meta_worker.start()

    def _on_metadata_fetched_batch(self, data):
        url = self.analysis_queue[self.current_analysis_idx]
        self.metadata_cache[url] = data # キャッシュに保存
        
        self._append_log(f"✓ 解析完了")
        self._append_log(f"タイトル: {data['title']}")
        self._append_log(f"再生時間: {data.get('duration_str', '不明')}")
        
        # 映像情報
        vcodec = data.get('vcodec', 'none')
        res_val = data.get('resolution', '不明')
        vbr = data.get('vbr')
        fps = data.get('fps')
        v_info = "なし"
        if vcodec != 'none':
            fps_str = f" ({fps}fps)" if (fps and fps != 'NA') else ""
            vbr_str = f" / {vbr}kbps" if (vbr and vbr != 'NA') else ""
            v_info = f"{res_val}{fps_str}{vbr_str} [{vcodec}]"
        self._append_log(f"映像:{v_info}")
        
        # 音声情報
        abr = data.get('abr')
        asr = data.get('asr')
        acodec = data.get('acodec', 'none')
        a_info = "なし"
        
        parts = []
        if asr: parts.append(f"{int(asr):,}Hz")
        if abr: parts.append(f"{abr}kbps")
        
        if parts:
            a_info = "/".join(parts)
            if acodec and acodec not in ('none', 'NA', 'unknown'):
                a_info += f"[{acodec}]"
        elif acodec and acodec not in ('none', 'NA', 'unknown'):
            a_info = f"[{acodec}] (ビットレート情報なし)"
        self._append_log(f"音声:{a_info}")

        # 音声トラック一覧の反映とログ出力
        tracks = data.get('audio_tracks', [])
        self.audio_track_combo.clear()
        self.audio_track_combo.addItem('デフォルト', None)
        if tracks:
            for trk in tracks:
                self.audio_track_combo.addItem(trk['label'], trk)
            self._append_log(f"検出音声トラック: {len(tracks)}件")
        
        # 合計情報
        total_bitrate = 0
        if vbr and vbr != 'NA': total_bitrate += float(vbr)
        if abr and abr != 'NA': total_bitrate += float(abr)
        
        bitrate_display = f"{total_bitrate:.0f}kbps" if total_bitrate > 0 else "不明"
        self._append_log(f"合計:{bitrate_display} ({data.get('filesize_str', '不明')})")
        self._append_log(f"ソース形式: {data.get('ext', '不明')}")
        self._append_log("-" * 30)
        
        # 次の解析へ
        self.current_analysis_idx += 1
        self._process_analysis_queue()

    def _on_metadata_error_batch(self, err):
        self._append_log(f"⚠ {err}")
        # エラーでも次へ
        self.current_analysis_idx += 1
        self._process_analysis_queue()

    def _start_download(self):
        """全URLをキューに登録してダウンロード開始"""
        urls = [u.strip() for u in self.url_input.toPlainText().splitlines() if u.strip()]
        if not urls:
            self._append_log('⚠ URLを入力してください。')
            return
        
        self.download_queue = urls
        self.current_download_idx = 0
        
        # プレイリストURLが含まれているかチェック
        has_playlist = any('list=' in u for u in urls)
        self.download_playlist_mode = 'playlist' # デフォルト
        
        # チェックボックスがONなら強制的に単体モード
        if self.single_video_cb.isChecked():
            self.download_playlist_mode = 'single'
        elif has_playlist:
            from PySide6.QtWidgets import QMessageBox
            msg = QMessageBox(self)
            msg.setWindowTitle("プレイリスト検知")
            msg.setText("プレイリストのURLが含まれています。")
            msg.setInformativeText("プレイリスト全体をダウンロードしますか？\nそれともこの動画単体のみをダウンロードしますか？")
            
            btn_playlist = msg.addButton("プレイリストとしてダウンロード", QMessageBox.AcceptRole)
            btn_single = msg.addButton("この動画のみダウンロード", QMessageBox.ActionRole)
            btn_cancel = msg.addButton("キャンセル", QMessageBox.RejectRole)
            
            msg.setDefaultButton(btn_playlist)
            msg.exec()
            
            if msg.clickedButton() == btn_cancel:
                return
            if msg.clickedButton() == btn_single:
                self.download_playlist_mode = 'single'
        
        self._append_log(f'\n▶ ダウンロードを開始します (全{len(urls)}件)')
        self._execute_actual_download()

    def _execute_actual_download(self):
        """キュー内の現在のインデックスの動画をダウンロード実行"""
        if self.current_download_idx >= len(self.download_queue):
            self._append_log('\n✅ すべてのダウンロードが完了しました。')
            self._set_status('すべて完了', COLORS['success'])
            self.analyze_btn.setEnabled(True)
            self.dl_btn.setEnabled(True)
            self.dl_btn.setText('ダウンロード開始')
            self.stop_btn.setEnabled(False) # 中止ボタンを無効化
            self._set_taskbar_progress(0, 0, TBPF_NOPROGRESS) # タスクバー進捗を消去
            return

        url = self.download_queue[self.current_download_idx]
        fmt_btn = self.fmt_group.checkedButton()
        fmt_val = fmt_btn.property('value')
        ext = self.ext_combo.currentText()
        outdir = self.path_input.text().strip()

        # UI状態更新
        self.prog_bar.setValue(0)
        self.pct_label.setText('0%')
        if self.current_download_idx == 0:
            self.total_prog_bar.setValue(0)
            self.total_pct_label.setText('0%')
            self.total_phase_label.setText('準備中')
        
        # 本数表示の更新
        self.current_video_idx = self.current_download_idx + 1
        self.total_videos = len(self.download_queue)
        prefix = f"[{self.current_video_idx}/{self.total_videos}] "
        
        # メタデータ取得 (ビットレート比率用)
        m_data = self.metadata_cache.get(url, {})
        vbr = m_data.get('vbr')
        abr = m_data.get('abr')

        # 実行コマンド構築
        tmpl = os.path.join(outdir, '%(title)s.%(ext)s')
        # 選択された音声トラックの適用
        selected_track_data = self.audio_track_combo.currentData()
        actual_fmt = fmt_val
        if selected_track_data and isinstance(selected_track_data, dict):
            # ユーザーが選択したトラックのラベル（例: "[en]" や "[ja] DRC" など）
            selected_label = selected_track_data.get('label')
            # 現在の動画のメタデータキャッシュから、同じラベルの音声トラック情報を探す
            current_tracks = m_data.get('audio_tracks', [])
            matched_track = next((t for t in current_tracks if t.get('label') == selected_label), None)
            
            # 合致するトラック情報がない場合は、候補なしとしてスキップ処理へ
            candidates = matched_track.get('formats', []) if matched_track else []
            
            if not candidates:
                self._append_log(f'❌ [エラー] 指定された音声トラックの候補が見つかりません。この動画をスキップして次へ進みます。')
                self.current_download_idx += 1
                self._execute_actual_download()
                return

            # 1. 出力設定/コーデック一致
            if ext != 'ソース形式':
                if 'm4a' in ext.lower() or 'mp4' in ext.lower():
                    candidates = [f for f in candidates if f.get('ext') == 'm4a' or 'mp4a' in str(f.get('acodec', ''))]
                elif 'webm' in ext.lower() or 'mkv' in ext.lower() or 'opus' in ext.lower():
                    candidates = [f for f in candidates if f.get('ext') == 'webm' or 'opus' in str(f.get('acodec', ''))]
            else:
                # 「ソース形式」の場合はYouTubeのネイティブソースである webm / opus を優先
                candidates = [f for f in candidates if f.get('ext') == 'webm' or 'opus' in str(f.get('acodec', ''))]
            
            if not candidates:
                self._append_log(f'❌ [エラー] 指定された音声コーデック条件に一致するトラックが見つかりません。この動画をスキップして次へ進みます。')
                self.current_download_idx += 1
                self._execute_actual_download()
                return

            # 2. 最高ビットレート選択
            best_audio = max(candidates, key=lambda x: x.get('tbr') or 0, default=None)
            if not best_audio:
                self._append_log(f'❌ [エラー] 有効な音声フォーマットIDを特定できませんでした。この動画をスキップして次へ進みます。')
                self.current_download_idx += 1
                self._execute_actual_download()
                return

            selected_audio_fid = best_audio.get('format_id')
            if selected_audio_fid:
                is_audio_only_preset = 'bestaudio' in fmt_val and 'bestvideo' not in fmt_val
                if is_audio_only_preset:
                    actual_fmt = str(selected_audio_fid)
                else:
                    import re
                    base_fmt = fmt_val
                    if 'bestaudio' in base_fmt:
                        base_fmt = re.sub(r'bestaudio(?:/[^+\s]*)?', str(selected_audio_fid), base_fmt)
                    else:
                        base_fmt = f"{base_fmt}+{selected_audio_fid}"
                    actual_fmt = base_fmt

        cmd = [
            self.ytdlp_bin,
            '--add-header', 'Origin:https://www.bilibili.com',
            '--extractor-args', 'youtube:player_client=web_embedded,default',
            '--newline',
            '--no-mtime',
            '-f', actual_fmt,
            '-o', tmpl,
        ]
        
        if self.load_cookies_cb.isChecked():
            cmd.extend(['--cookies-from-browser', 'firefox'])
            
        # 速度制限の適用
        if self.limit_cb.isChecked() and self.limit_input.text().strip():
            limit_val = self.limit_input.text().strip()
            if limit_val.isdigit() and int(limit_val) > 0:
                cmd.extend(['--limit-rate', f'{limit_val}K'])
                self._append_log(f'ℹ 速度制限を適用中: {limit_val} KB/s')

        cmd.append(url)
        
        if getattr(self, 'download_playlist_mode', 'playlist') == 'single':
            cmd.insert(1, '--no-playlist')
        
        is_audio_only = False
        if 'bestaudio' in fmt_val and 'bestvideo' not in fmt_val:
            is_audio_only = True
            if ext != 'ソース形式':
                cmd.extend(['--extract-audio', '--audio-format', ext])
            else:
                cmd.append('--extract-audio')
        else:
            if ext != 'ソース形式':
                cmd.extend(['--merge-output-format', ext])

        self._append_log(f'\n▶ {prefix}ダウンロード実行中...')
        self.dl_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)
        self.dl_btn.setText('実行中...')
        self.stop_btn.setEnabled(True)
        self._set_status(f'{prefix}ダウンロード中', COLORS['warning'])
        
        self.start_time = time.time()
        self.worker = DownloadWorker(
            cmd, is_audio_only=is_audio_only, vbr=vbr, abr=abr,
            item_index=self.current_video_idx, total_items=self.total_videos
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.total_progress.connect(self._on_total_progress)
        self.worker.log.connect(self._append_log)
        self.worker.phase_changed.connect(lambda p: self.phase_label.setText(p))
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _on_video_index_changed(self, idx, total):
        self.current_video_idx = idx
        self.total_videos = total
        prefix = f"[{idx}/{total}] "
        self._set_status(f'{prefix}ダウンロード中', COLORS['warning'])

    def _on_metadata_fetched(self, data, url, fmt_label, ext, outdir):
        self._append_log(f"✓ 解析完了")
        self._append_log(f"タイトル: {data['title']}")
        
        vcodec = data.get('vcodec', 'none')
        res_val = data.get('resolution', '不明')
        abr = data.get('abr')
        vbr = data.get('vbr')
        fps = data.get('fps')
        fs = data.get('filesize')
        fsa = data.get('filesize_approx')
        
        # サイズの計算 (filesize がなければ filesize_approx を使用)
        size_val = fs if (fs and fs != 'NA') else fsa
        size_str = "不明"
        if size_val and size_val != 'NA':
            try:
                s = float(size_val)
                if s > 1024**3: size_str = f"{s/1024**3:.2f} GB"
                elif s > 1024**2: size_str = f"{s/1024**2:.1f} MB"
                else: size_str = f"{s/1024:.0f} KB"
            except: pass

        # 画質の判定
        if vcodec == 'none' or res_val == 'audio only':
            video_info = "なし (音声のみ)"
            status_text = "音声のみ"
        else:
            fps_str = f" ({fps}fps)" if (fps and fps != 'NA') else ""
            vbr_str = f" / vbr: {vbr}kbps" if (vbr and vbr != 'NA') else ""
            video_info = f"{res_val}{fps_str}{vbr_str}"
            status_text = res_val
            
        # 音質の判定
        acodec_val = data.get('acodec', 'none')
        has_audio = data.get('has_audio', False)
        audio_info = "なし"
        if abr and abr != 'NA':
            audio_info = f"{abr}kbps"
            if acodec_val and acodec_val not in ('none', 'NA', 'unknown'):
                audio_info += f" ({acodec_val})"
        elif acodec_val and acodec_val not in ('none', 'NA', 'unknown'):
            audio_info = f"{acodec_val} (ビットレート情報なし)"
        elif has_audio:
            audio_info = "音声あり (詳細不明)"
        
        self._append_log(f"画質: {video_info}")
        self._append_log(f"音質: {audio_info}")
        self._append_log(f"予測サイズ: {size_str}")
        self._append_log(f"ソース形式: {data['ext']}")
        self._append_log(f"設定プリセット: {fmt_label} (出力:{ext})")
        self._append_log(f"保存先: {outdir}")
        self._append_log(f"--------------------------")
        self._append_log(f"準備完了。もう一度ボタンを押すとダウンロードを開始します。")
        
        self.pct_label.setText("0%")
        self.pct_label.setStyleSheet("font-size: 28px; font-weight: bold;")
        
        # 画面中央の進捗エリアの表示
        display_status = f"{abr}kbps" if (vcodec == 'none' or res_val == 'audio only') else res_val
        self.phase_label.setText(f"{display_status} 準備完了")
        
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("動画を分析する")
        self._set_status('確認完了', COLORS['success'])

    def _on_metadata_error(self, err):
        self._append_log(f"⚠ 解析エラー: {err}")
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("動画を分析する")
        self._set_status('解析失敗', COLORS['warning'])

    def _stop_download(self):
        self.stop_btn.setEnabled(False) # 二重押し防止と無効化
        
        if self.worker:
            self.worker.stop()
        
        if self.meta_worker:
            # MetadataWorker に stop メソッドがない場合は、terminate 等で対応（QThread）
            self.meta_worker.terminate()
            self.meta_worker.wait()
            self.meta_worker = None
            
        self._append_log('■ ユーザーにより中止されました。')
        self._set_status('中止', COLORS['subtext'])
        self._set_taskbar_progress(0, 0, TBPF_NOPROGRESS) # タスクバー進捗を消去
        
        # ボタン状態の復帰
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("動画を分析する")
        self.dl_btn.setEnabled(True)
        self.dl_btn.setText("ダウンロード開始")

    @Slot(float, str, str, str, str)
    def _on_progress(self, pct, size, speed, eta, phase):
        # MiB -> MB などの単位変換 (文字列置換で簡易対応)
        def fix_unit(t):
            return t.replace('MiB', 'MB').replace('KiB', 'KB').replace('GiB', 'GB')

        self.prog_bar.setValue(int(pct))
        self.pct_label.setText(f'{pct:.1f}%')
        self.pct_label.setStyleSheet("font-size: 28px; font-weight: bold;") # フォントサイズを戻す
        
        self.phase_label.setText(phase)
        if size: self.size_label.setText(f'サイズ: {fix_unit(size)}')
        if speed: self.speed_label.setText(f'速度: {fix_unit(speed)}')
        if eta: self.eta_label.setText(f'残り: {eta}')

    @Slot(float, str)
    def _on_total_progress(self, pct, phase):
        self.total_prog_bar.setValue(int(pct))
        self.total_pct_label.setText(f'{pct:.1f}%')
        
        # タスクバー進捗の更新
        self._set_taskbar_progress(int(pct), 100)
        
        prefix = ""
        if hasattr(self, 'current_video_idx') and hasattr(self, 'total_videos'):
            url_part = f"[{self.current_video_idx}/{self.total_videos}]"
            
            # プレイリスト情報 (x/y) が phase に含まれていれば抽出して付加
            import re
            pm = re.search(r'\((\d+/\d+)\)', phase)
            if pm:
                prefix = f"(プレイリスト:{pm.group(1)}) {url_part}"
            else:
                prefix = url_part
        
        # 完了時以外は本数のみ表示
        text = prefix
        if phase == '完了':
            text = f"{prefix} 完了"
            
        self.total_phase_label.setText(text)

    def _set_taskbar_progress(self, value, total, state=TBPF_NORMAL):
        """Windowsタスクバーの進捗表示を更新"""
        if sys.platform != 'win32': return
        try:
            hwnd = int(self.winId())
            from ctypes import POINTER, c_void_p, HRESULT, WINFUNCTYPE
            from ctypes.wintypes import HWND, UINT
            import ctypes
            
            # 初期化がまだなら ITaskbarList3 インスタンスを生成
            if getattr(self, '_tbl_ptr', None) is None:
                ctypes.windll.ole32.CoInitialize(None)
                
                # UUIDモジュールを使用してバイト列を正しく生成 (Little Endian)
                import uuid
                CLSID_TaskbarList = uuid.UUID('{56FDF344-FD6D-11d0-958A-006097C9A090}')
                IID_ITaskbarList3 = uuid.UUID('{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}')
                
                clsid_bytes = CLSID_TaskbarList.bytes_le
                iid_bytes = IID_ITaskbarList3.bytes_le
                
                addr = c_void_p()
                hr = ctypes.windll.ole32.CoCreateInstance(
                    (ctypes.c_char * 16).from_buffer_copy(clsid_bytes),
                    None, 1,
                    (ctypes.c_char * 16).from_buffer_copy(iid_bytes),
                    ctypes.byref(addr)
                )
                
                if hr == 0:
                    self._tbl_ptr = addr
                    vtable = ctypes.cast(addr, POINTER(POINTER(c_void_p)))[0]
                    # HrInit は VTable の 3番目 (0-indexed)
                    init_func = WINFUNCTYPE(HRESULT, c_void_p)(vtable[3])
                    init_func(addr)
                else:
                    self._tbl_ptr = False # 生成失敗
            
            # インスタンスがあれば呼び出す
            if self._tbl_ptr:
                vtable = ctypes.cast(self._tbl_ptr, POINTER(POINTER(c_void_p)))[0]
                # SetProgressState は VTable の 10番目
                set_state = WINFUNCTYPE(HRESULT, c_void_p, HWND, UINT)(vtable[10])
                set_state(self._tbl_ptr, hwnd, state)
                # SetProgressValue は VTable の 9番目
                set_value = WINFUNCTYPE(HRESULT, c_void_p, HWND, ctypes.c_uint64, ctypes.c_uint64)(vtable[9])
                set_value(self._tbl_ptr, hwnd, value, total)
        except Exception as e:
            pass

    @Slot(int, bool)
    def _on_finished(self, rc, is_duplicate):
        if rc == 0:
            elapsed = time.time() - self.start_time
            if is_duplicate:
                self._append_log(f'ℹ 既にダウンロード済みのためスキップしました。 (所要時間: {elapsed:.1f}秒)')
            else:
                self._append_log(f'✓ 処理完了しました。 (所要時間: {elapsed:.1f}秒)')
            
            # ステータスの更新
            self.phase_label.setText("完了")
            
            # 次の動画へ（キュー処理）
            self.current_download_idx += 1
            self._execute_actual_download()
        else:
            self._append_log(f'✗ エラーが発生しました (コード: {rc})')
            self.phase_label.setText("エラー")
            self._set_taskbar_progress(0, 0, TBPF_ERROR) # タスクバーを赤色（エラー）に
            # エラーでも次の動画へ進む
            self.current_download_idx += 1
            self._execute_actual_download()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('Segoe UI Variable Text', 10))
    window = YtDlpGUI()
    window.show()
    sys.exit(app.exec())
