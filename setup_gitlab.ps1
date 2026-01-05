# GitLab远程仓库连接脚本 (PowerShell版本)
# 在PowerShell中运行: .\setup_gitlab.ps1

Write-Host "=== GitLab远程仓库连接脚本 ===" -ForegroundColor Cyan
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

# 提示用户输入GitLab用户名
$GITLAB_USERNAME = Read-Host "请输入你的GitLab用户名"
git config user.name $GITLAB_USERNAME
Write-Host "已设置用户名: $GITLAB_USERNAME" -ForegroundColor Green

# 提示用户输入GitLab服务器地址
Write-Host ""
Write-Host "GitLab服务器地址选项:" -ForegroundColor Yellow
Write-Host "1. GitLab.com (https://gitlab.com)" -ForegroundColor Cyan
Write-Host "2. 自定义GitLab服务器" -ForegroundColor Cyan
$SERVER_CHOICE = Read-Host "请选择 (1/2)"

if ($SERVER_CHOICE -eq "1") {
    $GITLAB_SERVER = "gitlab.com"
} else {
    $GITLAB_SERVER = Read-Host "请输入GitLab服务器地址 (例如: gitlab.example.com)"
}

# 提示用户输入仓库名
$REPO_NAME = Read-Host "请输入GitLab仓库名 (直接回车使用默认: health-analysis-system)"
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
        $COMMIT_MSG = Read-Host "输入提交信息 (直接回车使用默认: 更新代码)"
        if ([string]::IsNullOrWhiteSpace($COMMIT_MSG)) {
            $COMMIT_MSG = "更新代码: 健康行为数据分析系统"
        }
        git commit -m $COMMIT_MSG
        Write-Host "已提交更改" -ForegroundColor Green
    }
}

# 检查现有的远程仓库
$REMOTES = git remote
Write-Host ""
Write-Host "当前远程仓库配置:" -ForegroundColor Yellow
git remote -v

# 询问如何处理远程仓库
Write-Host ""
Write-Host "远程仓库选项:" -ForegroundColor Yellow
Write-Host "1. 添加GitLab作为新的远程仓库 (保留GitHub)" -ForegroundColor Cyan
Write-Host "2. 替换现有的origin为GitLab" -ForegroundColor Cyan
Write-Host "3. 添加GitLab作为gitlab远程仓库" -ForegroundColor Cyan
$REMOTE_CHOICE = Read-Host "请选择 (1/2/3)"

if ($REMOTE_CHOICE -eq "2") {
    # 替换origin
    if ($REMOTES -contains "origin") {
        git remote remove origin
        Write-Host "已移除旧的origin远程仓库" -ForegroundColor Green
    }
    $REMOTE_NAME = "origin"
} elseif ($REMOTE_CHOICE -eq "3") {
    # 添加为gitlab
    if ($REMOTES -contains "gitlab") {
        git remote remove gitlab
        Write-Host "已移除旧的gitlab远程仓库" -ForegroundColor Green
    }
    $REMOTE_NAME = "gitlab"
} else {
    # 添加为gitlab（默认）
    if ($REMOTES -contains "gitlab") {
        git remote remove gitlab
        Write-Host "已移除旧的gitlab远程仓库" -ForegroundColor Green
    }
    $REMOTE_NAME = "gitlab"
}

# 添加新的远程仓库
$REPO_URL = "https://$GITLAB_SERVER/$GITLAB_USERNAME/$REPO_NAME.git"
Write-Host ""
Write-Host "准备添加远程仓库: $REPO_URL" -ForegroundColor Yellow
Write-Host ""
Write-Host "请先在GitLab上创建仓库:" -ForegroundColor Cyan
if ($GITLAB_SERVER -eq "gitlab.com") {
    Write-Host "  https://gitlab.com/projects/new" -ForegroundColor Cyan
} else {
    Write-Host "  https://$GITLAB_SERVER/projects/new" -ForegroundColor Cyan
}
Write-Host "  仓库名: $REPO_NAME" -ForegroundColor Cyan
Write-Host "  不要勾选 Initialize repository with a README" -ForegroundColor Cyan
Write-Host ""
$ADD_REMOTE = Read-Host "已在GitLab创建仓库并确认添加? (y/n)"

if ($ADD_REMOTE -eq "y") {
    git remote add $REMOTE_NAME $REPO_URL
    Write-Host "已添加远程仓库: $REMOTE_NAME -> $REPO_URL" -ForegroundColor Green
    
    # 验证远程仓库
    Write-Host ""
    Write-Host "远程仓库配置:" -ForegroundColor Yellow
    git remote -v
    
    # 询问是否推送
    Write-Host ""
    $PUSH_REMOTE = Read-Host "是否推送到GitLab远程仓库? (y/n)"
    if ($PUSH_REMOTE -eq "y") {
        Write-Host "正在推送..." -ForegroundColor Yellow
        git push -u $REMOTE_NAME $CURRENT_BRANCH
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "推送完成！" -ForegroundColor Green
            if ($GITLAB_SERVER -eq "gitlab.com") {
                Write-Host "你可以在 https://gitlab.com/$GITLAB_USERNAME/$REPO_NAME 查看你的代码" -ForegroundColor Cyan
            } else {
                Write-Host "你可以在 https://$GITLAB_SERVER/$GITLAB_USERNAME/$REPO_NAME 查看你的代码" -ForegroundColor Cyan
            }
        } else {
            Write-Host ""
            Write-Host "推送失败，可能需要配置GitLab认证" -ForegroundColor Red
            Write-Host "请使用以下方式之一进行认证:" -ForegroundColor Yellow
            Write-Host "1. 使用Personal Access Token (推荐)" -ForegroundColor Cyan
            Write-Host "2. 使用SSH密钥" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "Personal Access Token设置方法:" -ForegroundColor Yellow
            Write-Host "1. 在GitLab中: Settings -> Access Tokens" -ForegroundColor Cyan
            Write-Host "2. 创建Token，权限选择: api, read_repository, write_repository" -ForegroundColor Cyan
            Write-Host "3. 推送时使用: git push -u $REMOTE_NAME $CURRENT_BRANCH" -ForegroundColor Cyan
            Write-Host "4. 用户名输入你的GitLab用户名" -ForegroundColor Cyan
            Write-Host "5. 密码输入Personal Access Token" -ForegroundColor Cyan
        }
    }
}

Write-Host ""
Write-Host "脚本执行完成！" -ForegroundColor Green
