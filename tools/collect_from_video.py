"""
从视频中采集对手出牌区域的模板

播放视频，暂停在有出牌的帧，点击牌面数字区域标记。

操作：
    空格 - 暂停/继续
    A/D - 后退/前进5秒
    左右箭头 - 逐帧后退/前进
    点击牌面数字中心 → 按对应键标记
    R - 切换模板类型 (o=对手出牌 / p=我的出牌)
    ESC - 退出保存

使用方法：
    D:\\Python311\\python.exe tools/collect_from_video.py
"""
import sys, os, cv2, numpy as np
from pathlib import Path

project_root = Path(__file__).parent.parent

VALID_RANKS = ['3','4','5','6','7','8','9','T','J','Q','K','A','2','X','D']

KEY_MAP = {
    ord('3'): '3', ord('4'): '4', ord('5'): '5', ord('6'): '6',
    ord('7'): '7', ord('8'): '8', ord('9'): '9',
    ord('t'): 'T', ord('T'): 'T', ord('0'): 'T',
    ord('j'): 'J', ord('J'): 'J',
    ord('q'): 'Q', ord('Q'): 'Q',
    ord('k'): 'K', ord('K'): 'K',
    ord('a'): 'A', ord('A'): 'A', ord('1'): 'A',
    ord('2'): '2',
    ord('x'): 'X', ord('X'): 'X',
    ord('d'): 'D', ord('D'): 'D',
}

TEMPLATE_HALF_W = 14
TEMPLATE_HALF_H = 21

click_point = None
waiting_for_click = False

def mouse_callback(event, x, y, flags, param):
    global click_point, waiting_for_click
    if event == cv2.EVENT_LBUTTONDOWN and waiting_for_click:
        click_point = (x, y)
        waiting_for_click = False

def imwrite_unicode(path, img):
    ext = os.path.splitext(str(path))[1]
    _, encoded = cv2.imencode(ext, img)
    encoded.tofile(str(path))

