# GitHub远程仓库连接脚本 (PowerShell版本)
# 在PowerShell中运行: .\setup_github.ps1

Write-Host "=== GitHub远程仓库连接脚本 ===" -ForegroundColor Cyan
Write-Host ""

# 检查是否在项目目录
if (-not (Test-Path "run.py")) {
    Write-Host "错误: 请在项目根目录运行此脚本" -ForegroundColor Red
    exit 1
}

# 配置用户信息
Write-Host "1. 配置Git用户信息..." -ForegroundColor Yellow
git config user.email "3047212013@qq.com"
Write-Host "已设置邮箱: 3047212013@qq.com" -ForegroundColor Green

# 提示用户输入GitHub用户名
$GITHUB_USERNAME = Read-Host "请输入你的GitHub用户名"
git config user.name $GITHUB_USERNAME
Write-Host "已设置用户名: $GITHUB_USERNAME" -ForegroundColor Green

# 提示用户输入仓库名
$REPO_NAME = Read-Host "请输入GitHub仓库名 (直接回车使用默认: health-analysis-system)"
if ([string]::IsNullOrWhiteSpace($REPO_NAME)) {
    $REPO_NAME = "health-analysis-system"
}

# 检查当前分支
$CURRENT_BRANCH = git branch --show-current
Write-Host ""
Write-Host "当前分支: $CURRENT_BRANCH" -ForegroundColor Yellow

# 切换到main分支
if ($CURRENT_BRANCH -ne "main") {
    $SWITCH_BRANCH = Read-Host "是否切换到main分支? (y/n)"
    if ($SWITCH_BRANCH -eq "y") {
        git checkout -b main 2>$null
        if ($LASTEXITCODE -ne 0) {
            git checkout main
        }
        Write-Host "已切换到main分支" -ForegroundColor Green
        $CURRENT_BRANCH = "main"
    }
}

# 检查是否有未提交的更改
$STATUS = git status --porcelain
if ($STATUS) {
    Write-Host ""
    Write-Host "检测到未提交的更改" -ForegroundColor Yellow
    $COMMIT_CHANGES = Read-Host "是否提交所有更改? (y/n)"
    if ($COMMIT_CHANGES -eq "y") {
        git add .
        $COMMIT_MSG = Read-Host "输入提交信息 (直接回车使用默认: 初始提交)"
        if ([string]::IsNullOrWhiteSpace($COMMIT_MSG)) {
            $COMMIT_MSG = "初始提交: 健康行为数据分析系统"
        }
        git commit -m $COMMIT_MSG
        Write-Host "已提交更改" -ForegroundColor Green
    }
}

# 移除旧的远程仓库（如果存在）
$REMOTES = git remote
if ($REMOTES -contains "origin") {
    Write-Host ""
    Write-Host "发现已存在的远程仓库配置" -ForegroundColor Yellow
    Write-Host "当前远程仓库:"
    git remote -v
    $REMOVE_OLD = Read-Host "是否移除旧的远程仓库? (y/n)"
    if ($REMOVE_OLD -eq "y") {
        git remote remove origin
        Write-Host "已移除旧的远程仓库" -ForegroundColor Green
    }
}

# 添加新的远程仓库
$REPO_URL = "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
Write-Host ""
Write-Host "准备添加远程仓库: $REPO_URL" -ForegroundColor Yellow
Write-Host ""
Write-Host "请先在GitHub上创建仓库: https://github.com/new" -ForegroundColor Cyan
Write-Host "  仓库名: $REPO_NAME" -ForegroundColor Cyan
Write-Host "  不要勾选 Initialize with README" -ForegroundColor Cyan
Write-Host ""
$ADD_REMOTE = Read-Host "已在GitHub创建仓库并确认添加? (y/n)"

if ($ADD_REMOTE -eq "y") {
    git remote add origin $REPO_URL
    Write-Host "已添加远程仓库" -ForegroundColor Green
    
    # 验证远程仓库
    Write-Host ""
    Write-Host "远程仓库配置:" -ForegroundColor Yellow
    git remote -v
    
    # 询问是否推送
    Write-Host ""
    $PUSH_REMOTE = Read-Host "是否推送到远程仓库? (y/n)"
    if ($PUSH_REMOTE -eq "y") {
        Write-Host "正在推送..." -ForegroundColor Yellow
        git push -u origin $CURRENT_BRANCH
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "推送完成！" -ForegroundColor Green
            Write-Host "你可以在 https://github.com/$GITHUB_USERNAME/$REPO_NAME 查看你的代码" -ForegroundColor Cyan
        } else {
            Write-Host ""
            Write-Host "推送失败，可能需要配置GitHub认证" -ForegroundColor Red
            Write-Host "请参考 GitHub连接指南.md 中的说明" -ForegroundColor Yellow
        }
    }
}

Write-Host ""
Write-Host "脚本执行完成！" -ForegroundColor Green










