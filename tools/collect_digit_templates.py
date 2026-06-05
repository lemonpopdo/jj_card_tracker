"""
从视频中采集数字模板（牌数显示）

操作：
- 拖动进度条/F/D跳转到能看到牌数的帧
- 鼠标拖动框选数字区域（左或右牌数）
- 按数字键 (0-9, 或先按1再按0-9来表示10-20) 标记
- 比如：先框选数字"17" → 按 1 然后按 7
- 每按一次数字键就保存一个模板
- ESC退出

更简单方式：直接按对应数字键
- 1-9 直接保存
- 双位数：按 - 切换"两位数模式"，再按两个数字 (如17 → - 1 7)
"""
import sys, os, cv2, numpy as np, yaml
from pathlib import Path

project_root = Path(__file__).parent.parent

def imwrite_unicode(path, img):
    ext = os.path.splitext(str(path))[1]
    _, encoded = cv2.imencode(ext, img)
    encoded.tofile(str(path))

# 鼠标状态
drawing = False
drag_start = (0, 0)
drag_end = (0, 0)
current_rect = None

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
        x1, y1 = min(drag_start[0], drag_end[0]), min(drag_start[1], drag_end[1])
        x2, y2 = max(drag_start[0], drag_end[0]), max(drag_start[1], drag_end[1])
        if x2 - x1 > 5 and y2 - y1 > 5:
            current_rect = (x1, y1, x2 - x1, y2 - y1)


