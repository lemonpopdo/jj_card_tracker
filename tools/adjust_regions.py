"""
出牌区域调整工具

在视频上实时调整左右出牌区域位置，同时显示识别结果。
拖动框选新区域 → 实时看到识别出什么牌 → 确认保存。

操作：
    F/B - 前进/后退1秒
    D/A - 前进/后退5秒
    N - 下一帧
    空格 - 暂停/播放
    
    鼠标拖动 - 框选新区域
    1 - 将框选设为"左出牌区"
    2 - 将框选设为"右出牌区"  
    3 - 将框选设为"我的出牌区"
    S - 保存当前区域到配置
    ESC - 退出

使用方法：
    D:\\Python311\\python.exe tools/adjust_regions.py
"""
import sys, os, cv2, numpy as np, yaml
from pathlib import Path

project_root = Path(__file__).parent.parent

def imread_unicode(path):
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def load_templates_by_prefix(template_dir, prefix):
    templates = {}
    for label in '3456789TJQKA2XD':
        path = os.path.join(template_dir, f'{prefix}{label}.png')
        if os.path.exists(path):
            img = imread_unicode(path)
            if img is not None:
                templates[label] = img
    return templates

def find_cards_in_rect(frame, rect, templates, confidence=0.75, min_distance=25):
    """在指定矩形区域识别牌"""
    x, y, w, h = rect
    if w < 10 or h < 10:
        return ""
    area = frame[y:y+h, x:x+w]
    gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
    
    cards = ''
    for label, tmpl in templates.items():
        gt = cv2.cvtColor(tmpl, cv2.COLOR_BGR2GRAY)
        if gt.shape[0] >= gray.shape[0] or gt.shape[1] >= gray.shape[1]:
            continue
        result = cv2.matchTemplate(gray, gt, cv2.TM_CCOEFF_NORMED)
        locs = np.where(result >= confidence)
        points = list(zip(locs[1], locs[0]))
        if points:
            sorted_pts = sorted(points, key=lambda p: p[0])
            filtered = [sorted_pts[0]]
            for pt in sorted_pts[1:]:
                if all(abs(pt[0]-f[0]) > min_distance for f in filtered):
                    filtered.append(pt)
            cards += label * len(filtered)
    
    order = 'DX2AKQJT9876543'
    return ''.join(sorted(cards, key=lambda c: order.index(c) if c in order else 99))


def recognize_digit(frame, rect):
    """识别区域中的数字（牌数）- 返回白色像素数用于变化检测"""
    x, y, w, h = rect
    if w < 5 or h < 5:
        return -1
    area = frame[y:y+h, x:x+w]
    gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY)
    return int(np.sum(binary > 0))

# 鼠标状态
drawing = False
drag_start = (0, 0)
drag_end = (0, 0)
current_rect = None  # (x, y, w, h) 当前框选的区域

