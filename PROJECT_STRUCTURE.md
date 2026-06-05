# 项目文件结构说明

## 📁 目录结构

```
jj_card_tracker/
│
├── 📄 README.md                    # 项目主页说明
├── 📄 LICENSE                      # MIT 许可证 + 详细免责声明
├── 📄 INSTALL.md                   # 安装与使用指南
├── 📄 RELEASE_NOTES.md             # 版本发布说明
├── 📄 RELEASE_CHECKLIST.md         # 发布流程清单（维护者用）
├── 📄 PROJECT_STRUCTURE.md         # 本文件 - 项目结构说明
├── 📄 requirements.txt             # Python 依赖列表
├── 📄 .gitignore                   # Git 忽略规则
├── 📄 push_to_github.bat           # 快速推送脚本（Windows）
│
├── 📁 tools/                       # 源代码目录
│   ├── 🐍 card_tracker_live.py    # ⭐ 主程序 - 实时记牌器
│   ├── 🐍 card_types.py           # 牌型校验与纠正逻辑
│   ├── 🐍 adjust_regions.py       # 工具 - 调整识别区域
│   ├── 🐍 auto_record.py          # 工具 - 自动录制游戏
│   ├── 🐍 quick_template_collector.py  # 工具 - 快速采集模板
│   ├── 🐍 collect_from_video.py   # 工具 - 从视频采集模板
│   ├── 🐍 collect_digit_templates.py   # 工具 - 采集数字模板
│   └── 🐍 replay_v2.py            # 工具 - 回放验证
│
├── 📁 config/                      # 配置文件
│   └── ⚙️ default_config.yaml     # 区域坐标配置
│
├── 📁 data/                        # 数据文件
│   ├── 📁 card_templates/         # 牌面模板（PNG 图片）
│   │   ├── c*.png                 # 手牌区模板（c3, cK, cX 等）
│   │   ├── o*.png                 # 对手出牌区模板
│   │   └── p*.png                 # 我的出牌区模板
│   │
│   └── 📁 digit_templates/        # 数字模板（PNG 图片）
│       ├── dl*.png                # 左边牌数数字（dl01~dl20）
│       └── dr*.png                # 右边牌数数字（dr01~dr20）
│
└── 📁 dist/                        # 打包发布目录（不提交到 GitHub）
    ├── JJ_CardTracker/            # 可执行文件目录
    │   ├── JJ_CardTracker.exe     # 主程序
    │   ├── config/                # 配置文件（复制）
    │   └── data/                  # 模板文件（复制）
    │
    └── JJ_CardTracker.zip         # 打包的发布文件
```

---

## 📝 文件说明

### 主要文档

| 文件 | 用途 | 目标读者 |
|------|------|----------|
| `README.md` | 项目首页，快速了解功能 | 所有用户 |
| `LICENSE` | 开源许可证 + 免责声明 | 所有用户 |
| `INSTALL.md` | 详细安装步骤和常见问题 | 新用户 |
| `RELEASE_NOTES.md` | 版本更新日志 | 所有用户 |
| `RELEASE_CHECKLIST.md` | 发布流程清单 | 维护者 |
| `PROJECT_STRUCTURE.md` | 项目结构说明（本文件） | 开发者 |

### 源代码 (`tools/`)

| 文件 | 功能 | 运行方式 |
|------|------|----------|
| `card_tracker_live.py` | 主程序，实时记牌 | `python tools/card_tracker_live.py` |
| `card_types.py` | 牌型判断和纠错 | 被主程序调用 |
| `adjust_regions.py` | 调整识别区域坐标 | `python tools/adjust_regions.py` |
| `quick_template_collector.py` | 快速采集手牌模板 | `python tools/quick_template_collector.py` |
| `collect_from_video.py` | 从录像采集出牌模板 | `python tools/collect_from_video.py` |
| `collect_digit_templates.py` | 采集剩余牌数数字 | `python tools/collect_digit_templates.py` |
| `auto_record.py` | 自动录制游戏视频 | `python tools/auto_record.py` |
| `replay_v2.py` | 回放验证识别准确性 | `python tools/replay_v2.py` |

### 配置文件 (`config/`)

| 文件 | 说明 |
|------|------|
| `default_config.yaml` | 存储各识别区域的坐标、阈值参数等 |

**主要配置项**：
- `card_regions`: 各区域坐标 (x, y, width, height)
- `reference_resolution`: 参考分辨率（用于自动缩放）
- `thresholds`: 模板匹配阈值
- `colors`: 界面颜色配置

### 数据文件 (`data/`)

#### 牌面模板 (`card_templates/`)

| 前缀 | 含义 | 示例 |
|------|------|------|
| `c` | 手牌区（Card） | `c3.png`, `cK.png`, `cX.png` |
| `o` | 对手出牌区（Opponent） | `o7.png`, `oA.png` |
| `p` | 我的出牌区（Player） | `p5.png`, `pD.png` |

**命名规则**：
- 数字：3, 4, 5, 6, 7, 8, 9
- 字母：T(10), J, Q, K, A
- 特殊：2, X(小王), D(大王)

#### 数字模板 (`digit_templates/`)

| 前缀 | 含义 | 示例 |
|------|------|------|
| `dl` | 左边牌数（Digit Left） | `dl03.png`, `dl17.png` |
| `dr` | 右边牌数（Digit Right） | `dr05.png`, `dr20.png` |

**命名规则**：两位数字，01~20

---

## 🔧 开发与维护

### 修改识别区域

1. 运行 `python tools/adjust_regions.py`
2. 拖动矩形框调整位置
3. 按 `s` 保存到 `config/default_config.yaml`

### 重新采集模板

**手牌模板**：
```bash
python tools/quick_template_collector.py
```

**出牌模板**：
```bash
python tools/collect_from_video.py
```

**数字模板**：
```bash
python tools/collect_digit_templates.py
```

### 打包为 exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name JJ_CardTracker ^
    --add-data "config;config" ^
    --add-data "data;data" ^
    tools/card_tracker_live.py
```

生成的 exe 在 `dist/JJ_CardTracker/` 目录。

---

## 📦 发布流程

1. **提交源码到 GitHub**（排除 dist/）
   ```bash
   git add .
   git commit -m "版本更新说明"
   git push origin main
   ```

2. **打包 exe**（在 `dist/` 目录）
   ```bash
   Compress-Archive -Path "JJ_CardTracker" -DestinationPath "JJ_CardTracker_v1.0.0.zip"
   ```

3. **创建 GitHub Release**
   - 访问仓库 Releases 页面
   - 创建新 Release，上传 zip 文件
   - 填写版本号和更新说明

详见 [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

**改进方向**：
- 提高识别准确率
- 支持更多游戏场景
- 优化性能
- 完善文档

---

## 📄 许可证

MIT License + 详细免责声明

详见 [LICENSE](LICENSE) 文件。

⚠️ **本项目仅供学习研究使用**
