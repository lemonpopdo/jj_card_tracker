"""
视频回放V2 - 修复播放速度 + 优化识别性能

改进：
1. 按实际fps播放（正常速度）
2. 灰度匹配（不受红黑颜色影响）
3. 只在画面变化时做识别（帧间差异检测）
4. 减少模板缩放次数
"""
import sys, os, cv2, numpy as np, yaml, time
from pathlib import Path
from collections import Counter

project_root = Path(__file__).parent.parent

def imread_unicode(path):
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def load_all_templates(template_dir):
    """加载所有模板，转为灰度缓存"""
    templates = {'hand': {}, 'mine': {}, 'other': {}}
    for label in '3456789TJQKA2XD':
        for prefix, key in [('c','hand'), ('p','mine'), ('o','other')]:
            path = os.path.join(template_dir, f'{prefix}{label}.png')
            if os.path.exists(path):
                img = imread_unicode(path)
                if img is not None:
                    # 直接存灰度版本，避免每次转换
                    templates[key][label] = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return templates

def find_cards_fast(gray_region, templates_gray, confidence=0.75, min_distance=28):
    """
    快速识别 - 输入已经是灰度图，模板也是灰度
    同位置只保留最高置信度
    """
    s_h, s_w = gray_region.shape[:2]
    all_matches = []
    
    for label, gt in templates_gray.items():
        if gt.shape[0] >= s_h or gt.shape[1] >= s_w:
            continue
        result = cv2.matchTemplate(gray_region, gt, cv2.TM_CCOEFF_NORMED)
        locs = np.where(result >= confidence)
        for pt in zip(locs[1], locs[0]):
            all_matches.append((label, pt[0], pt[1], float(result[pt[1], pt[0]])))
    
    if not all_matches:
        return ""
    
    # 同位置只保留最高置信度
    all_matches.sort(key=lambda m: m[3], reverse=True)
    filtered = []
    for label, px, py, conf in all_matches:
        if all(abs(px-fx) > min_distance or abs(py-fy) > min_distance for _, fx, fy, _ in filtered):
            filtered.append((label, px, py, conf))
    
    return ''.join([m[0] for m in filtered])

def sort_cards(s):
    order = 'DX2AKQJT9876543'
    return ''.join(sorted(s, key=lambda c: order.index(c) if c in order else 99))

def cards_diff(before, after):
    c_before = Counter(before)
    c_after = Counter(after)
    diff = c_before - c_after
    return ''.join(diff.elements())

def region_changed(gray1, gray2, threshold=12):
    """快速检测区域是否有变化"""
    if gray1 is None or gray2 is None:
        return True
    if gray1.shape != gray2.shape:
        return True
    diff = cv2.absdiff(gray1, gray2)
    return np.mean(diff) > threshold


