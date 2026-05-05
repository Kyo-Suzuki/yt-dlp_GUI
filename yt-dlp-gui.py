import sys
import os
import subprocess
import threading
import re
import shutil
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QRadioButton, QButtonGroup,
    QProgressBar, QTextEdit, QFileDialog, QFrame, QScrollArea
)
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QFont, QIcon, QColor, QPalette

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
    font-size: 26px;
    font-weight: 800;
    color: {COLORS['primary']};
    margin-bottom: 2px;
}}

QLabel#SectionTitle {{
    font-size: 13px;
    font-weight: bold;
    color: {COLORS['text']};
    padding-left: 8px;
    border-left: 4px solid {COLORS['primary']};
    margin-top: 10px;
    margin-bottom: 4px;
}}

QLabel#StatusBadge {{
    background-color: {COLORS['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: bold;
}}

QLineEdit {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px;
    color: {COLORS['text']};
    font-size: 14px;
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
    font-size: 15px;
    padding: 14px;
    border: none;
}}

QPushButton#PrimaryButton:hover {{
    background-color: {COLORS['primary_hover']};
}}

QPushButton#PrimaryButton:disabled {{
    background-color: {COLORS['border']};
    color: {COLORS['subtext']};
}}

QPushButton#SecondaryButton {{
    background-color: {COLORS['card']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}}

QPushButton#SecondaryButton:hover {{
    background-color: {COLORS['input_bg']};
    border-color: {COLORS['subtext']};
}}

QProgressBar {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    text-align: center;
    height: 14px;
    color: transparent;
}}

QProgressBar::chunk {{
    background-color: {COLORS['primary']};
    border-radius: 5px;
}}

