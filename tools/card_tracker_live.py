"""
JJ斗地主实时记牌器

核心功能：
- 持续截图识别手牌和出牌区域
- 跟踪已出的牌，计算剩余牌
- PyQt5悬浮窗实时显示记牌结果

使用方法：
    D:\\Python311\\python.exe tools/card_tracker_live.py

快捷键：
    F1 - 显示/隐藏悬浮窗
    F3 - 重置（新一局）
    ESC - 退出
"""

import sys
import os
import time
from pathlib import Path
from collections import defaultdict

# PyInstaller打包后的路径处理
if getattr(sys, 'frozen', False):
    # exe运行时
    bundle_dir = Path(sys._MEIPASS)
    project_root = Path(os.path.dirname(sys.executable))
else:
    # 脚本运行时
    project_root = Path(__file__).parent.parent
    bundle_dir = project_root

sys.path.insert(0, str(project_root))
sys.path.insert(0, str(bundle_dir))

import cv2
import numpy as np
from mss import mss
import pygetwindow as gw
import yaml

from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QGridLayout
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette

from tools.card_types import is_valid_play, correct_play


class ClickableCountLabel(QLabel):
    """可点击的牌数标签：左键-1，右键+1"""
    def __init__(self, rank, parent_window):
        super().__init__()
        self.rank = rank
        self.parent_window = parent_window
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 左键：剩余-1（出了一张）
            if self.parent_window.remaining.get(self.rank, 0) > 0:
                self.parent_window.remaining[self.rank] -= 1
                self.parent_window.update_remaining_display()
                self.parent_window.log(f"手动-1: {RANK_DISPLAY[self.rank]}")
        elif event.button() == Qt.RightButton:
            # 右键：剩余+1（撤销）
            max_count = FULL_DECK[self.rank]
            if self.parent_window.remaining.get(self.rank, 0) < max_count:
                self.parent_window.remaining[self.rank] += 1
                self.parent_window.update_remaining_display()
                self.parent_window.log(f"手动+1: {RANK_DISPLAY[self.rank]}")


# ============ 全局配置 ============
# 一副完整的牌（54张）
FULL_DECK = {
    '3': 4, '4': 4, '5': 4, '6': 4, '7': 4, '8': 4, '9': 4,
    'T': 4, 'J': 4, 'Q': 4, 'K': 4, 'A': 4, '2': 4,
    'X': 1, 'D': 1
}

# 点数显示顺序
RANK_ORDER = ['D', 'X', '2', 'A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3']

# 点数显示名称
RANK_DISPLAY = {
    '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
    'T': '10', 'J': 'J', 'Q': 'Q', 'K': 'K', 'A': 'A', '2': '2',
    'X': '小王', 'D': '大王'
}

CONFIDENCE_THRESHOLD = 0.80  # 手牌识别阈值
CONFIDENCE_PLAYED = 0.75    # 出牌区域识别阈值
CARD_DISTANCE = 30


