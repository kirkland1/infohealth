#!/bin/bash
# Script to set up GitHub repository

echo "=========================================="
echo "GitHub Repository Setup"
echo "=========================================="
echo ""

# Check if remote already exists
if git remote get-url origin 2>/dev/null; then
    echo "⚠️  Remote 'origin' already exists:"
    git remote -v
    echo ""
    read -p "Do you want to update it? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Exiting. Remote unchanged."
        exit 0
    fi
fi

echo "Step 1: Create repository on GitHub"
echo "-----------------------------------"
echo "1. Go to: https://github.com/new"
echo "2. Repository name: InfoHealth (or your preferred name)"
echo "3. Choose: Public or Private"
echo "4. ⚠️  IMPORTANT: Do NOT initialize with README, .gitignore, or license"
echo "5. Click 'Create repository'"
echo ""
read -p "Press Enter after you've created the repository on GitHub..."

echo ""
echo "Step 2: Enter your GitHub username"
echo "-----------------------------------"
read -p "GitHub username: " GITHUB_USERNAME

if [ -z "$GITHUB_USERNAME" ]; then
    echo "❌ Username cannot be empty"
    exit 1
fi

echo ""
echo "Step 3: Choose repository visibility"
echo "-----------------------------------"
read -p "Is the repository public? (y/n) " -n 1 -r
echo ""

REPO_NAME="InfoHealth"

echo ""
echo "Step 4: Adding remote and pushing"
echo "-----------------------------------"

# Remove existing remote if any
git remote remove origin 2>/dev/null

# Add remote
echo "Adding remote: https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"

# Rename branch to main (if needed)
git branch -M main 2>/dev/null || git branch -M master main

# Push to GitHub
echo ""
echo "Pushing to GitHub..."
git push -u origin main

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Successfully pushed to GitHub!"
    echo "Repository URL: https://github.com/$GITHUB_USERNAME/$REPO_NAME"
else
    echo ""
    echo "❌ Push failed. Common issues:"
    echo "   - Repository doesn't exist on GitHub"
    echo "   - Authentication required (use GitHub CLI or SSH keys)"
    echo "   - Check: git remote -v"
fi
