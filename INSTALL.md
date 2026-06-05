# 安装说明

## 方式一：下载可执行文件（推荐，无需安装 Python）

### 1. 下载

前往 [Releases](https://github.com/lemonpopdo/jj_card_tracker/releases) 页面下载最新版本的 `JJ_CardTracker.zip`

### 2. 解压

解压到任意目录，例如 `D:\JJ_CardTracker\`

### 3. 运行

双击 `JJ_CardTracker.exe` 启动程序

### 4. 使用

1. 打开 JJ 斗地主游戏
2. 进入游戏对局
3. 记牌器自动识别并统计剩余牌数

---

## 方式二：从源码运行（需要 Python 环境）

### 1. 克隆仓库

```bash
git clone https://github.com/lemonpopdo/jj_card_tracker.git
cd jj_card_tracker
```

### 2. 安装依赖

**要求：Python 3.8+**

```bash
pip install -r requirements.txt
```

或手动安装：

```bash
pip install opencv-python numpy mss pygetwindow pyyaml PyQt5
```

### 3. 运行

```bash
python tools/card_tracker_live.py
```

---

## 系统要求

- **操作系统**：Windows 10/11（仅支持 Windows）
- **分辨率**：建议 1920x1080 或更高
- **游戏**：JJ 斗地主客户端
- **内存**：至少 4GB RAM
- **Python**（源码运行）：Python 3.8 及以上

---

## 依赖库版本

| 库 | 版本 | 用途 |
|---|---|---|
| opencv-python | >= 4.5.0 | 图像处理和模板匹配 |
| numpy | >= 1.21.0 | 数值计算 |
| mss | >= 6.1.0 | 快速屏幕截图 |
| pygetwindow | >= 0.0.9 | 窗口检测 |
| PyYAML | >= 6.0 | 配置文件解析 |
| PyQt5 | >= 5.15.0 | GUI 界面 |

---

## 常见问题

### Q1: 提示找不到游戏窗口？

**A:** 确保 JJ 斗地主已经打开，并且窗口标题包含"斗地主"字样。

### Q2: 识别不准确？

**A:** 可能需要重新采集模板：

1. 运行 `python tools/adjust_regions.py` 调整识别区域
2. 运行 `python tools/quick_template_collector.py` 重新采集手牌模板
3. 运行 `python tools/collect_from_video.py` 采集出牌区模板

### Q3: 悬浮窗位置不对？

**A:** 拖动悬浮窗到合适位置，下次启动会记住位置。

### Q4: 如何手动修正牌数？

**A:** 
- 左键点击数字：该牌剩余数 -1
- 右键点击数字：该牌剩余数 +1

### Q5: exe 文件被杀毒软件拦截？

**A:** 这是正常的误报（因为 PyInstaller 打包的 exe 常被误判）。可以：
- 添加到杀毒软件白名单
- 或者使用源码运行方式

### Q6: 程序卡顿/占用 CPU 高？

**A:** 
- 降低识别频率（修改配置文件中的 `fps` 参数）
- 关闭其他占用 CPU 的程序
- 确保游戏窗口完全可见（最小化会导致截图失败）

---

## 卸载

### 可执行文件版本

直接删除解压后的文件夹即可，程序不会在系统其他位置留下文件。

### Python 源码版本

```bash
pip uninstall opencv-python numpy mss pygetwindow pyyaml PyQt5
```

然后删除项目文件夹。

---

## 技术支持

- **问题反馈**：[GitHub Issues](https://github.com/lemonpopdo/jj_card_tracker/issues)
- **讨论交流**：[GitHub Discussions](https://github.com/lemonpopdo/jj_card_tracker/discussions)

---

## 开发者

如果你想修改代码或打包自己的版本：

### 打包为 exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name JJ_CardTracker tools/card_tracker_live.py
```

更详细的开发文档见 [DEVELOPMENT.md](DEVELOPMENT.md)