def main():
    global click_point, waiting_for_click
    
    video_path = str(project_root / "20260514_121453.mp4")
    if not os.path.exists(video_path):
        print(f"视频不存在: {video_path}")
        return
    
    template_dir = str(project_root / "data" / "card_templates")
    os.makedirs(template_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print("=" * 60)
    print("  从视频中采集出牌区域模板")
    print("=" * 60)
    print(f"\n视频: {width}x{height}, {fps:.0f}fps, {total_frames}帧")
    print(f"\n操作说明:")
    print(f"  空格 = 暂停/播放")
    print(f"  F = 前进1秒")
    print(f"  B = 后退1秒")
    print(f"  D = 前进5秒")
    print(f"  A = 后退5秒")
    print(f"  N = 下一帧")
    print(f"  暂停后点击牌面数字中心 → 按键标记")
    print(f"  R = 切换前缀 (o=对手 / p=我的出牌)")
    print(f"  ESC = 退出")
    
    window_name = "Video - SPACE pause, click to mark"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, min(width, 1280), min(height, 720))
    cv2.setMouseCallback(window_name, mouse_callback)
    cv2.setWindowProperty(window_name, cv2.WND_PROP_TOPMOST, 1)
    
    display_w = min(width, 1280)
    display_h = min(height, 720)
    scale_x = width / display_w
    scale_y = height / display_h
    
    # 添加进度条
    def on_trackbar(pos):
        nonlocal frame_idx, frame
        cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
        ret, f = cap.read()
        if ret:
            frame = f
            frame_idx = pos
    
    cv2.createTrackbar("Frame", window_name, 0, total_frames - 1, on_trackbar)
    
    paused = True  # 开始时暂停
    frame_idx = 0
    frame = None
    prefix = 'o'  # 默认对手出牌模板
    saved_count = 0
    
    # 读第一帧
    ret, frame = cap.read()
    if not ret:
        print("无法读取视频")
        return
    
    print(f"\n当前前缀: {prefix} (对手出牌)")
    print("视频已暂停，拖动进度条或按F/B/D/A跳转，点击标记")
    
    while True:
        if frame is None:
            break
        
        # 显示
        display = frame.copy()
        
        # 状态信息
        time_sec = frame_idx / fps
        info = f"[{time_sec:.1f}s] Frame:{frame_idx} | Prefix:{prefix} | Saved:{saved_count}"
        cv2.putText(display, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        if paused:
            cv2.putText(display, "PAUSED - Click card number to mark", (10, 55),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 200, 255), 1)
        
        cv2.imshow(window_name, display)
        
        # 按键处理
        if paused:
            waiting_for_click = True
            key = cv2.waitKey(30) & 0xFF
        else:
            waiting_for_click = False
            key = cv2.waitKey(int(1000/fps)) & 0xFF
            # 播放下一帧
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
            else:
                paused = True
        
        # 处理点击（暂停时）
        if paused and click_point is not None:
            raw_x, raw_y = click_point
            img_x = int(raw_x * scale_x)
            img_y = int(raw_y * scale_y)
            click_point = None
            
            # 边界检查
            img_x = max(TEMPLATE_HALF_W, min(img_x, width - TEMPLATE_HALF_W))
            img_y = max(TEMPLATE_HALF_H, min(img_y, height - TEMPLATE_HALF_H))
            
            # 裁剪
            x1 = img_x - TEMPLATE_HALF_W
            y1 = img_y - TEMPLATE_HALF_H
            x2 = img_x + TEMPLATE_HALF_W
            y2 = img_y + TEMPLATE_HALF_H
            template = frame[y1:y2, x1:x2].copy()
            
            if template.size == 0:
                continue
            
            # 显示预览
            preview = cv2.resize(template, (template.shape[1]*5, template.shape[0]*5),
                               interpolation=cv2.INTER_NEAREST)
            cv2.namedWindow("Preview (5x)", cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
            cv2.setWindowProperty("Preview (5x)", cv2.WND_PROP_TOPMOST, 1)
            cv2.resizeWindow("Preview (5x)", template.shape[1]*6, template.shape[0]*6)
            cv2.imshow("Preview (5x)", preview)
            
            # 标记在画面上
            mark_display = frame.copy()
            cv2.rectangle(mark_display, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.circle(mark_display, (img_x, img_y), 3, (0, 0, 255), -1)
            cv2.putText(mark_display, "Press key: 3-9/T/J/Q/K/A/2/X/D, SPACE=skip",
                       (10, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.imshow(window_name, mark_display)
            
            # 等待标签
            while True:
                k = cv2.waitKey(0) & 0xFF
                if k == 27:
                    break
                elif k == 32:  # 空格跳过
                    print(f"  跳过")
                    break
                elif k in KEY_MAP:
                    label = KEY_MAP[k]
                    filename = f"{prefix}{label}.png"
                    filepath = os.path.join(template_dir, filename)
                    imwrite_unicode(filepath, template)
                    saved_count += 1
                    print(f"  ✓ {filename} ({template.shape[1]}x{template.shape[0]})")
                    
                    # 标记确认：在预览窗口显示标签
                    confirm = preview.copy()
                    cv2.putText(confirm, f"{prefix}{label}", (5, 25),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    cv2.imshow("Preview (5x)", confirm)
                    cv2.waitKey(500)  # 显示0.5秒确认
                    break
                else:
                    pass  # 忽略无效按键
            
            waiting_for_click = True
            continue
        
        # 按键处理
        if key == 27:  # ESC
            break
        elif key == 32:  # 空格
            paused = not paused
            if paused:
                print(f"\n暂停 [{time_sec:.1f}s]")
        elif key == ord('f') or key == ord('F'):  # F - 前进1秒
            new_pos = min(frame_idx + int(fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('b') or key == ord('B'):  # B - 后退1秒
            new_pos = max(frame_idx - int(fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('d') or key == ord('D'):  # D - 前进5秒
            new_pos = min(frame_idx + int(5 * fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('a') or key == ord('A'):  # A - 后退5秒
            new_pos = max(frame_idx - int(5 * fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('n') or key == ord('N'):  # N - 下一帧
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('.') or key == ord('>'):  # 逐帧前进
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord(',') or key == ord('<'):  # 逐帧后退
            new_pos = max(frame_idx - 1, 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", window_name, frame_idx)
        elif key == ord('r') or key == ord('R'):  # 切换前缀
            if prefix == 'o':
                prefix = 'p'
                print(f"  切换为: p (我的出牌模板)")
            else:
                prefix = 'o'
                print(f"  切换为: o (对手出牌模板)")
    
    cap.release()
    cv2.destroyAllWindows()
    
    # 汇总
    print(f"\n采集完成！共保存 {saved_count} 个模板")
    for p in ['o', 'p']:
        count = sum(1 for l in VALID_RANKS if os.path.exists(os.path.join(template_dir, f"{p}{l}.png")))
        print(f"  {p}前缀: {count}/15")


if __name__ == "__main__":
    main()