def main():
    video_path = str(project_root / "20260514_121453.mp4")
    template_dir = str(project_root / "data" / "card_templates")
    
    templates = load_all_templates(template_dir)
    print(f"模板: hand={len(templates['hand'])}, mine={len(templates['mine'])}, other={len(templates['other'])}")
    
    with open(str(project_root / "config" / "default_config.yaml"), 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    card_regions = config['screen_reader']['card_regions']
    ref_res = config['screen_reader'].get('reference_resolution', [1314, 824])
    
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
    
    regions = {}
    for name in ['player_hand', 'played_area_bottom', 'played_area_left', 'played_area_right']:
        if name in card_regions:
            regions[name] = scale_region(name)
    
    print(f"视频: {width}x{height}, {fps:.0f}fps, {total_frames}帧, {total_frames/fps:.1f}s")
    
    # 窗口
    win_name = "Replay V2"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, min(width, 1280), min(height, 720))
    cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)
    
    # 状态
    FULL_DECK = Counter({'3':4,'4':4,'5':4,'6':4,'7':4,'8':4,'9':4,
                         'T':4,'J':4,'Q':4,'K':4,'A':4,'2':4,'X':1,'D':1})
    remaining = Counter(FULL_DECK)
    game_started = False
    last_stable_hand = ""
    last_stable_count = 0
    hand_buffer = []
    
    my_plays = []
    left_plays = []
    right_plays = []
    
    # 上一帧各区域灰度（用于变化检测）
    prev_grays = {name: None for name in regions}
    prev_left_cards = ""
    prev_right_cards = ""
    
    # 当前识别结果
    cur_hand = ""
    cur_bottom = ""
    cur_left = ""
    cur_right = ""
    info_text = "Waiting..."
    
    paused = False
    frame_idx = 0
    frame_delay = int(1000 / fps)  # 正常播放速度的延迟(ms)
    
    print(f"播放中 (正常速度 {fps:.0f}fps, delay={frame_delay}ms)")
    print("空格=暂停 D=快进5s A=后退5s ESC=退出")
    
    while True:
        t_start = time.time()
        
        if not paused:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
        else:
            if frame is None:
                break
        
        time_sec = frame_idx / fps
        
        # === 识别（只在非暂停时，且每3帧做一次）===
        if not paused and frame_idx % 3 == 0:
            # 提取各区域灰度
            region_grays = {}
            for name, (rx, ry, rw, rh) in regions.items():
                region_grays[name] = cv2.cvtColor(frame[ry:ry+rh, rx:rx+rw], cv2.COLOR_BGR2GRAY)
            
            # 手牌：每次都识别（用于差异检测）
            cur_hand = find_cards_fast(region_grays['player_hand'], templates['hand'], 0.80)
            
            # 出牌区域：只在变化时识别（性能优化）
            if region_changed(prev_grays.get('played_area_bottom'), region_grays.get('played_area_bottom'), 8):
                cur_bottom = find_cards_fast(region_grays['played_area_bottom'], templates['mine'], 0.75)
            
            if region_changed(prev_grays.get('played_area_left'), region_grays.get('played_area_left'), 8):
                cur_left = find_cards_fast(region_grays['played_area_left'], templates['other'], 0.75)
            
            if region_changed(prev_grays.get('played_area_right'), region_grays.get('played_area_right'), 8):
                cur_right = find_cards_fast(region_grays['played_area_right'], templates['other'], 0.75)
            
            # 更新prev
            prev_grays = region_grays
            
            # === 记牌逻辑 ===
            hand_sorted = sort_cards(cur_hand)
            hand_buffer.append(hand_sorted)
            if len(hand_buffer) > 4:
                hand_buffer.pop(0)
            hand_stable = len(hand_buffer) >= 4 and len(set(hand_buffer)) == 1
            
            # 游戏开始
            if not game_started and hand_stable and len(cur_hand) >= 17:
                game_started = True
                last_stable_hand = hand_sorted
                last_stable_count = len(cur_hand)
                for c in cur_hand:
                    remaining[c] -= 1
                info_text = f"START! Hand({last_stable_count})"
            
            # 我出牌
            if game_started and hand_stable and len(cur_hand) < last_stable_count:
                diff = cards_diff(last_stable_hand, hand_sorted)
                if diff and 1 <= len(diff) <= 8:
                    sd = sort_cards(diff)
                    my_plays.append(sd)
                    info_text = f"Me: {sd}"
                last_stable_hand = hand_sorted
                last_stable_count = len(cur_hand)
            elif game_started and hand_stable:
                last_stable_hand = hand_sorted
                last_stable_count = len(cur_hand)
            
            # 对手出牌（从空变为有牌）
            if game_started:
                if cur_left and cur_left != prev_left_cards and not prev_left_cards:
                    sl = sort_cards(cur_left)
                    left_plays.append(sl)
                    for c in cur_left:
                        if remaining[c] > 0:
                            remaining[c] -= 1
                    info_text = f"Left: {sl}"
                if not cur_left:
                    prev_left_cards = ""
                else:
                    prev_left_cards = cur_left
                
                if cur_right and cur_right != prev_right_cards and not prev_right_cards:
                    sr = sort_cards(cur_right)
                    right_plays.append(sr)
                    for c in cur_right:
                        if remaining[c] > 0:
                            remaining[c] -= 1
                    info_text = f"Right: {sr}"
                if not cur_right:
                    prev_right_cards = ""
                else:
                    prev_right_cards = cur_right
        
        # === 绘制 ===
        display = frame.copy()
        
        # 区域框
        for name, (rx, ry, rw, rh) in regions.items():
            color = {'player_hand':(0,255,0), 'played_area_bottom':(0,255,255),
                     'played_area_left':(255,100,100), 'played_area_right':(100,100,255)}.get(name,(200,200,200))
            cv2.rectangle(display, (rx, ry), (rx+rw, ry+rh), color, 1)
        
        # 信息显示
        y = 22
        cv2.putText(display, f"Hand({len(cur_hand)}): {sort_cards(cur_hand)}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 1)
        y += 20
        if cur_bottom:
            cv2.putText(display, f"MyPlay: {sort_cards(cur_bottom)}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,255,255), 1)
        y += 18
        if cur_left:
            cv2.putText(display, f"Left: {sort_cards(cur_left)}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255,100,100), 1)
        y += 18
        if cur_right:
            cv2.putText(display, f"Right: {sort_cards(cur_right)}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (100,100,255), 1)
        y += 22
        
        cv2.putText(display, info_text, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0,200,255), 2)
        y += 22
        
        # 出牌历史
        if my_plays:
            cv2.putText(display, f"Me: {' '.join(my_plays[-5:])}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100,255,100), 1)
        y += 16
        if left_plays:
            cv2.putText(display, f"L: {' '.join(left_plays[-5:])}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150,150,255), 1)
        y += 16
        if right_plays:
            cv2.putText(display, f"R: {' '.join(right_plays[-5:])}", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255,150,150), 1)
        y += 16
        
        if game_started:
            cv2.putText(display, f"Remain({sum(remaining.values())})", (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180,180,180), 1)
        
        # 时间
        cv2.putText(display, f"{time_sec:.1f}s", (width-80, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
        if paused:
            cv2.putText(display, "PAUSED", (width//2-40, height//2), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
        
        cv2.imshow(win_name, display)
        
        # 按键 + 帧率控制
        elapsed_ms = int((time.time() - t_start) * 1000)
        wait = max(1, frame_delay - elapsed_ms) if not paused else 30
        key = cv2.waitKey(wait) & 0xFF
        
        if key == 27:
            break
        elif key == 32:
            paused = not paused
        elif key == ord('d') or key == ord('D'):
            new_pos = min(frame_idx + int(5*fps), total_frames-1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            frame_idx = new_pos
            ret, frame = cap.read()
        elif key == ord('a') or key == ord('A'):
            new_pos = max(frame_idx - int(5*fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            frame_idx = new_pos
            ret, frame = cap.read()
    
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n=== 结果 ===")
    print(f"Me({len(my_plays)}): {' '.join(my_plays)}")
    print(f"Left({len(left_plays)}): {' '.join(left_plays)}")
    print(f"Right({len(right_plays)}): {' '.join(right_plays)}")
    print(f"Remain: {sum(remaining.values())}")


if __name__ == "__main__":
    main()
