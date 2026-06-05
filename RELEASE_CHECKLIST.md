# Release 发布清单

## 准备工作

### 1. 确认源码提交

确保以下文件已提交到 GitHub：

```
✅ tools/              # 所有 Python 源码
✅ data/               # 模板文件（card_templates + digit_templates）
✅ config/             # 配置文件
✅ README.md           # 项目说明
✅ LICENSE             # 许可证 + 免责声明
✅ INSTALL.md          # 安装说明
✅ requirements.txt    # 依赖列表
✅ RELEASE_NOTES.md    # 发布说明
✅ .gitignore          # 排除 dist/ 等大文件
```

### 2. 准备 Release 包

从 `dist/` 目录打包：

**需要打包的文件**：
```
dist/JJ_CardTracker/
├── JJ_CardTracker.exe       # 主程序（必需）
├── config/
│   └── default_config.yaml  # 配置文件（必需）
└── data/
    ├── card_templates/      # 所有牌面模板（必需）
    └── digit_templates/     # 所有数字模板（必需）
```

**打包命令**（在 `dist/` 目录执行）：
```bash
# Windows 下使用 7-Zip 或 WinRAR
# 或使用 PowerShell
Compress-Archive -Path "JJ_CardTracker" -DestinationPath "JJ_CardTracker_v1.0.0.zip"
```

---

## 发布到 GitHub

### 步骤 1：推送源码

```bash
cd d:\ai项目\jj_card_tracker

# 初始化 git（如果还没有）
git init

# 添加所有文件（dist/ 已在 .gitignore 中排除）
git add .

# 提交
git commit -m "Initial release: JJ斗地主记牌器 v1.0.0

- 实时手牌识别与出牌检测
- 对手出牌识别
- 剩余牌统计（颜色编码）
- 牌型校验与自动纠正
- 手动调整功能
- 日志保存

⚠️ 仅供学习研究使用"

# 关联远程仓库
git remote add origin https://github.com/lemonpopdo/jj_card_tracker.git

# 推送
git branch -M main
git push -u origin main
```

### 步骤 2：创建 Release

1. 访问 https://github.com/lemonpopdo/jj_card_tracker/releases/new

2. 填写信息：
   - **Tag version**: `v1.0.0`
   - **Release title**: `v1.0.0 - JJ斗地主记牌器（仅供学习）`
   - **Description**: 复制 `RELEASE_NOTES.md` 的内容

3. 上传文件：
   - 拖入 `JJ_CardTracker_v1.0.0.zip`（从 dist/ 打包的）

4. 勾选：
   - ⚠️ **如果是测试版**勾选 "This is a pre-release"
   - ✅ **正式版**不勾选

5. 点击 **Publish release**

---

## Release 描述模板

```markdown
# JJ斗地主记牌器 v1.0.0

> ⚠️ **本软件仅供学习研究使用，使用可能违反游戏服务条款，请自行承担风险。**

## 📥 下载

- **可执行文件**（推荐）：下载 `JJ_CardTracker_v1.0.0.zip`，解压后运行 `JJ_CardTracker.exe`
- **源码运行**：克隆本仓库，安装依赖后运行 `python tools/card_tracker_live.py`

## ✨ 主要功能

- ✅ 实时手牌识别
- ✅ 自动出牌检测
- ✅ 对手出牌识别
- ✅ 剩余牌统计（颜色编码）
- ✅ 牌型校验与纠正
- ✅ 手动调整（左键-1/右键+1）
- ✅ 手动输入对手出牌
- ✅ 历史记录显示
- ✅ 自动保存日志

## 📋 系统要求

- Windows 10/11
- 分辨率：1920x1080+
- 内存：4GB+

## 🚀 使用方法

1. 解压 `JJ_CardTracker_v1.0.0.zip`
2. 运行 `JJ_CardTracker.exe`
3. 打开 JJ 斗地主进入对局
4. 程序自动识别和统计

## 📚 文档

- [安装说明](https://github.com/lemonpopdo/jj_card_tracker/blob/main/INSTALL.md)
- [完整 README](https://github.com/lemonpopdo/jj_card_tracker/blob/main/README.md)
- [许可证与免责声明](https://github.com/lemonpopdo/jj_card_tracker/blob/main/LICENSE)

## 🐛 反馈

遇到问题？[提交 Issue](https://github.com/lemonpopdo/jj_card_tracker/issues)
```

---

## 验证清单

发布后检查：

- [ ] GitHub 仓库页面能正常访问
- [ ] README.md 正确显示（包括徽章）
- [ ] Release 页面有下载链接
- [ ] zip 文件能正常下载
- [ ] 解压后 exe 能运行
- [ ] config 和 data 文件夹存在
- [ ] LICENSE 文件可见
- [ ] Topics 标签已添加（opencv, computer-vision, template-matching, card-game, educational, python）

---

## 后续维护

### 更新版本

1. 修改代码
2. 更新 `RELEASE_NOTES.md`
3. 提交 git
4. 打包新的 exe
5. 创建新的 Release（如 v1.0.1）

### 处理 Issues

- 及时回复用户问题
- 标记 bug/enhancement/question 标签
- 修复后关闭 issue 并说明解决方式
