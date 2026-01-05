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
    $GITLAB_PROTOCOL = "https"
} else {
    $SERVER_INPUT = Read-Host "请输入GitLab服务器地址 (例如: gitlab.example.com 或 59.110.23.183)"
    
    # 移除用户可能输入的协议前缀
    $SERVER_INPUT = $SERVER_INPUT -replace '^https?://', ''
    $SERVER_INPUT = $SERVER_INPUT -replace '/$', ''
    $GITLAB_SERVER = $SERVER_INPUT
    
    # 询问使用HTTP还是HTTPS
    Write-Host ""
    Write-Host "协议选项:" -ForegroundColor Yellow
    Write-Host "1. HTTPS (推荐，更安全)" -ForegroundColor Cyan
    Write-Host "2. HTTP" -ForegroundColor Cyan
    $PROTOCOL_CHOICE = Read-Host "请选择协议 (1/2)"
    
    if ($PROTOCOL_CHOICE -eq "2") {
        $GITLAB_PROTOCOL = "http"
    } else {
        $GITLAB_PROTOCOL = "https"
    }
}

# 提示用户输入仓库名
$REPO_NAME = Read-Host "请输入GitLab仓库名 (直接回车使用默认: health-analysis-system)"
if ([string]::IsNullOrWhiteSpace($REPO_NAME)) {
    $REPO_NAME = "health-analysis-system"
}

# 选择连接方式
Write-Host ""
Write-Host "连接方式选项:" -ForegroundColor Yellow
Write-Host "1. HTTPS (需要Personal Access Token)" -ForegroundColor Cyan
Write-Host "2. SSH (需要SSH密钥)" -ForegroundColor Cyan
$CONNECTION_CHOICE = Read-Host "请选择连接方式 (1/2)"

if ($CONNECTION_CHOICE -eq "2") {
    $USE_SSH = $true
    Write-Host "已选择SSH连接方式" -ForegroundColor Green
    
    # 检查SSH密钥
    $SSH_KEY_PATH = "$env:USERPROFILE\.ssh\id_ed25519"
    $SSH_KEY_PATH_RSA = "$env:USERPROFILE\.ssh\id_rsa"
    
    if (-not (Test-Path $SSH_KEY_PATH) -and -not (Test-Path $SSH_KEY_PATH_RSA)) {
        Write-Host ""
        Write-Host "未检测到SSH密钥" -ForegroundColor Yellow
        $GENERATE_KEY = Read-Host "是否生成新的SSH密钥? (y/n)"
        if ($GENERATE_KEY -eq "y") {
            $SSH_EMAIL = Read-Host "请输入用于SSH密钥的邮箱地址"
            # 生成SSH密钥（无密码）
            if (Test-Path $SSH_KEY_PATH) {
                Remove-Item $SSH_KEY_PATH -Force -ErrorAction SilentlyContinue
                Remove-Item "$SSH_KEY_PATH.pub" -Force -ErrorAction SilentlyContinue
            }
            $emptyPass = ""
            & ssh-keygen -t ed25519 -C $SSH_EMAIL -f $SSH_KEY_PATH -q -N $emptyPass
            if ($LASTEXITCODE -eq 0) {
                Write-Host "SSH密钥已生成: $SSH_KEY_PATH" -ForegroundColor Green
                Write-Host ""
                Write-Host "请将以下公钥添加到GitLab:" -ForegroundColor Yellow
                if ($GITLAB_SERVER -eq "gitlab.com") {
                    Write-Host "1. 访问: https://gitlab.com/-/profile/keys" -ForegroundColor Cyan
                } else {
                    Write-Host "1. 访问: ${GITLAB_PROTOCOL}://$GITLAB_SERVER/-/profile/keys" -ForegroundColor Cyan
                }
                Write-Host "2. 点击 'Add new key'" -ForegroundColor Cyan
                Write-Host "3. 复制以下公钥内容并粘贴:" -ForegroundColor Cyan
                Write-Host ""
                Get-Content "$SSH_KEY_PATH.pub"
                Write-Host ""
                $CONFIRM_KEY = Read-Host "已添加SSH密钥到GitLab? (y/n)"
                if ($CONFIRM_KEY -ne "y") {
                    Write-Host "警告: 请先添加SSH密钥到GitLab，否则推送将失败" -ForegroundColor Yellow
                }
            } else {
                Write-Host "SSH密钥生成失败，将使用HTTPS方式" -ForegroundColor Red
                $USE_SSH = $false
            }
        } else {
            Write-Host "将使用HTTPS方式连接" -ForegroundColor Yellow
            $USE_SSH = $false
        }
    } else {
        if (Test-Path $SSH_KEY_PATH) {
            Write-Host "检测到SSH密钥: $SSH_KEY_PATH" -ForegroundColor Green
        } else {
            Write-Host "检测到SSH密钥: $SSH_KEY_PATH_RSA" -ForegroundColor Green
        }
    }
} else {
    $USE_SSH = $false
    Write-Host "已选择HTTPS连接方式" -ForegroundColor Green
    Write-Host ""
    Write-Host "提示: 推送时需要Personal Access Token" -ForegroundColor Yellow
    if ($GITLAB_SERVER -eq "gitlab.com") {
        Write-Host "获取Token: https://gitlab.com/-/profile/personal_access_tokens" -ForegroundColor Cyan
    } else {
        Write-Host "获取Token: ${GITLAB_PROTOCOL}://$GITLAB_SERVER/-/profile/personal_access_tokens" -ForegroundColor Cyan
    }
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
if ($USE_SSH) {
    $REPO_URL = "git@$GITLAB_SERVER`:$GITLAB_USERNAME/$REPO_NAME.git"
    Write-Host ""
    Write-Host "准备添加远程仓库 (SSH): $REPO_URL" -ForegroundColor Yellow
} else {
    $REPO_URL = "${GITLAB_PROTOCOL}://$GITLAB_SERVER/$GITLAB_USERNAME/$REPO_NAME.git"
    Write-Host ""
    Write-Host "准备添加远程仓库 ($GITLAB_PROTOCOL): $REPO_URL" -ForegroundColor Yellow
}
Write-Host ""
Write-Host "请先在GitLab上创建仓库:" -ForegroundColor Cyan
if ($GITLAB_SERVER -eq "gitlab.com") {
    Write-Host "  https://gitlab.com/projects/new" -ForegroundColor Cyan
} else {
    Write-Host "  ${GITLAB_PROTOCOL}://$GITLAB_SERVER/projects/new" -ForegroundColor Cyan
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
                if ($USE_SSH) {
                    Write-Host "你可以在 ${GITLAB_PROTOCOL}://$GITLAB_SERVER/$GITLAB_USERNAME/$REPO_NAME 查看你的代码" -ForegroundColor Cyan
                } else {
                    Write-Host "你可以在 ${GITLAB_PROTOCOL}://$GITLAB_SERVER/$GITLAB_USERNAME/$REPO_NAME 查看你的代码" -ForegroundColor Cyan
                }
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
