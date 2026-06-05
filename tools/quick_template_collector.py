"""
JJ斗地主快速模板采集工具 (GUI版)

操作流程：
1. 打开JJ斗地主，进入一局游戏（确保有手牌）
2. 运行本工具
3. 工具截取游戏画面
4. 在弹出的窗口中：
   - 用鼠标点击牌面左上角的数字区域中心
   - 然后按对应的键盘键输入标签
   - 按键：3-9对应数字，T=10，J/Q/K/A/2，X=小王，D=大王
   - 按 ESC 退出并保存
   - 按 R 重新截图
   - 按 U 撤销上一个标记

使用方法：
    D:\\Python311\\python.exe tools/quick_template_collector.py
"""

import sys
import os
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import cv2
import numpy as np
from mss import mss
import pygetwindow as gw
import yaml


# ============ 配置 ============
VALID_RANKS = ['3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A', '2', 'X', 'D']

# 模板裁剪尺寸（从点击位置向四周扩展）
TEMPLATE_HALF_W = 14   # 半宽
TEMPLATE_HALF_H = 21   # 半高
# 最终模板大小约 28x42

# 键盘映射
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


def imwrite_unicode(path, img):
    """写入含中文路径的图片"""
    ext = os.path.splitext(path)[1]
    result, encoded = cv2.imencode(ext, img)
    if result:
        encoded.tofile(path)
        return True
    return False


def find_game_window():
    """查找游戏窗口"""
    possible_titles = ["新手场", "初级场", "中级场", "高级场", "JJ斗地主"]
    for title in possible_titles:
        windows = gw.getWindowsWithTitle(title)
        windows = [w for w in windows if w.width > 200 and w.height > 200]
        if windows:
            return windows[0]
    return None


def capture_window(win):
    """截取整个游戏窗口（物理像素）"""
    with mss() as sct:
        monitor = {"left": win.left, "top": win.top,
                   "width": win.width, "height": win.height}
        screenshot = sct.grab(monitor)
        img = np.array(screenshot)
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)


# 全局变量用于鼠标回调
click_point = None
waiting_for_click = False


def mouse_callback(event, x, y, flags, param):
    """鼠标点击回调"""
    global click_point, waiting_for_click
    if event == cv2.EVENT_LBUTTONDOWN and waiting_for_click:
        click_point = (x, y)
        waiting_for_click = False