def imread_unicode(path):
    data = np.fromfile(path, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def find_game_window():
    possible_titles = ["新手场", "初级场", "中级场", "高级场"]
    for title in possible_titles:
        windows = gw.getWindowsWithTitle(title)
        windows = [w for w in windows if w.width > 200 and w.height > 200]
        if windows:
            return windows[0]
    return None


def load_templates(template_dir):
    """加载所有模板"""
    templates = {'hand': {}, 'played_mine': {}, 'played_other': {}}
    ranks = ['3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A', '2', 'X', 'D']
    for label in ranks:
        for prefix, key in [('c', 'hand'), ('p', 'played_mine'), ('o', 'played_other')]:
            path = os.path.join(template_dir, f"{prefix}{label}.png")
            if os.path.exists(path):
                img = imread_unicode(path)
                if img is not None:
                    templates[key][label] = img
    return templates


def load_digit_templates(digit_dir):
    """加载数字模板（左右分开）"""
    templates = {'left': {}, 'right': {}}
    from pathlib import Path
    for f in Path(digit_dir).glob("dl*.png"):
        try:
            num = int(f.stem[2:])
            img = imread_unicode(str(f))
            if img is not None:
                templates['left'][num] = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        except ValueError:
            pass
    for f in Path(digit_dir).glob("dr*.png"):
        try:
            num = int(f.stem[2:])
            img = imread_unicode(str(f))
            if img is not None:
                templates['right'][num] = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        except ValueError:
            pass
    return templates


def recognize_card_count(gray_region, digit_tmpls, confidence=0.70):
    """识别牌数区域的数字"""
    if gray_region.size == 0 or gray_region.shape[0] < 5 or gray_region.shape[1] < 5:
        return -1
    region_h, region_w = gray_region.shape[:2]
    best_num = -1
    best_conf = 0
    for num, tmpl in digit_tmpls.items():
        scale_w = region_w / tmpl.shape[1] if tmpl.shape[1] > 0 else 1
        scale_h = region_h / tmpl.shape[0] if tmpl.shape[0] > 0 else 1
        for scale in [min(scale_w, scale_h) * 0.9, min(scale_w, scale_h), 1.0, 0.9, 0.8]:
            sw = int(tmpl.shape[1] * scale)
            sh = int(tmpl.shape[0] * scale)
            if sw < 5 or sh < 5 or sw > region_w or sh > region_h:
                continue
            if sw * sh < region_w * region_h * 0.25:
                continue
            scaled_tmpl = cv2.resize(tmpl, (sw, sh)) if scale != 1.0 else tmpl
            result = cv2.matchTemplate(gray_region, scaled_tmpl, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            if max_val > best_conf and max_val >= confidence:
                best_conf = max_val
                best_num = num
    return best_num


def cards_filter(locations, min_distance):
    if len(locations) == 0:
        return 0, []
    sorted_locs = sorted(locations, key=lambda p: p[0])
    filtered = [sorted_locs[0]]
    for loc in sorted_locs[1:]:
        is_duplicate = False
        for kept in filtered:
            if abs(loc[0] - kept[0]) <= min_distance:
                is_duplicate = True
                break
        if not is_duplicate:
            filtered.append(loc)
    return len(filtered), filtered


def find_cards_in_region(image, templates, region, confidence=0.70, scales=None):
    """在指定区域中查找所有牌面 - 支持多尺度匹配，同位置只保留最高置信度"""
    x, y, w, h = region
    img_h, img_w = image.shape[:2]
    
    # 边界检查
    if x < 0 or y < 0 or x + w > img_w or y + h > img_h:
        return ""
    
    search_img = image[y:y+h, x:x+w]
    
    if len(search_img.shape) == 3:
        gray_img = cv2.cvtColor(search_img, cv2.COLOR_BGR2GRAY)
    else:
        gray_img = search_img
    
    s_h, s_w = gray_img.shape[:2]
    
    if scales is None:
        scales = [0.8, 0.9, 1.0]
    
    # 收集所有匹配（不分标签）
    all_matches = []  # [(label, x, y, confidence)]
    
    for label, template in templates.items():
        if len(template.shape) == 3:
            gray_tmpl = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        else:
            gray_tmpl = template
        
        for scale in scales:
            tmpl_h = int(gray_tmpl.shape[0] * scale)
            tmpl_w = int(gray_tmpl.shape[1] * scale)
            if tmpl_h >= s_h or tmpl_w >= s_w or tmpl_h < 5 or tmpl_w < 5:
                continue
            
            if scale != 1.0:
                scaled_tmpl = cv2.resize(gray_tmpl, (tmpl_w, tmpl_h), interpolation=cv2.INTER_AREA)
            else:
                scaled_tmpl = gray_tmpl
            
            result = cv2.matchTemplate(gray_img, scaled_tmpl, cv2.TM_CCOEFF_NORMED)
            locs = np.where(result >= confidence)
            
            for pt in zip(locs[1], locs[0]):
                conf = float(result[pt[1], pt[0]])
                all_matches.append((label, pt[0], pt[1], conf))
    
    if not all_matches:
        return ""
    
    # 关键：同一位置只保留置信度最高的标签
    # 按置信度降序排列
    all_matches.sort(key=lambda m: m[3], reverse=True)
    
    filtered = []
    for label, px, py, conf in all_matches:
        # 检查是否和已保留的匹配位置重叠
        is_overlap = False
        for _, fx, fy, _ in filtered:
            if abs(px - fx) < CARD_DISTANCE and abs(py - fy) < CARD_DISTANCE:
                is_overlap = True
                break
        if not is_overlap:
            filtered.append((label, px, py, conf))
    
    cards_found = ''.join([m[0] for m in filtered])
    return cards_found


class RecognitionWorker(QThread):
    """后台识别线程"""
    cards_updated = pyqtSignal(str, str, str, str)  # hand, played_bottom, played_left, played_right
    count_updated = pyqtSignal(int, int)  # left_count, right_count
    status_updated = pyqtSignal(str)
    
    def __init__(self, templates, digit_templates, config):
        super().__init__()
        self.hand_templates = templates['hand']
        self.played_mine_templates = templates.get('played_mine') or templates['hand']
        self.played_other_templates = templates.get('played_other') or templates['hand']
        self.digit_templates = digit_templates
        self.config = config
        self.running = True
        self.interval = 0.8  # 识别间隔（秒）
    
    def run(self):
        while self.running:
            try:
                win = find_game_window()
                if not win:
                    self.status_updated.emit("未找到游戏窗口")
                    time.sleep(2)
                    continue
                
                # 截图
                with mss() as sct:
                    monitor = {"left": win.left, "top": win.top,
                               "width": win.width, "height": win.height}
                    screenshot = sct.grab(monitor)
                    full_img = np.array(screenshot)
                    full_img = cv2.cvtColor(full_img, cv2.COLOR_BGRA2BGR)
                
                img_h, img_w = full_img.shape[:2]
                
                # 坐标缩放
                ref_res = self.config.get('reference_resolution', [1314, 824])
                scale_x = img_w / ref_res[0]
                scale_y = img_h / ref_res[1]
                
                card_regions = self.config.get('card_regions', {})
                
                def scale_region(name):
                    if name not in card_regions:
                        return None
                    coords = card_regions[name]
                    return (int(coords[0] * scale_x), int(coords[1] * scale_y),
                            int(coords[2] * scale_x), int(coords[3] * scale_y))
                
                # 识别各区域
                hand_region = scale_region('player_hand')
                bottom_region = scale_region('played_area_bottom')
                left_region = scale_region('played_area_left')
                right_region = scale_region('played_area_right')
                
                hand_cards = ""
                played_bottom = ""
                played_left = ""
                played_right = ""
                
                if hand_region:
                    hand_cards = find_cards_in_region(full_img, self.hand_templates, hand_region, 
                                                     CONFIDENCE_THRESHOLD, scales=[1.0])
                if bottom_region:
                    played_bottom = find_cards_in_region(full_img, self.played_mine_templates, bottom_region, 
                                                        CONFIDENCE_PLAYED, scales=[1.0])
                if left_region:
                    played_left = find_cards_in_region(full_img, self.played_other_templates, left_region, 
                                                      CONFIDENCE_PLAYED, scales=[1.0])
                if right_region:
                    played_right = find_cards_in_region(full_img, self.played_other_templates, right_region, 
                                                       CONFIDENCE_PLAYED, scales=[1.0])
                
                self.cards_updated.emit(hand_cards, played_bottom, played_left, played_right)
                self.status_updated.emit(f"识别中... 手牌:{len(hand_cards)}张")
                
                # 识别牌数
                left_count_region = scale_region('card_count_left')
                right_count_region = scale_region('card_count_right')
                l_count = -1
                r_count = -1
                if left_count_region and self.digit_templates.get('left'):
                    lx, ly, lw, lh = left_count_region
                    if lx+lw <= img_w and ly+lh <= img_h:
                        l_gray = cv2.cvtColor(full_img[ly:ly+lh, lx:lx+lw], cv2.COLOR_BGR2GRAY)
                        l_count = recognize_card_count(l_gray, self.digit_templates['left'])
                if right_count_region and self.digit_templates.get('right'):
                    rx, ry, rw, rh = right_count_region
                    if rx+rw <= img_w and ry+rh <= img_h:
                        r_gray = cv2.cvtColor(full_img[ry:ry+rh, rx:rx+rw], cv2.COLOR_BGR2GRAY)
                        r_count = recognize_card_count(r_gray, self.digit_templates['right'])
                self.count_updated.emit(l_count, r_count)
                
            except Exception as e:
                self.status_updated.emit(f"错误: {str(e)[:30]}")
            
            time.sleep(self.interval)
    
    def stop(self):
        self.running = False


class CardTrackerWindow(QWidget):
    """记牌器悬浮窗"""
    
    def __init__(self, templates, digit_templates, config):
        super().__init__()
        self.templates = templates
        self.digit_templates = digit_templates
        self.config = config
        
        # 记牌状态
        self.remaining = dict(FULL_DECK)  # 剩余牌
        self.my_hand = ""  # 我的手牌
        self.played_history = []  # 出牌历史
        self.last_played_bottom = ""
        self.last_played_left = ""
        self.last_played_right = ""
        self.game_started = False
        self.initial_hand = ""  # 开局手牌
        
        # 三家出牌记录
        self.my_plays = []      # 自己出的牌记录
        self.left_plays = []    # 上家出的牌记录
        self.right_plays = []   # 下家出的牌记录
        
        # 日志文件
        from datetime import datetime
        log_dir = project_root / "data" / "game_logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = str(log_dir / f"game_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        self.log_file = open(self.log_path, 'w', encoding='utf-8')
        self.log_file.write(f"=== JJ斗地主记牌器日志 ===\n")
        self.log_file.write(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        self.game_start_time = time.time()
        
        self.init_ui()
        self.start_recognition()
    
    def init_ui(self):
        self.setWindowTitle("JJ斗地主记牌器")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        
        # 设置窗口样式
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(20, 20, 40, 230);
                color: white;
                border-radius: 8px;
            }
            QLabel {
                color: white;
                padding: 2px;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        
        # 标题栏
        title_layout = QHBoxLayout()
        title = QLabel("♠ 记牌器")
        title.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
        title.setStyleSheet("color: #FFD700;")
        title_layout.addWidget(title)
        
        self.status_label = QLabel("等待游戏...")
        self.status_label.setFont(QFont("Microsoft YaHei", 8))
        self.status_label.setStyleSheet("color: #888;")
        self.status_label.setAlignment(Qt.AlignRight)
        title_layout.addWidget(self.status_label)
        layout.addLayout(title_layout)
        
        # 剩余牌显示区域
        self.remaining_grid = QGridLayout()
        self.remaining_grid.setSpacing(2)
        self.rank_labels = {}
        
        # 第一行：大小王 2 A K Q J
        # 第二行：10 9 8 7 6 5 4 3
        row1 = ['D', 'X', '2', 'A', 'K', 'Q', 'J']
        row2 = ['T', '9', '8', '7', '6', '5', '4', '3']
        
        for col, rank in enumerate(row1):
            name_label = QLabel(RANK_DISPLAY[rank])
            name_label.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
            name_label.setAlignment(Qt.AlignCenter)
            name_label.setStyleSheet("color: #CCC; background: rgba(60,60,80,200); border-radius: 3px; min-width: 32px;")
            self.remaining_grid.addWidget(name_label, 0, col)
            
            count_label = ClickableCountLabel(rank, self)
            count_label.setText(str(FULL_DECK[rank]))
            count_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
            count_label.setAlignment(Qt.AlignCenter)
            count_label.setStyleSheet("color: #4FC3F7; min-width: 32px; ")
            self.remaining_grid.addWidget(count_label, 1, col)
            self.rank_labels[rank] = count_label
        
        for col, rank in enumerate(row2):
            name_label = QLabel(RANK_DISPLAY[rank])
            name_label.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
            name_label.setAlignment(Qt.AlignCenter)
            name_label.setStyleSheet("color: #CCC; background: rgba(60,60,80,200); border-radius: 3px; min-width: 32px;")
            self.remaining_grid.addWidget(name_label, 2, col)
            
            count_label = ClickableCountLabel(rank, self)
            count_label.setText(str(FULL_DECK[rank]))
            count_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
            count_label.setAlignment(Qt.AlignCenter)
            count_label.setStyleSheet("color: #4FC3F7; min-width: 32px; ")
            self.remaining_grid.addWidget(count_label, 3, col)
            self.rank_labels[rank] = count_label
        
        layout.addLayout(self.remaining_grid)
        
        # 出牌信息
        self.played_label = QLabel("上家出牌: --")
        self.played_label.setFont(QFont("Microsoft YaHei", 10))
        self.played_label.setStyleSheet("color: #FFA726;")
        self.played_label.setWordWrap(True)
        self.played_label.setMinimumHeight(35)
        layout.addWidget(self.played_label)
        
        # 三家出牌记录
        from PyQt5.QtWidgets import QLineEdit, QPushButton
        
        # 上家（左）出牌记录
        self.left_history_label = QLabel("上家: --")
        self.left_history_label.setFont(QFont("Microsoft YaHei", 10))
        self.left_history_label.setStyleSheet("color: #FF5252;")
        self.left_history_label.setWordWrap(True)
        self.left_history_label.setMinimumHeight(40)
        layout.addWidget(self.left_history_label)
        
        # 下家（右）出牌记录
        self.right_history_label = QLabel("下家: --")
        self.right_history_label.setFont(QFont("Microsoft YaHei", 10))
        self.right_history_label.setStyleSheet("color: #64B5F6;")
        self.right_history_label.setWordWrap(True)
        self.right_history_label.setMinimumHeight(40)
        layout.addWidget(self.right_history_label)
        
        # 手牌信息
        self.hand_label = QLabel("手牌: --")
        self.hand_label.setFont(QFont("Microsoft YaHei", 9))
        self.hand_label.setStyleSheet("color: #A5D6A7;")
        layout.addWidget(self.hand_label)
        
        # 隐藏的自己出牌label（逻辑需要但不显示）
        self.my_history_label = QLabel("")
        self.my_history_label.hide()
        
        # 手动输入区域
        input_layout = QHBoxLayout()
        
        self.manual_input = QLineEdit()
        self.manual_input.setPlaceholderText("手动: 如KK或345678")
        self.manual_input.setFont(QFont("Microsoft YaHei", 9))
        self.manual_input.setStyleSheet("background: rgba(50,50,70,200); color: white; border: 1px solid #555; border-radius: 3px; padding: 3px;")
        input_layout.addWidget(self.manual_input)
        
        btn_left = QPushButton("上家")
        btn_left.setFont(QFont("Microsoft YaHei", 8))
        btn_left.setStyleSheet("background: #D32F2F; color: white; border-radius: 3px; padding: 3px 6px;")
        btn_left.setFixedWidth(40)
        btn_left.clicked.connect(lambda: self.manual_play("左"))
        input_layout.addWidget(btn_left)
        
        btn_right = QPushButton("下家")
        btn_right.setFont(QFont("Microsoft YaHei", 8))
        btn_right.setStyleSheet("background: #1976D2; color: white; border-radius: 3px; padding: 3px 6px;")
        btn_right.setFixedWidth(40)
        btn_right.clicked.connect(lambda: self.manual_play("右"))
        input_layout.addWidget(btn_right)
        
        layout.addLayout(input_layout)
        
        # 控制按钮
        btn_layout = QHBoxLayout()
        
        btn_start = QPushButton("启动")
        btn_start.setFont(QFont("Microsoft YaHei", 9))
        btn_start.setStyleSheet("background: #388E3C; color: white; border-radius: 3px; padding: 4px 8px;")
        btn_start.clicked.connect(self.start_stop_recognition)
        self.btn_start = btn_start
        btn_layout.addWidget(btn_start)
        
        btn_reset = QPushButton("重置")
        btn_reset.setFont(QFont("Microsoft YaHei", 9))
        btn_reset.setStyleSheet("background: #F57C00; color: white; border-radius: 3px; padding: 4px 8px;")
        btn_reset.clicked.connect(self.reset_game)
        btn_layout.addWidget(btn_reset)
        
        btn_exit = QPushButton("退出")
        btn_exit.setFont(QFont("Microsoft YaHei", 9))
        btn_exit.setStyleSheet("background: #C62828; color: white; border-radius: 3px; padding: 4px 8px;")
        btn_exit.clicked.connect(self.close)
        btn_layout.addWidget(btn_exit)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.resize(380, 330)
        
        # 放在屏幕右上角
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 400, 50)
        self.show()
        self.raise_()
        self.activateWindow()
    
    def start_recognition(self):
        self.worker = RecognitionWorker(self.templates, self.digit_templates, self.config)
        self.worker.cards_updated.connect(self.on_cards_updated)
        self.worker.count_updated.connect(self.on_count_updated)
        self.worker.status_updated.connect(self.on_status_updated)
        self.worker.start()
        self._running = True
    
    def log(self, msg):
        """写日志"""
        elapsed = time.time() - self.game_start_time
        line = f"[{elapsed:6.1f}s] {msg}"
        print(line)
        if hasattr(self, 'log_file') and self.log_file:
            self.log_file.write(line + "\n")
            self.log_file.flush()
    
    def start_stop_recognition(self):
        """启动/停止识别"""
        if hasattr(self, '_running') and self._running:
            self.worker.stop()
            self.worker.wait(2000)
            self._running = False
            self.btn_start.setText("启动")
            self.btn_start.setStyleSheet("background: #388E3C; color: white; border-radius: 3px; padding: 4px 8px;")
            self.status_label.setText("已停止")
        else:
            self.start_recognition()
            self.btn_start.setText("停止")
            self.btn_start.setStyleSheet("background: #757575; color: white; border-radius: 3px; padding: 4px 8px;")
    
    def on_cards_updated(self, hand, played_bottom, played_left, played_right):
        """收到识别结果 - 使用手牌差异法检测出牌"""
        # 稳定性缓冲
        if not hasattr(self, '_hand_buffer'):
            self._hand_buffer = []
            self._stable_hand = ""
            self._stable_count = 0
        
        # 手牌稳定性检测（连续3次相同才确认）
        sorted_hand = self.sort_cards(hand) if hand else ""
        self._hand_buffer.append(sorted_hand)
        if len(self._hand_buffer) > 3:
            self._hand_buffer.pop(0)
        
        is_stable = len(self._hand_buffer) >= 3 and len(set(self._hand_buffer)) == 1
        
        if is_stable and sorted_hand:
            current_stable = sorted_hand
            current_count = len(hand)
            
            # 更新手牌显示
            self.hand_label.setText(f"手牌({current_count}): {current_stable}")
            
            # 游戏开始检测
            if not self.game_started and current_count >= 12:
                self.game_started = True
                self.initial_hand = hand
                self._stable_hand = current_stable
                self._stable_count = current_count
                self.calculate_remaining_from_hand(hand)
                self.log(f"★ 游戏开始! 手牌({current_count}): {current_stable}")
            
            # 出牌检测：手牌减少 = 我出了牌
            elif self.game_started and current_count < self._stable_count:
                diff = self._cards_diff(self._stable_hand, current_stable)
                if diff and 1 <= len(diff) <= 8:
                    self.my_plays.append(diff)
                    self.my_history_label.setText(f"自己: {' | '.join(self.my_plays[-5:])}")
                    self.played_label.setText(f"我出: {diff}")
                    self.log(f"我出: {diff} ({self._stable_count}->{current_count})")
            
            self._stable_hand = current_stable
            self._stable_count = current_count
        elif hand:
            self.hand_label.setText(f"手牌({len(hand)}): {self.sort_cards(hand)} ...")
        else:
            self.hand_label.setText("手牌: --")
        
        # 出牌区域检测（对手出牌）
        if self.game_started:
            self.detect_played_changes(played_bottom, played_left, played_right)
    
    def _cards_diff(self, before_str, after_str):
        """计算手牌差异"""
        from collections import Counter
        c_before = Counter(before_str.replace(' ', ''))
        c_after = Counter(after_str.replace(' ', ''))
        diff = c_before - c_after
        result = ''.join(diff.elements())
        return self.sort_cards(result) if result else ""
    
    def detect_played_changes(self, played_bottom, played_left, played_right):
        """
        稳定的出牌检测：需要连续2次相同结果才确认
        避免闪烁误识别
        """
        if not hasattr(self, '_pending_bottom'):
            self._pending_bottom = ""
            self._pending_left = ""
            self._pending_right = ""
            self._confirm_count = {"bottom": 0, "left": 0, "right": 0}
        
        changes = []
        
        # 检测我的出牌
        c = self._check_played("我", played_bottom, self.last_played_bottom,
                               "_pending_bottom", "bottom")
        if c:
            changes.append(c)
            self.last_played_bottom = played_bottom
        elif not played_bottom and self.last_played_bottom:
            self.last_played_bottom = ""
            self._pending_bottom = ""
            self._confirm_count["bottom"] = 0
        
        # 检测左边出牌
        c = self._check_played("左", played_left, self.last_played_left,
                               "_pending_left", "left")
        if c:
            changes.append(c)
            self.last_played_left = played_left
        elif not played_left and self.last_played_left:
            self.last_played_left = ""
            self._pending_left = ""
            self._confirm_count["left"] = 0
        
        # 检测右边出牌
        c = self._check_played("右", played_right, self.last_played_right,
                               "_pending_right", "right")
        if c:
            changes.append(c)
            self.last_played_right = played_right
        elif not played_right and self.last_played_right:
            self.last_played_right = ""
            self._pending_right = ""
            self._confirm_count["right"] = 0
        
        if changes:
            parts = [f"{who}:{self.sort_cards(cards)}" for who, cards in changes]
            self.played_label.setText(f"出牌: {' | '.join(parts)}")
            
            # 记录到出牌历史
            for who, cards in changes:
                sorted_c = self.sort_cards(cards)
                if who == "左":
                    self.left_plays.append(sorted_c)
                    self.left_history_label.setText(f"上家: {' | '.join(self.left_plays[-5:])}")
                    self.log(f"左出: {sorted_c}")
                elif who == "右":
                    self.right_plays.append(sorted_c)
                    self.right_history_label.setText(f"下家: {' | '.join(self.right_plays[-5:])}")
                    self.log(f"右出: {sorted_c}")
        
        self.update_remaining_display()
    
    def _check_played(self, who, current, last_confirmed, pending_attr, count_key):
        """检查单个区域，连续2次相同才确认，并校验牌型"""
        if not current or current == last_confirmed:
            return None
        
        pending = getattr(self, pending_attr)
        if current == pending:
            self._confirm_count[count_key] += 1
            if self._confirm_count[count_key] >= 2:
                # 牌型校验
                valid, type_name = is_valid_play(current)
                if not valid:
                    corrected, type_name, fixed = correct_play(current)
                    if type_name == "未知":
                        # 无法纠正，丢弃
                        self.log(f"  {who}识别丢弃(非法牌型): {current}")
                        setattr(self, pending_attr, "")
                        self._confirm_count[count_key] = 0
                        return None
                    else:
                        self.log(f"  {who}牌型纠正: {current} -> {corrected} ({type_name})")
                        current = corrected
                
                self.deduct_cards(current)
                setattr(self, pending_attr, "")
                self._confirm_count[count_key] = 0
                return (who, current)
        else:
            setattr(self, pending_attr, current)
            self._confirm_count[count_key] = 1
        
        return None
    
    def calculate_remaining_from_hand(self, hand):
        """根据手牌计算其他人的剩余牌"""
        # 重置
        self.remaining = dict(FULL_DECK)
        
        # 减去我的手牌
        for card in hand:
            if card in self.remaining and self.remaining[card] > 0:
                self.remaining[card] -= 1
        
        self.update_remaining_display()
    
    def deduct_cards(self, cards):
        """从剩余牌中扣除已出的牌"""
        for card in cards:
            if card in self.remaining and self.remaining[card] > 0:
                self.remaining[card] -= 1
        self.update_remaining_display()
    
    def update_remaining_display(self):
        """更新剩余牌数显示"""
        for rank, label in self.rank_labels.items():
            count = self.remaining.get(rank, 0)
            label.setText(str(count))
            
            # 颜色编码
            if count == 0:
                label.setStyleSheet("color: #555; min-width: 32px;")  # 灰色 - 已出完
            elif count <= 1:
                label.setStyleSheet("color: #FF5252; min-width: 32px; font-weight: bold;")  # 红色 - 快出完
            elif count <= 2:
                label.setStyleSheet("color: #FFA726; min-width: 32px;")  # 橙色
            else:
                label.setStyleSheet("color: #4FC3F7; min-width: 32px;")  # 蓝色 - 正常
    
    def on_status_updated(self, status):
        self.status_label.setText(status)
    
    def manual_play(self, who):
        """手动输入出牌"""
        text = self.manual_input.text().strip().upper()
        if not text:
            return
        
        # 转换输入（支持 10→T, 小王→X, 大王→D）
        text = text.replace("10", "T").replace("小王", "X").replace("大王", "D")
        
        # 验证输入
        valid = all(c in '3456789TJQKA2XD' for c in text)
        if not valid:
            self.status_label.setText("输入无效!")
            return
        
        # 扣除剩余牌
        self.deduct_cards(text)
        
        # 记录历史
        sorted_c = self.sort_cards(text)
        if who == "左":
            self.left_plays.append(sorted_c)
            self.left_history_label.setText(f"上家: {' | '.join(self.left_plays[-5:])}")
        elif who == "右":
            self.right_plays.append(sorted_c)
            self.right_history_label.setText(f"下家: {' | '.join(self.right_plays[-5:])}")
        
        self.played_label.setText(f"{who}出: {sorted_c} (手动)")
        self.manual_input.clear()
    
    def on_count_updated(self, left_count, right_count):
        """牌数识别结果"""
        if not hasattr(self, '_last_left_count'):
            self._last_left_count = -1
            self._last_right_count = -1
        
        info_parts = []
        if left_count >= 0:
            info_parts.append(f"左:{left_count}")
            if self._last_left_count > 0 and left_count < self._last_left_count:
                diff = self._last_left_count - left_count
                self.played_label.setText(f"上家出了{diff}张牌")
            self._last_left_count = left_count
        
        if right_count >= 0:
            info_parts.append(f"右:{right_count}")
            if self._last_right_count > 0 and right_count < self._last_right_count:
                diff = self._last_right_count - right_count
                self.played_label.setText(f"下家出了{diff}张牌")
            self._last_right_count = right_count
        
        if info_parts:
            current = self.status_label.text()
            self.status_label.setText(f"{current} | {' '.join(info_parts)}")
    
    def sort_cards(self, cards_str):
        """按点数排序显示"""
        order = "DX2AKQJT98765 43"
        sorted_cards = sorted(cards_str, key=lambda c: order.index(c) if c in order else 99)
        # 转换显示名
        display = ""
        for c in sorted_cards:
            display += RANK_DISPLAY.get(c, c) + " "
        return display.strip()
    
    def reset_game(self):
        """重置游戏（新一局）"""
        self.remaining = dict(FULL_DECK)
        self.my_hand = ""
        self.played_history = []
        self.last_played_bottom = ""
        self.last_played_left = ""
        self.last_played_right = ""
        self.game_started = False
        self.initial_hand = ""
        self.my_plays = []
        self.left_plays = []
        self.right_plays = []
        self.played_label.setText("出牌: --")
        self.hand_label.setText("手牌: --")
        self.left_history_label.setText("上家: --")
        self.my_history_label.setText("自己: --")
        self.right_history_label.setText("下家: --")
        self.update_remaining_display()
        self.status_label.setText("已重置")
        # 清除稳定性缓冲
        if hasattr(self, '_hand_buffer'):
            self._hand_buffer = []
            self._stable_hand = ""
            self._stable_count = 0
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() == Qt.Key_F3:
            self.reset_game()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 只在非数字区域才拖动
            child = self.childAt(event.pos())
            if not isinstance(child, ClickableCountLabel):
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
    
    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, '_drag_pos'):
            self.move(event.globalPos() - self._drag_pos)
    
    def closeEvent(self, event):
        if hasattr(self, 'worker'):
            self.worker.stop()
            self.worker.wait(2000)
        # 写入汇总并关闭日志
        if hasattr(self, 'log_file') and self.log_file:
            self.log_file.write(f"\n=== 汇总 ===\n")
            self.log_file.write(f"我出({len(self.my_plays)}): {' | '.join(self.my_plays)}\n")
            self.log_file.write(f"左出({len(self.left_plays)}): {' | '.join(self.left_plays)}\n")
            self.log_file.write(f"右出({len(self.right_plays)}): {' | '.join(self.right_plays)}\n")
            self.log_file.write(f"剩余: {dict(self.remaining)}\n")
            self.log_file.close()
            print(f"\n日志保存: {self.log_path}")
        event.accept()


def main():
    print("=" * 50)
    print("  JJ斗地主实时记牌器")
    print("=" * 50)
    print()
    print("快捷键: F3=重置  ESC=退出  可拖动窗口")
    print()
    
    # 加载模板
    template_dir = str(bundle_dir / "data" / "card_templates")
    templates = load_templates(template_dir)
    print(f"✓ 已加载模板: 手牌{len(templates['hand'])}, 我出牌{len(templates['played_mine'])}, 对手出牌{len(templates['played_other'])}")
    
    # 加载数字模板
    digit_dir = str(bundle_dir / "data" / "digit_templates")
    digit_templates = load_digit_templates(digit_dir)
    print(f"✓ 数字模板: 左{len(digit_templates['left'])}个, 右{len(digit_templates['right'])}个")
    
    if len(templates['hand']) < 13:
        print("❌ 手牌模板不足，请先运行 quick_template_collector.py")
        return
    
    # 加载配置
    config_path = bundle_dir / "config" / "default_config.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    screen_config = config.get('screen_reader', {})
    print(f"✓ 配置已加载")
    
    # 检查游戏窗口
    win = find_game_window()
    if win:
        print(f"✓ 游戏窗口: '{win.title}'")
    else:
        print("⚠ 未找到游戏窗口，启动后会持续检测")
    
    print("\n启动记牌器悬浮窗...")
    
    # 启动Qt应用
    app = QApplication(sys.argv)
    window = CardTrackerWindow(templates, digit_templates, screen_config)
    window.show()
    
    print("✓ 记牌器已启动！")
    print("  - 悬浮窗可拖动")
    print("  - F3 重置（新一局）")
    print("  - ESC 或关闭窗口退出")
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
