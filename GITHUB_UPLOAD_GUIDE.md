# GitHub 上传完整指南

由于系统未安装 Git，这里提供两种上传方式。

---

## 方式一：使用 GitHub Desktop（最简单，推荐）

### 第 1 步：下载并安装 GitHub Desktop

1. 访问 https://desktop.github.com/
2. 下载并安装
3. 启动后登录你的 GitHub 账号

### 第 2 步：添加本地仓库

1. 点击 **File** → **Add Local Repository**
2. 选择路径：`d:\ai项目\jj_card_tracker`
3. 如果提示 "This directory does not appear to be a Git repository"
   - 点击 **create a repository**
4. 填写信息：
   - **Name**: `jj_card_tracker`
   - **Description**: `JJ斗地主记牌器 - 基于OpenCV的实时卡牌识别工具（仅供学习研究）`
   - **Git Ignore**: 选择 `Python`
   - ❌ 不要勾选 "Initialize this repository with a README"（我们已经有了）
5. 点击 **Create Repository**

### 第 3 步：提交文件

在左侧会看到所有待提交的文件：

✅ 确认这些文件被包含：
- `tools/` 目录下的所有 .py 文件
- `data/` 目录下的所有模板图片
- `config/default_config.yaml`
- `README.md`, `LICENSE`, `INSTALL.md` 等文档
- `requirements.txt`

❌ 确认这些被排除（应该不在列表中）：
- `dist/` 目录（528MB，太大）
- `*.exe` 文件
- `*.zip` 文件

如果 `dist/` 在列表中，取消勾选。

### 第 4 步：写提交信息并提交

在底部输入框：
- **Summary**: `Initial release: JJ斗地主记牌器 v1.0.0`
- **Description**: 
  ```
  - 实时手牌识别与出牌检测
  - 对手出牌识别与剩余牌统计
  - 牌型校验与自动纠正
  - 悬浮窗UI与手动调整功能
  
  ⚠️ 仅供学习研究使用
  ```

点击 **Commit to main**

### 第 5 步：发布到 GitHub

1. 点击顶部的 **Publish repository**
2. 填写信息：
   - **Name**: `jj_card_tracker`
   - **Description**: `🎮 JJ斗地主记牌器 | OpenCV实时卡牌识别 | 仅供学习研究`
   - **Keep this code private**: ❌ 不勾选（公开仓库）
3. 点击 **Publish Repository**

等待上传完成（可能需要几分钟）。

### 第 6 步：在浏览器打开仓库

1. 点击顶部 **Repository** → **View on GitHub**
2. 或直接访问：https://github.com/lemonpopdo/jj_card_tracker

---

## 方式二：使用 Git 命令行

### 第 1 步：安装 Git

1. 访问 https://git-scm.com/download/win
2. 下载 64-bit Git for Windows Setup
3. 安装（全部默认选项即可）
4. 安装完成后重启命令行

### 第 2 步：配置 Git

打开命令行（Win+R，输入 cmd）：

```bash
git config --global user.name "lemonpopdo"
git config --global user.email "your-email@example.com"
```

### 第 3 步：初始化并提交

```bash
cd d:\ai项目\jj_card_tracker

# 初始化仓库
git init

# 添加所有文件（dist/ 已在 .gitignore 中排除）
git add .

# 查看将要提交的文件
git status

# 提交
git commit -m "Initial release: JJ斗地主记牌器 v1.0.0 (仅供学习研究)"
```

### 第 4 步：创建 GitHub 仓库

1. 访问 https://github.com/new
2. 填写：
   - **Repository name**: `jj_card_tracker`
   - **Description**: `🎮 JJ斗地主记牌器 | OpenCV实时卡牌识别 | 仅供学习研究`
   - **Public**: ✅ 选择公开
   - ❌ 不要勾选 "Initialize this repository with a README"
3. 点击 **Create repository**

### 第 5 步：推送到 GitHub

复制 GitHub 页面显示的命令，或执行：

```bash
git remote add origin https://github.com/lemonpopdo/jj_card_tracker.git
git branch -M main
git push -u origin main
```

如果提示输入用户名密码：
- 用户名：你的 GitHub 用户名
- 密码：需要使用 Personal Access Token（不是账号密码）
  - 生成 Token：https://github.com/settings/tokens
  - 选择 repo 权限
  - 复制生成的 token 作为密码

---

## 第二阶段：创建 Release（上传 exe）

### 第 1 步：打包 exe 文件

在 PowerShell 或命令行执行：

```bash
cd d:\ai项目\jj_card_tracker\dist
Compress-Archive -Path "JJ_CardTracker" -DestinationPath "JJ_CardTracker_v1.0.0.zip" -Force
```

或者手动：
1. 进入 `d:\ai项目\jj_card_tracker\dist\`
2. 右键 `JJ_CardTracker` 文件夹
3. 选择"发送到" → "压缩(zipped)文件夹"
4. 重命名为 `JJ_CardTracker_v1.0.0.zip`

### 第 2 步：创建 Release

1. 访问你的仓库：https://github.com/lemonpopdo/jj_card_tracker
2. 点击右侧的 **Releases** → **Create a new release**
3. 填写信息：

   **Tag version**: `v1.0.0`
   
   **Release title**: `v1.0.0 - JJ斗地主记牌器（仅供学习）`
   
   **Description**:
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
   
   - [安装说明](INSTALL.md)
   - [完整 README](README.md)
   - [许可证与免责声明](LICENSE)
   
   ## 🐛 反馈
   
   遇到问题？[提交 Issue](https://github.com/lemonpopdo/jj_card_tracker/issues)
   ```

4. **上传文件**：
   - 拖入 `JJ_CardTracker_v1.0.0.zip`（或点击"Attach binaries"选择文件）

5. 点击 **Publish release**

### 第 3 步：添加 Topics（标签）

回到仓库主页，点击右侧 ⚙️ 图标（About 旁边），添加：

- `opencv`
- `computer-vision`
- `template-matching`
- `card-game`
- `educational`
- `python`
- `pyqt5`
- `image-recognition`

点击 **Save changes**

---

## ✅ 完成检查清单

上传完成后检查：

- [ ] 仓库主页能正常访问
- [ ] README.md 正确显示，包含免责声明和徽章
- [ ] Topics 标签已添加
- [ ] Release 页面有 v1.0.0
- [ ] zip 文件能正常下载
- [ ] LICENSE 文件可见
- [ ] INSTALL.md 等文档都存在
- [ ] 源码目录 `tools/`, `data/`, `config/` 都在
- [ ] `dist/` 目录不在仓库中（已被 .gitignore 排除）

---

## 🎉 大功告成！

你的项目现在已经在 GitHub 上了：

**仓库地址**: https://github.com/lemonpopdo/jj_card_tracker

**Release 下载**: https://github.com/lemonpopdo/jj_card_tracker/releases

别人可以：
- 查看源码学习
- 下载 exe 直接使用
- 提交 Issue 反馈问题
- Fork 后自己修改

---

## 📞 遇到问题？

- Git 推送失败？检查网络连接和 GitHub Token
- 文件太大无法上传？确认 .gitignore 已排除 dist/
- Release 上传失败？尝试用浏览器而不是命令行
- 需要修改？直接在 GitHub 网页上编辑文件或重新推送

如果有任何问题，随时问我！
