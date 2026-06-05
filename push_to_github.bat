@echo off
chcp 65001 >nul
echo ========================================
echo   JJ斗地主记牌器 - GitHub 推送脚本
echo ========================================
echo.

REM 检查 git 是否安装
where git >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [错误] 未检测到 Git，请先安装：
    echo https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)

echo [1/6] 检查仓库状态...
git status

echo.
echo [2/6] 添加所有文件（dist/ 已在 .gitignore 中排除）...
git add .

echo.
echo [3/6] 查看将要提交的文件...
git status

echo.
set /p commit_msg="请输入提交信息（直接回车使用默认）: "
if "%commit_msg%"=="" set commit_msg=Update: JJ斗地主记牌器代码更新

echo.
echo [4/6] 提交到本地仓库...
git commit -m "%commit_msg%"

echo.
echo [5/6] 检查远程仓库...
git remote -v
if %ERRORLEVEL% NEQ 0 (
    echo [提示] 首次推送？请先设置远程仓库：
    echo git remote add origin https://github.com/lemonpopdo/jj_card_tracker.git
    echo.
    pause
    exit /b 1
)

echo.
echo [6/6] 推送到 GitHub...
git push -u origin main

echo.
echo ========================================
echo   推送完成！
echo ========================================
echo.
echo 下一步：
echo 1. 访问 https://github.com/lemonpopdo/jj_card_tracker
echo 2. 点击 "Releases" → "Create a new release"
echo 3. 上传 dist/JJ_CardTracker.zip
echo.
pause