QTextEdit {{
    background-color: {COLORS['input_bg']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    color: {COLORS['text']};
    font-family: 'Consolas', monospace;
    font-size: 12px;
    padding: 10px;
}}

QRadioButton {{
    color: {COLORS['text']};
    font-size: 14px;
    font-weight: 500;
    spacing: 10px;
}}

QRadioButton::indicator {{
    width: 20px;
    height: 20px;
}}
"""

DEFAULT_FORMAT = 'bestvideo*+bestaudio/best'
DEFAULT_OUTPUT = os.path.join(os.path.expanduser('~'), 'Downloads')

class DownloadWorker(QThread):
    progress = Signal(float, str, str, str, str)  # pct, size, speed, eta, phase
    log = Signal(str)
    finished = Signal(int)
    phase_changed = Signal(str)

    def __init__(self, cmd):
        super().__init__()
        self.cmd = cmd
        self.process = None
        self.is_running = True

    def run(self):
        try:
            self.process = subprocess.Popen(
                self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace',
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            phase = '準備中'
            for line in self.process.stdout:
                if not self.is_running:
                    break
                line = line.rstrip()
                if not line:
                    continue

                # フェーズ判定
                if '[download] Destination:' in line:
                    name = line.split('Destination:')[-1].strip().lower()
                    if any(x in name for x in ['.mp4', '.webm', '.m4v', 'video']):
                        phase = '映像をダウンロード中'
                    elif any(x in name for x in ['.m4a', '.mp3', '.opus', 'audio']):
                        phase = '音声をダウンロード中'
                    else:
                        phase = 'ダウンロード中'
                    self.phase_changed.emit(phase)

                if '[ffmpeg]' in line or 'Merging' in line:
                    phase = '変換・マージ中 (ffmpeg)'
                    self.progress.emit(100, '', '', '', phase)

                parsed = self._parse_progress(line)
                if parsed:
                    pct, size, speed, eta = parsed
                    self.progress.emit(pct, size, speed, eta, phase)
                else:
                    self.log.emit(line)

            if self.process:
                self.process.wait()
                self.finished.emit(self.process.returncode)
        except Exception as e:
            self.log.emit(f'エラー: {e}')
            self.finished.emit(-1)

    def stop(self):
        self.is_running = False
        if self.process:
            self.process.terminate()

    def _parse_progress(self, line):
        m = re.search(
            r'\[download\]\s+([\d.]+)%\s+of\s+([\d.]+\s*\S+)\s+at\s+([\S]+)\s+ETA\s+(\S+)',
            line)
        if m:
            return float(m.group(1)), m.group(2).strip(), m.group(3), m.group(4)
        m2 = re.search(r'\[download\]\s+([\d.]+)%', line)
        if m2:
            return float(m2.group(1)), '', '', ''
        return None

class YtDlpGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('yt-dlp Pro GUI')
        self.resize(720, 850)
        self.setStyleSheet(STYLE_SHEET)
        self.worker = None
        self._build_ui()
        self._check_ytdlp()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        # ヘッダー
        header_layout = QHBoxLayout()
        header_v = QVBoxLayout()
        title = QLabel('yt-dlp Pro')
        title.setObjectName('Header')
        subtitle = QLabel('究極のビデオダウンローダー')
        subtitle.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 14px;")
        header_v.addWidget(title)
        header_v.addWidget(subtitle)
        header_layout.addLayout(header_v)
        
        self.status_badge = QLabel('● 準備完了')
        self.status_badge.setObjectName('StatusBadge')
        self.status_badge.setStyleSheet(f"color: {COLORS['success']};")
        header_layout.addWidget(self.status_badge, 0, Qt.AlignTop | Qt.AlignRight)
        layout.addLayout(header_layout)

        # スクロールエリア
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        self.scroll_layout = QVBoxLayout(scroll_content)
        self.scroll_layout.setSpacing(20)
        self.scroll_layout.setContentsMargins(0, 0, 10, 0)

        # URL カード
        self.scroll_layout.addWidget(self._create_section_title('動画URL'))
        url_card = self._create_card()
        url_layout = QVBoxLayout(url_card)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText('https://www.youtube.com/watch?v=...')
        self.url_input.returnPressed.connect(self._start_download)
        url_layout.addWidget(self.url_input)
        self.scroll_layout.addWidget(url_card)

        # 設定カード
        self.scroll_layout.addWidget(self._create_section_title('品質設定'))
        config_card = self._create_card()
        config_layout = QVBoxLayout(config_card)
        
        self.fmt_group = QButtonGroup(self)
        presets = [
            ('bestvideo*+bestaudio/best', '最高画質 (Recommended)', '最も高解像度な映像と音声を自動選択'),
            ('bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]', 'MP4 互換優先', '再生互換性の高いMP4形式で保存'),
            ('bestvideo[height<=1080]+bestaudio/best[height<=1080]', '1080p フルHD', 'データ量を抑えつつ高画質を維持'),
            ('bestaudio/best', '音声のみ抽出', '音楽やラジオの保存に最適')
        ]
        
        for i, (val, label, desc) in enumerate(presets):
            rb = QRadioButton(label)
            rb.setProperty('value', val)
            if i == 0: rb.setChecked(True)
            self.fmt_group.addButton(rb)
            
            desc_lbl = QLabel(desc)
            desc_lbl.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 12px; margin-left: 26px; margin-bottom: 8px;")
            
            config_layout.addWidget(rb)
            config_layout.addWidget(desc_lbl)

        self.scroll_layout.addWidget(config_card)

        # フォーマット & 保存先
        f_s_layout = QHBoxLayout()
        
        # フォーマット
        f_v = QVBoxLayout()
        f_v.addWidget(self._create_section_title('出力形式'))
        self.ext_input = QLineEdit('mkv')
        self.ext_input.setFixedWidth(120)
        f_v.addWidget(self.ext_input)
        f_s_layout.addLayout(f_v)
        
        # 保存先
        s_v = QVBoxLayout()
        s_v.addWidget(self._create_section_title('保存先フォルダ'))
        path_layout = QHBoxLayout()
        self.path_input = QLineEdit(DEFAULT_OUTPUT)
        self.path_input.setReadOnly(True)
        browse_btn = QPushButton('選択')
        browse_btn.setObjectName('SecondaryButton')
        browse_btn.clicked.connect(self._browse_dir)
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(browse_btn)
        s_v.addLayout(path_layout)
        f_s_layout.addLayout(s_v, 1)
        
        self.scroll_layout.addLayout(f_s_layout)

        # アクションボタン
        self.dl_btn = QPushButton('ダウンロードを開始する')
        self.dl_btn.setObjectName('PrimaryButton')
        self.dl_btn.clicked.connect(self._start_download)
        self.dl_btn.setCursor(Qt.PointingHandCursor)
        self.scroll_layout.addWidget(self.dl_btn)

        # 進捗カード
        self.scroll_layout.addWidget(self._create_section_title('ダウンロード進捗'))
        self.prog_card = self._create_card()
        prog_layout = QVBoxLayout(self.prog_card)
        
        prog_header = QHBoxLayout()
        self.pct_label = QLabel('0%')
        self.pct_label.setStyleSheet("font-size: 28px; font-weight: bold;")
        self.phase_label = QLabel('待機中')
        self.phase_label.setStyleSheet(f"color: {COLORS['subtext']}; margin-top: 8px;")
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
            l.setStyleSheet(f"color: {COLORS['subtext']}; font-size: 12px;")
            info_layout.addWidget(l)
        prog_layout.addLayout(info_layout)
        
        self.stop_btn = QPushButton('中止')
        self.stop_btn.setObjectName('SecondaryButton')
        self.stop_btn.setStyleSheet(f"color: {COLORS['danger']}; border-color: {COLORS['danger']};")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_download)
        prog_layout.addWidget(self.stop_btn)
        
        self.scroll_layout.addWidget(self.prog_card)

        # ログ
        self.scroll_layout.addWidget(self._create_section_title('詳細ログ'))
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(150)
        self.scroll_layout.addWidget(self.log_output)

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

    def _create_card(self):
        card = QFrame()
        card.setObjectName('Card')
        return card

    def _create_section_title(self, text):
        lbl = QLabel(text)
        lbl.setObjectName('SectionTitle')
        return lbl

    def _browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, '保存先を選択', self.path_input.text())
        if d:
            self.path_input.setText(d)

    def _check_ytdlp(self):
        if shutil.which('yt-dlp') is None:
            self._append_log('⚠ yt-dlp が見つかりません。pip install yt-dlp でインストールしてください。')
            self._set_status('yt-dlp 未検出', COLORS['danger'])
        else:
            self._append_log('✓ yt-dlp を検出しました。')

    def _set_status(self, text, color):
        self.status_badge.setText(f'● {text}')
        self.status_badge.setStyleSheet(f"color: {color};")

    def _append_log(self, msg):
        self.log_output.append(msg)
        self.log_output.verticalScrollBar().setValue(self.log_output.verticalScrollBar().maximum())

    def _start_download(self):
        url = self.url_input.text().strip()
        if not url:
            return

        fmt = self.fmt_group.checkedButton().property('value')
        ext = self.ext_input.text().strip()
        outdir = self.path_input.text().strip()
        tmpl = os.path.join(outdir, '%(title)s.%(ext)s')

        cmd = [
            'yt-dlp',
            '--add-header', 'Origin:https://www.bilibili.com',
            '--newline',
            '-f', fmt,
            '--merge-output-format', ext,
            '-o', tmpl,
            url
        ]

        self._append_log(f'\n▶ ダウンロード開始: {url}')
        self.dl_btn.setEnabled(False)
        self.dl_btn.setText('ダウンロード中...')
        self.stop_btn.setEnabled(True)
        self._set_status('ダウンロード中', COLORS['warning'])
        
        self.worker = DownloadWorker(cmd)
        self.worker.progress.connect(self._on_progress)
        self.worker.log.connect(self._append_log)
        self.worker.phase_changed.connect(lambda p: self.phase_label.setText(p))
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _stop_download(self):
        if self.worker:
            self.worker.stop()
            self._append_log('■ ユーザーにより中止されました。')
            self._set_status('中止', COLORS['subtext'])

    @Slot(float, str, str, str, str)
    def _on_progress(self, pct, size, speed, eta, phase):
        self.prog_bar.setValue(int(pct))
        self.pct_label.setText(f'{pct:.1f}%')
        self.phase_label.setText(phase)
        if size: self.size_label.setText(f'サイズ: {size}')
        if speed: self.speed_label.setText(f'速度: {speed}')
        if eta: self.eta_label.setText(f'残り: {eta}')

    @Slot(int)
    def _on_finished(self, rc):
        self.dl_btn.setEnabled(True)
        self.dl_btn.setText('ダウンロードを開始する')
        self.stop_btn.setEnabled(False)
        
        if rc == 0:
            self._set_status('完了', COLORS['success'])
            self._append_log('✓ すべての処理が完了しました。')
            self.prog_bar.setValue(100)
            self.pct_label.setText('100%')
            self.phase_label.setText('完了')
        else:
            self._set_status('エラー', COLORS['danger'])
            self._append_log(f'✗ エラーが発生しました (コード: {rc})')

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setFont(QFont('Segoe UI Variable Text', 10))
    window = YtDlpGUI()
    window.show()
    sys.exit(app.exec())