def main():
    global current_rect, drawing, drag_start, drag_end
    
    video_path = str(project_root / "20260513_232547.mp4")
    
    # 数字模板保存目录
    digit_dir = project_root / "data" / "digit_templates"
    digit_dir.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print("=" * 60)
    print("  数字模板采集工具")
    print("=" * 60)
    print(f"视频: {width}x{height}, {fps:.0f}fps")
    print()
    print("操作：")
    print("  F/D = 前进1秒/5秒, B/A = 后退1秒/5秒")
    print("  空格 = 暂停/播放")
    print("  鼠标拖动 = 框选数字区域")
    print("  按键 0-9 = 保存为对应数字 (如框选'5'后按5)")
    print("  双位数: 输入 'tens' 模式, 例如要标记17:")
    print("    按 T 进入双位数模式, 然后按 1, 然后按 7")
    print("  L = 切换为左牌数模板 (dl前缀)")
    print("  R = 切换为右牌数模板 (dr前缀)")
    print("  ESC = 退出")
    print()
    
    # 显示已有模板
    for prefix_name, prefix in [("左(dl)", "dl"), ("右(dr)", "dr"), ("通用(d)", "d")]:
        existing = sorted([int(f.stem[len(prefix):]) for f in digit_dir.glob(f"{prefix}[0-9]*.png") 
                          if f.stem[len(prefix):].isdigit()])
        if existing:
            print(f"  已有{prefix_name}: {existing}")
    
    missing_l = [n for n in range(0, 21) if not (digit_dir / f"dl{n:02d}.png").exists()]
    missing_r = [n for n in range(0, 21) if not (digit_dir / f"dr{n:02d}.png").exists()]
    print(f"  左缺少: {missing_l}")
    print(f"  右缺少: {missing_r}")
    
    win_name = "Digit Collector"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win_name, min(width, 1280), min(height, 720))
    cv2.setMouseCallback(win_name, mouse_callback)
    cv2.setWindowProperty(win_name, cv2.WND_PROP_TOPMOST, 1)
    
    def on_trackbar(pos):
        nonlocal frame_idx, frame
        cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
        ret, f = cap.read()
        if ret:
            frame = f
            frame_idx = pos
    cv2.createTrackbar("Frame", win_name, 0, total_frames - 1, on_trackbar)
    
    display_w = min(width, 1280)
    display_h = min(height, 720)
    scale_x = width / display_w
    scale_y = height / display_h
    
    paused = True
    frame_idx = 0
    saved_count = 0
    tens_mode = False  # 双位数模式
    tens_digit = -1     # 第一位
    side_prefix = "dl"  # 默认左牌数模板
    
    ret, frame = cap.read()
    
    print(f"\n当前前缀: {side_prefix} (左牌数)")
    
    while True:
        if frame is None:
            break
        
        display = frame.copy()
        time_sec = frame_idx / fps
        
        # 显示状态
        info = f"[{time_sec:.1f}s] Saved:{saved_count} Prefix:{side_prefix}"
        if tens_mode:
            if tens_digit < 0:
                info += " [TENS - press 1st digit]"
            else:
                info += f" [TENS:{tens_digit}_ - press 2nd]"
        cv2.putText(display, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # 绘制框选
        if drawing:
            x1, y1 = min(drag_start[0], drag_end[0]), min(drag_start[1], drag_end[1])
            x2, y2 = max(drag_start[0], drag_end[0]), max(drag_start[1], drag_end[1])
            ix1, iy1 = int(x1*scale_x), int(y1*scale_y)
            ix2, iy2 = int(x2*scale_x), int(y2*scale_y)
            cv2.rectangle(display, (ix1, iy1), (ix2, iy2), (0, 255, 255), 2)
        
        if current_rect and not drawing:
            rx, ry, rw, rh = current_rect
            ix, iy = int(rx*scale_x), int(ry*scale_y)
            iw, ih = int(rw*scale_x), int(rh*scale_y)
            cv2.rectangle(display, (ix, iy), (ix+iw, iy+ih), (0, 255, 0), 3)
            cv2.putText(display, "Selected - press 0-9 or T for tens", 
                       (ix, iy-8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # 显示放大预览
            crop = frame[iy:iy+ih, ix:ix+iw]
            if crop.size > 0:
                preview = cv2.resize(crop, (crop.shape[1]*5, crop.shape[0]*5),
                                   interpolation=cv2.INTER_NEAREST)
                cv2.imshow("Preview", preview)
        
        if paused:
            cv2.putText(display, "PAUSED", (width-100, 25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        cv2.imshow(win_name, display)
        
        wait = 30 if paused else int(1000/fps)
        key = cv2.waitKey(wait) & 0xFF
        
        if not paused and key == 255:
            ret, frame = cap.read()
            if ret:
                frame_idx += 1
                cv2.setTrackbarPos("Frame", win_name, frame_idx)
            else:
                paused = True
        
        if key == 27:
            break
        elif key == 32:
            paused = not paused
        elif key == ord('f') or key == ord('F'):
            new_pos = min(frame_idx + int(fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", win_name, frame_idx)
        elif key == ord('b') or key == ord('B'):
            new_pos = max(frame_idx - int(fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", win_name, frame_idx)
        elif key == ord('d') or key == ord('D'):
            new_pos = min(frame_idx + int(5*fps), total_frames - 1)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", win_name, frame_idx)
        elif key == ord('a') or key == ord('A'):
            new_pos = max(frame_idx - int(5*fps), 0)
            cap.set(cv2.CAP_PROP_POS_FRAMES, new_pos)
            ret, frame = cap.read()
            if ret:
                frame_idx = new_pos
                cv2.setTrackbarPos("Frame", win_name, frame_idx)
        elif key == ord('t') or key == ord('T'):
            # 进入双位数模式
            tens_mode = True
            tens_digit = -1
            print("→ 双位数模式: 请先按第一位")
        elif key == ord('l') or key == ord('L'):
            side_prefix = "dl"
            print(f"→ 切换为: dl (左牌数)")
        elif key == ord('r') or key == ord('R'):
            side_prefix = "dr"
            print(f"→ 切换为: dr (右牌数)")
        elif current_rect and ord('0') <= key <= ord('9'):
            digit = key - ord('0')
            
            if tens_mode:
                if tens_digit < 0:
                    # 第一位
                    tens_digit = digit
                    print(f"  双位数第一位: {tens_digit}")
                else:
                    # 第二位 - 保存为双位数
                    full_num = tens_digit * 10 + digit
                    rx, ry, rw, rh = current_rect
                    ix, iy = int(rx*scale_x), int(ry*scale_y)
                    iw, ih = int(rw*scale_x), int(rh*scale_y)
                    crop = frame[iy:iy+ih, ix:ix+iw]
                    
                    filename = f"{side_prefix}{full_num:02d}.png"
                    filepath = digit_dir / filename
                    imwrite_unicode(str(filepath), crop)
                    saved_count += 1
                    print(f"  ✓ 保存: {filename} ({iw}x{ih})")
                    
                    tens_mode = False
                    tens_digit = -1
            else:
                # 单位数
                rx, ry, rw, rh = current_rect
                ix, iy = int(rx*scale_x), int(ry*scale_y)
                iw, ih = int(rw*scale_x), int(rh*scale_y)
                crop = frame[iy:iy+ih, ix:ix+iw]
                
                filename = f"{side_prefix}{digit:02d}.png"
                filepath = digit_dir / filename
                imwrite_unicode(str(filepath), crop)
                saved_count += 1
                print(f"  ✓ 保存: {filename} ({iw}x{ih})")
    
    cap.release()
    cv2.destroyAllWindows()
    
    # 列出已采集
    print(f"\n采集完成! 共保存 {saved_count} 个模板")
    existing = sorted([f.stem for f in digit_dir.glob("d*.png")])
    print(f"已有数字模板: {existing}")


if __name__ == "__main__":
    main()
