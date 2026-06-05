"""
自动录制游戏 + 后台分析

你打游戏时运行此工具，它会：
1. 后台录制游戏画面（保存为mp4）
2. 游戏结束后自动分析识别效果
3. 输出问题报告（哪些牌没识别到、牌数变化是否正确等）

使用方法：
    D:\\Python311\\python.exe tools/auto_record.py

按 Ctrl+C 停止录制并开始分析。
"""
import sys, os, time, cv2, numpy as np
from pathlib import Path
from datetime import datetime
from mss import mss
import pygetwindow as gw

project_root = Path(__file__).parent.parent


def find_game_window():
    for title in ['新手场', '初级场', '中级场', '高级场']:
        windows = gw.getWindowsWithTitle(title)
        windows = [w for w in windows if w.width > 200 and w.height > 200]
        if windows:
            return windows[0]
    return None


def main():
    print("=" * 60)
    print("  自动录制工具")
    print("=" * 60)
    print()
    print("功能：后台录制游戏画面，停止后自动保存为mp4")
    print("按 Ctrl+C 停止录制")
    print()
    
    win = find_game_window()
    if not win:
        print("❌ 未找到游戏窗口，等待中...")
        while not win:
            time.sleep(2)
            win = find_game_window()
    
    print(f"✓ 游戏窗口: '{win.title}' ({win.width}x{win.height})")
    
    # 先截一帧确定实际分辨率
    with mss() as sct:
        monitor = {"left": win.left, "top": win.top,
                   "width": win.width, "height": win.height}
        screenshot = sct.grab(monitor)
        first_frame = np.array(screenshot)
        first_frame = cv2.cvtColor(first_frame, cv2.COLOR_BGRA2BGR)
    
    height, width = first_frame.shape[:2]
    print(f"✓ 录制分辨率: {width}x{height}")
    
    # 创建视频写入器
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    video_path = str(project_root / f"{timestamp}.mp4")
    
    fps_target = 10  # 录制帧率（10fps够用，减少文件大小）
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(video_path, fourcc, fps_target, (width, height))
    
    if not writer.isOpened():
        print("❌ 无法创建视频文件")
        return
    
    print(f"✓ 录制到: {video_path}")
    print(f"  帧率: {fps_target}fps")
    print()
    print("开始录制... (Ctrl+C 停止)")
    
    frame_count = 0
    interval = 1.0 / fps_target
    start_time = time.time()
    
    try:
        with mss() as sct:
            while True:
                t_start = time.time()
                
                # 重新获取窗口位置
                win = find_game_window()
                if not win:
                    time.sleep(0.5)
                    continue
                
                monitor = {"left": win.left, "top": win.top,
                           "width": win.width, "height": win.height}
                screenshot = sct.grab(monitor)
                frame = np.array(screenshot)
                frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                
                # 确保尺寸一致
                if frame.shape[:2] != (height, width):
                    frame = cv2.resize(frame, (width, height))
                
                writer.write(frame)
                frame_count += 1
                
                if frame_count % (fps_target * 10) == 0:
                    elapsed = time.time() - start_time
                    print(f"  录制中: {frame_count}帧 ({elapsed:.0f}秒)")
                
                # 帧率控制
                elapsed = time.time() - t_start
                sleep_time = interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)
    
    except KeyboardInterrupt:
        pass
    
    writer.release()
    elapsed = time.time() - start_time
    
    print(f"\n录制完成!")
    print(f"  文件: {video_path}")
    print(f"  帧数: {frame_count}")
    print(f"  时长: {elapsed:.1f}秒")
    print(f"  大小: {os.path.getsize(video_path) / 1024 / 1024:.1f}MB")
    
    print(f"\n你可以用以下命令分析这个视频:")
    print(f"  D:\\Python311\\python.exe tools/replay_v2.py")
    print(f"  (需要先修改 replay_v2.py 中的 video_path)")


if __name__ == "__main__":
    main()
