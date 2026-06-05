# Release Notes

## 下载说明

**可执行文件版本（推荐）**：
- 下载 `JJ_CardTracker.zip`
- 解压后运行 `JJ_CardTracker.exe`
- 无需安装 Python 环境

**源码版本**：
- 克隆本仓库
- 安装依赖：`pip install -r requirements.txt`
- 运行：`python tools/card_tracker_live.py`

---

## v1.0.0 (Initial Release)

### 主要功能

✅ **实时手牌识别** — 自动识别当前手牌  
✅ **出牌检测** — 通过手牌差异自动检测出牌  
✅ **对手出牌识别** — 识别左右玩家的出牌  
✅ **剩余牌统计** — 实时显示每种牌的剩余数量  
✅ **牌型校验** — 自动校验识别结果合法性  
✅ **牌数追踪** — 识别对手剩余手牌数量  
✅ **手动调整** — 左键-1/右键+1 修正统计  
✅ **手动输入** — 输入框手动记录对手出牌  
✅ **历史记录** — 显示上家/下家出牌历史  
✅ **日志保存** — 自动保存每局识别日志  

### 技术特性

- 基于 OpenCV 模板匹配
- 多区域并行识别
- 去重算法处理相似牌面
- 牌型合法性校验与自动纠正
- 稳定性过滤避免误识别
- PyQt5 悬浮窗界面

### 文件说明

**JJ_CardTracker.zip** (约 50MB)
```
JJ_CardTracker/
├── JJ_CardTracker.exe      # 主程序
├── config/
│   └── default_config.yaml # 区域配置
└── data/
    ├── card_templates/     # 牌面模板
    └── digit_templates/    # 数字模板
```

### 使用说明

1. 解压到任意目录
2. 打开 JJ 斗地主游戏
3. 运行 `JJ_CardTracker.exe`
4. 进入游戏对局，自动开始识别

### 操作快捷键

- **F3** — 重置（新一局）
- **ESC** — 退出程序
- **左键点数字** — 该牌剩余数 -1
- **右键点数字** — 该牌剩余数 +1

### 系统要求

- Windows 10/11
- 分辨率：1920x1080 或更高
- 内存：4GB+

### 已知限制

- 仅支持 Windows 系统
- 游戏窗口大小变化可能需要重新标定
- 部分场景可能误识别（明牌/回放模式）

### 免责声明

⚠️ **本软件仅供学习研究使用**

使用本软件可能违反游戏服务条款，可能导致账号封禁等后果。使用者需自行承担所有风险和责任。作者不对使用本软件造成的任何损失负责。

---

## 反馈与支持

- **Bug 反馈**：[GitHub Issues](https://github.com/lemonpopdo/jj_card_tracker/issues)
- **功能建议**：[GitHub Discussions](https://github.com/lemonpopdo/jj_card_tracker/discussions)
- **源码**：[GitHub Repository](https://github.com/lemonpopdo/jj_card_tracker)
