# JJ斗地主记牌器

> ⚠️ **本项目仅供学习和研究使用，请勿用于任何商业目的或违反游戏服务条款的行为。**

基于 OpenCV 模板匹配的实时记牌器，自动识别游戏画面中的牌面信息，帮助玩家记录已出的牌和剩余牌。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.5+-green.svg)](https://opencv.org/)

## 📥 快速开始

### 方式一：下载可执行文件（推荐）

1. 前往 [Releases](https://github.com/lemonpopdo/jj_card_tracker/releases) 下载 `JJ_CardTracker.zip`
2. 解压到任意目录
3. 运行 `JJ_CardTracker.exe`
4. 打开 JJ 斗地主，进入对局

### 方式二：从源码运行

```bash
git clone https://github.com/lemonpopdo/jj_card_tracker.git
cd jj_card_tracker
pip install -r requirements.txt
python tools/card_tracker_live.py
```

详细安装说明见 [INSTALL.md](INSTALL.md)

## ⚠️ 免责声明

- **学习目的**：本项目旨在展示计算机视觉、模板匹配、实时图像识别等技术的实际应用，仅用于技术学习和研究。
- **禁止滥用**：使用本软件可能违反游戏服务条款，可能导致账号封禁等后果。使用者需自行承担所有风险和责任。
- **责任声明**：作者不对使用本软件造成的任何直接或间接损失负责。
- **合法使用**：使用者应确保在其所在地区使用本软件是合法的，并遵守当地法律法规。

详见 [LICENSE](LICENSE) 文件。

## 功能

- **实时手牌识别** — 自动识别自己的手牌
- **出牌检测** — 通过手牌变化自动检测自己出了什么牌
- **对手出牌识别** — 识别左右对手出牌区域的牌面
- **剩余牌统计** — 实时显示每种牌的剩余数量（颜色编码）
- **牌型校验** — 自动校验识别结果是否为合法牌型，不合法的尝试纠正
- **牌数追踪** — 识别对手剩余牌数变化
- **手动调整** — 左键-1/右键+1 手动修正剩余牌数
- **手动输入** — 输入框手动记录对手出牌
- **出牌历史** — 显示上家和下家的出牌记录
- **日志保存** — 每局自动保存识别日志

## 快速开始

### 方式一：直接运行exe（推荐）

1. 解压 `dist/JJ_CardTracker/` 文件夹
2. 双击 `JJ_CardTracker.exe`
3. 打开JJ斗地主，进入游戏
4. 记牌器自动开始工作

### 方式二：Python脚本运行

需要 Python 3.11 + 依赖库：

```bash
pip install opencv-python numpy mss pygetwindow pyyaml PyQt5
```

运行：

```bash
python tools/card_tracker_live.py
```

## 操作说明

### 悬浮窗

- **拖动** — 按住空白区域拖动窗口
- **左键点数字** — 该牌剩余数-1
- **右键点数字** — 该牌剩余数+1
- **F3** — 重置（新一局）
- **ESC** — 退出

### 颜色含义

- 🔵 蓝色 — 剩余3-4张
- 🟠 橙色 — 剩余2张
- 🔴 红色 — 剩余1张
- ⚫ 灰色 — 已出完

### 按钮

- **启动/停止** — 控制识别线程
- **重置** — 清空所有记录，开始新一局
- **退出** — 关闭程序
- **上家/下家** — 配合输入框手动记录对手出牌

### 手动输入格式

在输入框中输入牌面字符，点击"上家"或"下家"按钮：

- 数字：`3` `4` `5` `6` `7` `8` `9`
- 字母：`T`(10) `J` `Q` `K` `A` `2`
- 王：`X`(小王) `D`(大王)
- 示例：`KK` 表示对K，`34567` 表示顺子

## 项目结构

```
jj_card_tracker/
├── tools/
│   ├── card_tracker_live.py      # 主程序（实时记牌器）
│   ├── card_types.py             # 牌型校验和纠正
│   ├── quick_template_collector.py  # 从游戏截图采集模板
│   ├── collect_from_video.py     # 从视频采集模板
│   ├── collect_digit_templates.py   # 采集数字模板
│   ├── adjust_regions.py         # 调整识别区域
│   ├── auto_record.py            # 自动录制游戏
│   └── replay_v2.py              # 视频回放+识别验证
├── data/
│   ├── card_templates/           # 牌面模板（c/o/p前缀）
│   └── digit_templates/          # 数字模板（dl/dr前缀）
├── config/
│   └── default_config.yaml       # 区域坐标配置
├── dist/
│   └── JJ_CardTracker/           # 打包好的exe
└── README.md
```

## 模板说明

### 牌面模板 (`data/card_templates/`)

| 前缀 | 用途 | 说明 |
|------|------|------|
| `c` | 手牌区域 | 自己手牌的数字模板 |
| `o` | 对手出牌区域 | 左右对手出牌的数字模板 |
| `p` | 我的出牌区域 | 自己出牌区的数字模板 |

命名格式：`{前缀}{点数}.png`，如 `cK.png`、`o7.png`

### 数字模板 (`data/digit_templates/`)

| 前缀 | 用途 |
|------|------|
| `dl` | 左边牌数数字 |
| `dr` | 右边牌数数字 |

命名格式：`{前缀}{数字}.png`，如 `dl17.png`、`dr10.png`

## 配置文件

`config/default_config.yaml` 中的关键配置：

- `card_regions` — 各识别区域的坐标 (x, y, width, height)
- `reference_resolution` — 坐标对应的参考分辨率，窗口大小变化时自动缩放

## 适配新环境

如果在新电脑上识别不准，可能需要重新采集模板：

1. **重新标记区域**：运行 `adjust_regions.py`，拖动框选正确的区域位置
2. **重新采集手牌模板**：运行 `quick_template_collector.py`
3. **重新采集出牌模板**：运行 `collect_from_video.py`，录制一局后从视频中标记

## 技术原理

1. **截图** — 使用 mss 库截取游戏窗口
2. **模板匹配** — OpenCV `matchTemplate` 在指定区域搜索牌面
3. **去重** — 同位置只保留置信度最高的匹配（解决3/6/8/9形状相似的问题）
4. **手牌差异法** — 通过前后手牌对比检测自己出了什么牌
5. **牌型校验** — 识别结果自动校验合法性，不合法的尝试纠正或丢弃
6. **稳定性过滤** — 连续多次相同结果才确认，避免动画/闪烁干扰

## 已知限制

- 游戏窗口大小变化时需要重新标记区域或重新采集模板
- 红色牌和黑色牌的识别效果可能不同
- 对手出牌区域在明牌/回放模式下可能有误识别
- 牌数数字识别需要左右分别采集模板

## 依赖

- Python 3.11
- OpenCV (opencv-python)
- NumPy
- mss (屏幕截图)
- pygetwindow (窗口检测)
- PyYAML (配置文件)
- PyQt5 (悬浮窗UI)
