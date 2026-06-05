# GitHub 网页上传指南

由于系统未安装 Git，可以通过 GitHub 网页界面直接上传项目。

## 步骤一：创建 GitHub 仓库

1. 登录 GitHub (https://github.com)
2. 点击右上角 "+" → "New repository"
3. 填写信息：
   - Repository name: `jj_card_tracker`
   - Description: `JJ斗地主记牌器 - 仅供学习研究使用`
   - 选择 `Public`
   - ✅ 勾选 "Add a README file"
   - License: 选择 "MIT License"
4. 点击 "Create repository"

## 步骤二：准备上传文件

### 需要上传的文件和文件夹：

```
✅ tools/                    （所有 .py 文件）
✅ config/                   （配置文件）
✅ data/                     （模板图片）
✅ README.md
✅ LICENSE
✅ INSTALL.md
✅ PROJECT_STRUCTURE.md
✅ RELEASE_NOTES.md
✅ requirements.txt
✅ .gitignore
```

### ❌ 不要上传：

```
❌ dist/                     （可执行文件太大，通过 Release 发布）
❌ __pycache__/
❌ *.log
❌ *.mp4
```

## 步骤三：批量上传文件

### 方法 1：拖拽上传（推荐）

1. 在 GitHub 仓库页面，点击 "Add file" → "Upload files"
2. 打开本地文件夹 `d:\ai项目\jj_card_tracker`
3. **选择并拖拽**以下文件夹到浏览器：
   - `tools` 文件夹（整个文件夹）
   - `config` 文件夹
   - `data` 文件夹
4. **拖拽**以下单个文件：
   - `README.md`
   - `LICENSE`
   - `INSTALL.md`
   - `PROJECT_STRUCTURE.md`
   - `RELEASE_NOTES.md`
   - `RELEASE_CHECKLIST.md`
   - `requirements.txt`
   - `.gitignore`
   - `push_to_github.bat`
5. 在 "Commit changes" 框中输入：`初始提交：添加项目源码`
6. 点击 "Commit changes"

### 方法 2：GitHub Desktop（需要安装）

1. 下载安装 GitHub Desktop: https://desktop.github.com/
2. 克隆刚创建的仓库
3. 复制文件到本地仓库目录
4. 在 GitHub Desktop 中提交并推送

## 步骤四：发布 Release（发布 exe 文件）

1. 在仓库页面，点击右侧 "Releases" → "Create a new release"
2. 填写信息：
   - Tag version: `v1.0.0`
   - Release title: `JJ记牌器 v1.0.0`
   - Description: 复制 RELEASE_NOTES.md 的内容
3. **上传二进制文件**：
   - 将 `d:\ai项目\jj_card_tracker\dist\JJ_CardTracker` 整个文件夹压缩为 `JJ_CardTracker_v1.0.0.zip`
   - 拖拽 zip 文件到 "Attach binaries" 区域
4. 点击 "Publish release"

## 步骤五：验证上传

访问你的仓库，确认：
- ✅ 所有源码文件都已上传
- ✅ README.md 正确显示
- ✅ LICENSE 文件存在
- ✅ Release 中有可下载的 exe 压缩包

## 完成！

现在你的项目已经在 GitHub 上了：
- 仓库地址：`https://github.com/lemonpopdo/jj_card_tracker`
- Release 下载：点击右侧 "Releases" 查看

---

## 备选方案：使用便携版 Git

如果想使用命令行，可以下载 Git 便携版：

1. 访问：https://git-scm.com/download/win
2. 下载 "Portable" 版本
3. 解压到任意目录
4. 在项目目录打开 PowerShell，运行：

```powershell
# 设置 Git 路径（替换为你的解压路径）
$env:PATH = "D:\PortableGit\bin;" + $env:PATH

# 初始化仓库
git init
git add .
git commit -m "初始提交"

# 关联远程仓库（替换为你的仓库地址）
git remote add origin https://github.com/lemonpopdo/jj_card_tracker.git
git branch -M main
git push -u origin main
```