def main():
    global click_point, waiting_for_click
    
    print("=" * 60)
    print("  JJ斗地主快速模板采集工具")
    print("=" * 60)
    print()
    print("操作说明：")
    print("  1. 在弹出的窗口中，点击牌面左上角数字区域的中心")
    print("  2. 然后按键盘对应键确认标签")
    print("  3. 重复直到采集完所有需要的点数")
    print()
    print("按键说明：")
    print("  3-9: 数字牌    T/0: 10    J/Q/K/A/2: 字母牌")
    print("  X: 小王    D: 大王")
    print("  U: 撤销上一个    R: 重新截图    ESC: 退出")
    print()
    
    # 查找游戏窗口
    win = find_game_window()
    if not win:
        print("❌ 未找到游戏窗口！请确保JJ斗地主已打开并进入游戏")
        input("按回车退出...")
        return
    
    print(f"✓ 游戏窗口: '{win.title}' ({win.width}x{win.height})")
    
    # 模板目录
    template_dir = str(project_root / "data" / "card_templates")
    os.makedirs(template_dir, exist_ok=True)
    
    # 选择模板类型
    print("\n选择要采集的模板类型：")
    print("  1. 手牌模板 (c前缀) - 自己手牌区域")
    print("  2. 对手出牌模板 (o前缀) - 左右对手出牌区域")
    print("  3. 我的出牌模板 (p前缀) - 自己出牌区域")
    
    choice = input("\n请选择 (1/2/3，默认1): ").strip()
    if choice == '2':
        prefix = 'o'
        print("→ 采集对手出牌模板 (o前缀)")
    elif choice == '3':
        prefix = 'p'
        print("→ 采集我的出牌模板 (p前缀)")
    else:
        prefix = 'c'
        print("→ 采集手牌模板 (c前缀)")
    
    # 截图
    print("正在截图...")
    full_img = capture_window(win)
    print(f"✓ 截图尺寸: {full_img.shape[1]}x{full_img.shape[0]}")
    
    # 创建窗口
    window_name = "Template Collector - Click card number, then press key"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    # 设置窗口大小（适应屏幕）
    display_w = min(full_img.shape[1], 1400)
    display_h = min(full_img.shape[0], 850)
    cv2.resizeWindow(window_name, display_w, display_h)
    cv2.setMouseCallback(window_name, mouse_callback)
    
    # 计算显示缩放比例（窗口显示可能缩放了图像）
    # OpenCV WINDOW_NORMAL会自动缩放，鼠标坐标是相对于显示的
    # 我们需要将鼠标坐标映射回原图坐标
    scale_x = full_img.shape[1] / display_w
    scale_y = full_img.shape[0] / display_h
    
    # 标记记录
    marked_points = []  # [(x, y, label, template_img), ...]
    saved_count = 0
    
    # 检查已有模板
    existing = []
    for label in VALID_RANKS:
        if os.path.exists(os.path.join(template_dir, f"{prefix}{label}.png")):
            existing.append(label)
    if existing:
        print(f"已有模板: {' '.join(existing)}")
    
    missing = [r for r in VALID_RANKS if r not in existing]
    if missing:
        print(f"需要采集: {' '.join(missing)}")
    
    print("\n开始采集，请在窗口中点击牌面数字区域...")
    
    while True:
        # 准备显示图像
        display = full_img.copy()
        
        # 绘制已标记的点
        for px, py, label, _ in marked_points:
            cv2.circle(display, (px, py), 3, (0, 0, 255), -1)
            cv2.rectangle(display, 
                         (px - TEMPLATE_HALF_W, py - TEMPLATE_HALF_H),
                         (px + TEMPLATE_HALF_W, py + TEMPLATE_HALF_H),
                         (0, 255, 0), 1)
            cv2.putText(display, label, (px - 5, py - TEMPLATE_HALF_H - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # 显示状态信息
        status = f"Saved: {saved_count} | Click on card number area, then press label key"
        cv2.putText(display, status, (10, full_img.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        cv2.imshow(window_name, display)
        
        # 等待点击
        waiting_for_click = True
        click_point = None
        
        while waiting_for_click:
            key = cv2.waitKey(50) & 0xFF
            
            if key == 27:  # ESC
                waiting_for_click = False
                print("\n退出采集")
                cv2.destroyAllWindows()
                goto_summary(template_dir)
                return
            elif key == ord('r') or key == ord('R'):
                # 重新截图
                waiting_for_click = False
                print("\n重新截图...")
                full_img = capture_window(win)
                print(f"✓ 截图更新: {full_img.shape[1]}x{full_img.shape[0]}")
                marked_points = []
                break
            elif key == ord('u') or key == ord('U'):
                # 撤销
                if marked_points:
                    removed = marked_points.pop()
                    print(f"  撤销: {removed[2]}")
                waiting_for_click = False
                break
        
        if click_point is None:
            continue
        
        # 将显示坐标映射回原图坐标
        raw_x, raw_y = click_point
        img_x = int(raw_x * scale_x)
        img_y = int(raw_y * scale_y)
        
        # 边界检查
        img_x = max(TEMPLATE_HALF_W, min(img_x, full_img.shape[1] - TEMPLATE_HALF_W))
        img_y = max(TEMPLATE_HALF_H, min(img_y, full_img.shape[0] - TEMPLATE_HALF_H))
        
        # 裁剪模板区域
        x1 = img_x - TEMPLATE_HALF_W
        y1 = img_y - TEMPLATE_HALF_H
        x2 = img_x + TEMPLATE_HALF_W
        y2 = img_y + TEMPLATE_HALF_H
        
        template = full_img[y1:y2, x1:x2].copy()
        
        if template.size == 0:
            print("  ⚠ 裁剪区域无效")
            continue
        
        # 显示裁剪预览
        preview = cv2.resize(template, (template.shape[1] * 4, template.shape[0] * 4),
                           interpolation=cv2.INTER_NEAREST)
        cv2.imshow("Preview (4x)", preview)
        
        # 在主图上标记点击位置
        temp_display = full_img.copy()
        cv2.circle(temp_display, (img_x, img_y), 5, (0, 0, 255), -1)
        cv2.rectangle(temp_display, (x1, y1), (x2, y2), (0, 255, 255), 2)
        for px, py, label, _ in marked_points:
            cv2.circle(temp_display, (px, py), 3, (0, 0, 255), -1)
            cv2.putText(temp_display, label, (px - 5, py - TEMPLATE_HALF_H - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        cv2.putText(temp_display, "Press label key (3-9,T,J,Q,K,A,2,X,D) or SPACE to skip",
                   (10, full_img.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.imshow(window_name, temp_display)
        
        # 等待标签按键
        print(f"  点击位置: ({img_x}, {img_y}) - 请按键输入标签...")
        
        while True:
            key = cv2.waitKey(0) & 0xFF
            
            if key == 27:  # ESC
                print("\n退出采集")
                cv2.destroyAllWindows()
                goto_summary(template_dir)
                return
            elif key == 32:  # 空格跳过
                print("  跳过")
                break
            elif key in KEY_MAP:
                label = KEY_MAP[key]
                
                # 保存模板
                filename = f"{prefix}{label}.png"
                filepath = os.path.join(template_dir, filename)
                imwrite_unicode(filepath, template)
                
                marked_points.append((img_x, img_y, label, template))
                saved_count += 1
                print(f"  ✓ -> {label} (saved: {filename}, {template.shape[1]}x{template.shape[0]})")
                
                # 检查是否全部采集完
                all_done = all(
                    os.path.exists(os.path.join(template_dir, f"{prefix}{r}.png"))
                    for r in VALID_RANKS
                )
                if all_done:
                    print("\n🎉 所有15种点数的模板已采集完成！")
                break
            else:
                print(f"  ? 无效按键，请按: 3-9/T/J/Q/K/A/2/X/D 或空格跳过")
    
    cv2.destroyAllWindows()
    goto_summary(template_dir, prefix)


def goto_summary(template_dir, prefix='c'):
    """显示采集汇总"""
    print("\n" + "=" * 60)
    print(f"  采集汇总 (前缀: {prefix})")
    print("=" * 60)
    
    all_templates = []
    for label in VALID_RANKS:
        path = os.path.join(template_dir, f"{prefix}{label}.png")
        if os.path.exists(path):
            all_templates.append(label)
    
    print(f"\n已有模板: {len(all_templates)}/{len(VALID_RANKS)}")
    if all_templates:
        print(f"已采集: {' '.join(all_templates)}")
    
    missing = [r for r in VALID_RANKS if r not in all_templates]
    if missing:
        print(f"缺少: {' '.join(missing)}")
        print("\n提示：再次运行本工具可以继续采集缺少的模板")
    else:
        print("\n🎉 所有模板已就绪！")
    
    input("\n按回车退出...")


if __name__ == "__main__":
    main()
