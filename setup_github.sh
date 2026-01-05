#!/bin/bash
# GitHub远程仓库连接脚本
# Windows用户请在PowerShell中运行相应的命令

echo "=== GitHub远程仓库连接脚本 ==="
echo ""

# 检查是否在项目目录
if [ ! -f "run.py" ]; then
    echo "错误: 请在项目根目录运行此脚本"
    exit 1
fi

# 配置用户信息
echo "1. 配置Git用户信息..."
git config user.email "3047212013@qq.com"
echo "已设置邮箱: 3047212013@qq.com"

# 提示用户输入GitHub用户名
read -p "请输入你的GitHub用户名: " GITHUB_USERNAME
git config user.name "$GITHUB_USERNAME"
echo "已设置用户名: $GITHUB_USERNAME"

# 提示用户输入仓库名
read -p "请输入GitHub仓库名 (默认: health-analysis-system): " REPO_NAME
REPO_NAME=${REPO_NAME:-health-analysis-system}

# 检查当前分支
CURRENT_BRANCH=$(git branch --show-current)
echo ""
echo "当前分支: $CURRENT_BRANCH"

# 切换到main分支（如果不在main）
if [ "$CURRENT_BRANCH" != "main" ]; then
    read -p "是否切换到main分支? (y/n): " SWITCH_BRANCH
    if [ "$SWITCH_BRANCH" = "y" ]; then
        git checkout -b main 2>/dev/null || git checkout main
        echo "已切换到main分支"
    fi
fi

# 检查是否有未提交的更改
if [ -n "$(git status --porcelain)" ]; then
    echo ""
    echo "检测到未提交的更改"
    read -p "是否提交所有更改? (y/n): " COMMIT_CHANGES
    if [ "$COMMIT_CHANGES" = "y" ]; then
        git add .
        read -p "输入提交信息 (默认: 初始提交): " COMMIT_MSG
        COMMIT_MSG=${COMMIT_MSG:-初始提交}
        git commit -m "$COMMIT_MSG"
        echo "已提交更改"
    fi
fi

# 移除旧的远程仓库（如果存在）
if git remote | grep -q "origin"; then
    echo ""
    echo "发现已存在的远程仓库配置"
    read -p "是否移除旧的远程仓库? (y/n): " REMOVE_OLD
    if [ "$REMOVE_OLD" = "y" ]; then
        git remote remove origin
        echo "已移除旧的远程仓库"
    fi
fi

# 添加新的远程仓库
REPO_URL="https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
echo ""
echo "准备添加远程仓库: $REPO_URL"
read -p "确认添加? (y/n): " ADD_REMOTE
if [ "$ADD_REMOTE" = "y" ]; then
    git remote add origin "$REPO_URL"
    echo "已添加远程仓库"
    
    # 验证远程仓库
    echo ""
    echo "远程仓库配置:"
    git remote -v
    
    # 询问是否推送
    echo ""
    read -p "是否推送到远程仓库? (y/n): " PUSH_REMOTE
    if [ "$PUSH_REMOTE" = "y" ]; then
        CURRENT_BRANCH=$(git branch --show-current)
        git push -u origin "$CURRENT_BRANCH"
        echo ""
        echo "推送完成！"
        echo "你可以在 https://github.com/$GITHUB_USERNAME/$REPO_NAME 查看你的代码"
    fi
fi

echo ""
echo "脚本执行完成！"