def mouse_callback(event, x, y, flags, param):
    global drawing, drag_start, drag_end, current_rect
    
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        drag_start = (x, y)
        drag_end = (x, y)
    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        drag_end = (x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        drag_end = (x, y)
        # 计算矩形
        x1 = min(drag_start[0], drag_end[0])
        y1 = min(drag_start[1], drag_end[1])
        x2 = max(drag_start[0], drag_end[0])
        y2 = max(drag_start[1], drag_end[1])
        if x2 - x1 > 10 and y2 - y1 > 10:
            current_rect = (x1, y1, x2 - x1, y2 - y1)


def main():
    global current_rect, drawing, drag_start, drag_end
    
    video_path = str(project_root / "20260514_121453.mp4")
    template_dir = str(project_root / "data" / "card_templates")
    
    # 加载模板
    other_tmpls = load_templates_by_prefix(template_dir, 'o')
    mine_tmpls = load_templates_by_prefix(template_dir, 'p')
    hand_tmpls = load_templates_by_prefix(template_dir, 'c')
    print(f"模板: hand={len(hand_tmpls)}, mine={len(mine_tmpls)}, other={len(other_tmpls)}")
    
    # 加载配置
    config_path = str(project_root / "config" / "default_config.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    card_regions = config['screen_reader']['card_regions']
    ref_res = config['screen_reader'].get('reference_resolution', [1314, 824])
    
    # 打开视频
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale_x = width / ref_res[0]
    scale_y = height / ref_res[1]
    
    def scale_region(name):
        coords = card_regions[name]
        return (int(coords[0]*scale_x), int(coords[1]*scale_y),
                int(coords[2]*scale_x), int(coords[3]*scale_y))
    
    # 当前各区域（像素坐标，基于视频分辨率）
    regions = {}
    for name in ['played_area_left', 'played_area_right', 'played_area_bottom', 'player_hand',
                 'card_count_left', 'card_count_right']:
        if name in card_regions:
            regions[name] = scale_region(name)
    
    print(f"\n视频: {width}x{height}, {fps:.0f}fps")
    print(f"当前区域:")
    for name, r in regions.items():
        print(f"  {name}: {r}")
    
    print(f"\n操作:")
    print(f"  F/B=前进/后退1秒  D/A=前进/后退5秒  N=下一帧  空格=播放")
    print(f"  鼠标拖动=框选区域")
    print(f"  1=设为左出牌区  2=设为右出牌区  3=设为我的出牌区")
    print(f"  4=设为左牌数  5=设为右牌数")
    print(f"  S=保存配置  ESC=退出")
    
    window_name = "Adjust Regions - Drag to select, 1/2/3/4/5 to assign"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, min(width, 1280), min(height, 720))
    cv2.setMouseCallback(window_name, mouse_callback)
    cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)
    
    # 进度条
    def on_trackbar(pos):
        nonlocal frame_idx, frame
        cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
        ret, f = cap.read()
        if ret:
            frame = f
            frame_idx = pos
    cv2.createTrackbar("Frame", window_name, 0, total_frames - 1, on_trackbar)
    
    display_scale_x = width / min(width, 1280)
    display_scale_y = height / min(height, 720)
    
    paused = True
    frame_idx = 0
    ret, frame = cap.read()
    
    while True:
        if frame is None:
            break
        
        display = frame.copy()
        time_sec = frame_idx / fps
        
        # 绘制当前区域
        colors = {
            'played_area_left': (255, 100, 100),
            'played_area_right': (100, 100, 255),
            'played_area_bottom': (0, 255, 255),
            'player_hand': (0, 255, 0),
            'card_count_left': (255, 255, 0),
            'card_count_right': (255, 0, 255),
        }
        
        for name, rect in regions.items():
            x, y, w, h = rect
            color = colors.get(name, (200, 200, 200))
            cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)
            
            # 识别该区域
            if name == 'player_hand':
                cards = find_cards_in_rect(frame, rect, hand_tmpls, 0.80)
                label_text = f"hand: {cards if cards else '(empty)'}"
            elif name == 'played_area_bottom':
                cards = find_cards_in_rect(frame, rect, mine_tmpls, 0.75)
                label_text = f"bottom: {cards if cards else '(empty)'}"
            elif name in ('played_area_left', 'played_area_right'):
                cards = find_cards_in_rect(frame, rect, other_tmpls, 0.75)
                label_text = f"{name.split('_')[-1]}: {cards if cards else '(empty)'}"
            elif name in ('card_count_left', 'card_count_right'):
                # 牌数区域：显示白色像素数
                pixels = recognize_digit(frame, rect)
                side = 'L' if 'left' in name else 'R'
                label_text = f"cnt_{side}: px={pixels}"
            else:
                label_text = name
            cv2.putText(display, label_text, (x+3, y-5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
        
        # 绘制当前拖动的框
        if drawing:
            x1 = min(drag_start[0], drag_end[0])
            y1 = min(drag_start[1], drag_end[1])
            x2 = max(drag_start[0], drag_end[0])
            y2 = max(drag_start[1], drag_end[1])
            # 转换显示坐标到图像坐标
            ix1 = int(x1 * display_scale_x)
            iy1 = int(y1 * display_scale_y)
            ix2 = int(x2 * display_scale_x)
            iy2 = int(y2 * display_scale_y)
            cv2.rectangle(display, (ix1, iy1), (ix2, iy2), (0, 255, 255), 2)
        
        # 绘制已框选的区域并显示识别结果
        if current_rect and not drawing:
            rx, ry, rw, rh = current_rect
            # 转换到图像坐标
            ix = int(rx * display_scale_x)
            iy = int(ry * display_scale_y)
            iw = int(rw * display_scale_x)
            ih = int(rh * display_scale_y)
            
            cv2.rectangle(display, (ix, iy), (ix+iw, iy+ih), (0, 255, 255), 3)
            
            # 实时识别框选区域
            cards = find_cards_in_rect(frame, (ix, iy, iw, ih), other_tmpls, 0.75)
            cv2.putText(display, f"Selected: {cards if cards else '(empty)'} | Press 1/2/3 to assign",
                       (ix, iy - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        
        # 状态栏
        cv2.putText(display, f"[{time_sec:.1f}s] Frame:{frame_idx}", 
                   (10, height - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        if paused:
            cv2.putText(display, "PAUSED", (width - 100, 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        cv2.imshow(window_name, display)
        
        # 按键
        wait_time = 30 if paused else int(1000/fps)
        key = cv2.waitKey(wait_time) & 0xFF
        
        if not paused and key == 255:
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
            else:
                paused = True
        
        if key == 27:  # ESC
            break
        elif key == 32:  # 空格
            paused = not paused
        elif key == ord('f') or key == ord('F'):
            new_pos = min(frame_idx + int(fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('b') or key == ord('B'):
            new_pos = max(frame_idx - int(fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('d') or key == ord('D'):
            new_pos = min(frame_idx + int(5*fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('a') or key == ord('A'):
            new_pos = max(frame_idx - int(5*fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('n') or key == ord('N'):
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('1') and current_rect:
            # 设为左出牌区
            ix = int(current_rect[0] * display_scale_x)
            iy = int(current_rect[1] * display_scale_y)
            iw = int(current_rect[2] * display_scale_x)
            ih = int(current_rect[3] * display_scale_y)
            regions['played_area_left'] = (ix, iy, iw, ih)
            print(f"  左出牌区 -> ({ix},{iy},{iw},{ih})")
            current_rect = None
        elif key == ord('2') and current_rect:
            # 设为右出牌区
            ix = int(current_rect[0] * display_scale_x)
            iy = int(current_rect[1] * display_scale_y)
            iw = int(current_rect[2] * display_scale_x)
            ih = int(current_rect[3] * display_scale_y)
            regions['played_area_right'] = (ix, iy, iw, ih)
            print(f"  右出牌区 -> ({ix},{iy},{iw},{ih})")
            current_rect = None
        elif key == ord('3') and current_rect:
            # 设为我的出牌区
            ix = int(current_rect[0] * display_scale_x)
            iy = int(current_rect[1] * display_scale_y)
            iw = int(current_rect[2] * display_scale_x)
            ih = int(current_rect[3] * display_scale_y)
            regions['played_area_bottom'] = (ix, iy, iw, ih)
            print(f"  我的出牌区 -> ({ix},{iy},{iw},{ih})")
            current_rect = None
        elif key == ord('4') and current_rect:
            # 设为左牌数
            ix = int(current_rect[0] * display_scale_x)
            iy = int(current_rect[1] * display_scale_y)
            iw = int(current_rect[2] * display_scale_x)
            ih = int(current_rect[3] * display_scale_y)
            regions['card_count_left'] = (ix, iy, iw, ih)
            print(f"  左牌数 -> ({ix},{iy},{iw},{ih})")
            current_rect = None
        elif key == ord('5') and current_rect:
            # 设为右牌数
            ix = int(current_rect[0] * display_scale_x)
            iy = int(current_rect[1] * display_scale_y)
            iw = int(current_rect[2] * display_scale_x)
            ih = int(current_rect[3] * display_scale_y)
            regions['card_count_right'] = (ix, iy, iw, ih)
            print(f"  右牌数 -> ({ix},{iy},{iw},{ih})")
            current_rect = None
        elif key == ord('s') or key == ord('S'):
            # 保存到配置（转换回参考分辨率坐标）
            for name, (rx, ry, rw, rh) in regions.items():
                orig = [int(rx/scale_x), int(ry/scale_y), int(rw/scale_x), int(rh/scale_y)]
                card_regions[name] = orig
            
            config['screen_reader']['card_regions'] = card_regions
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
            print(f"\n✓ 配置已保存!")
            for name in ['played_area_left', 'played_area_right', 'played_area_bottom',
                         'card_count_left', 'card_count_right']:
                if name in card_regions:
                    print(f"  {name}: {card_regions[name]}")
    
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
