# Git Workflow Guide 🔧

This guide covers how to work with your Fantasy Football Bot repository using Git and GitLab.

## Initial Setup 🚀

### 1. Run the Git Setup Script

```bash
chmod +x setup-git.sh
./setup-git.sh
```

This script will:
- Set up SSH authentication with GitLab
- Initialize the Git repository
- Create the initial commit
- Push to GitLab

### 2. Manual SSH Setup (Alternative)

If you prefer to set up SSH manually:

```bash
# Generate SSH key
ssh-keygen -t ed25519 -C "your-email@example.com"

# Add key to SSH agent
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519

# Copy public key to GitLab
cat ~/.ssh/id_ed25519.pub
```

Then add the public key to GitLab: Settings → SSH Keys

## Daily Workflow 📅

### Making Changes

```bash
# Check status
git status

# Add specific files
git add fantasy_bot_main.py
git add README.md

# Or add all changes
git add .

# Commit with descriptive message
git commit -m "Add injury tracking with duplicate prevention

- Implement smart deduplication for injury reports
- Add hourly status updates to admin channel
- Fix Docker volume configuration for data persistence"

# Push to GitLab
git push
```

### Viewing History

```bash
# View commit history
git log --oneline

# View changes in last commit
git show

# View changes in specific file
git log -p fantasy_bot_main.py
```

### Working with Branches

```bash
# Create and switch to new branch
git checkout -b feature/new-notification-types

# Make changes and commit
git add .
git commit -m "Add support for draft notifications"

# Push branch to GitLab
git push -u origin feature/new-notification-types

# Switch back to main branch
git checkout main

# Merge branch (after testing)
git merge feature/new-notification-types
git push
```

## Configuration Management 🔧

### Safe Configuration Handling

**❌ Never commit sensitive data:**
```bash
# DON'T do this - it commits secrets!
git add config.yaml  # Contains bot tokens and API keys
```

**✅ Use the template system:**
```bash
# Update the template when adding new config options
git add config.yaml.template
git commit -m "Add new injury tracking configuration options"
```

### Environment-Specific Configs

For different environments, create separate config files:

```bash
# Development
cp config.yaml.template config.development.yaml
# Fill in development credentials

# Production
cp config.yaml.template config.production.yaml  
# Fill in production credentials

# Use symlinks or environment variables to switch
ln -sf config.production.yaml config.yaml
```

## Deployment Workflow 🚀

### Development to Production

```bash
# 1. Test changes locally
python fantasy_bot_main.py

# 2. Test with Docker
./run-docker.sh
./docker-manage.sh logs

# 3. Commit and push changes
git add .
git commit -m "Fix token refresh bug in production environment"
git push

# 4. Deploy to production server
ssh your-server
cd fantasy-football-bot
git pull
./docker-manage.sh update
```

### Release Workflow

```bash
# Create release branch
git checkout -b release/v1.2.0

# Update version information
echo "v1.2.0" > VERSION
git add VERSION
git commit -m "Bump version to v1.2.0"

# Merge to main
git checkout main
git merge release/v1.2.0

# Create tag
git tag -a v1.2.0 -m "Release v1.2.0: Add injury tracking and improved Discord integration"
git push origin v1.2.0
git push
```

## Backup and Recovery 💾

### Backup Repository

```bash
# Clone repository to backup location
git clone --mirror git@gitlab.com:yourusername/fantasy-football-bot.git backup/

# Or create bundle
git bundle create fantasy-bot-backup.bundle --all
```

### Recovery

```bash
# Restore from bundle
git clone fantasy-bot-backup.bundle fantasy-football-bot
cd fantasy-football-bot
git remote add origin git@gitlab.com:yourusername/fantasy-football-bot.git
```

## Collaboration 👥

### Working with Team Members

```bash
# Add collaborator's changes
git pull

# Resolve conflicts if they occur
git status  # Shows conflicted files
# Edit files to resolve conflicts
git add resolved-file.py
git commit -m "Resolve merge conflict in bot configuration"

# Push resolved changes
git push
```

### Code Review Process

```bash
# Create feature branch
git checkout -b feature/improve-error-handling

# Make changes and push
git add .
git commit -m "Improve error handling for Yahoo API timeouts"
git push -u origin feature/improve-error-handling
```

Then create a Merge Request in GitLab for code review.

## Security Best Practices 🔒

### Protecting Sensitive Data

1. **Never commit secrets:**
   - Bot tokens
   - API keys  
   - Database passwords
   - SSH private keys

2. **Use .gitignore:**
   ```bash
   # Check what's ignored
   git check-ignore -v config.yaml
   ```

3. **Environment variables for production:**
   ```bash
   # Use environment variables instead of config files
   export DISCORD_BOT_TOKEN="your-token-here"
   export YAHOO_CLIENT_SECRET="your-secret-here"
   ```

### Audit Repository

```bash
# Check for accidentally committed secrets
git log -p | grep -i "token\|password\|secret\|key"

# Remove file from history (if secrets were committed)
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch config.yaml' \
  --prune-empty --tag-name-filter cat -- --all
```

## Common Issues & Solutions 🛠️

### SSH Authentication Problems

```bash
# Test SSH connection
ssh -T git@gitlab.com

# Add SSH key to agent
ssh-add ~/.ssh/id_ed25519

# Check SSH agent
ssh-add -l
```

### Merge Conflicts

```bash
# View conflicted files
git status

# Use merge tool
git mergetool

# Or resolve manually
vim conflicted-file.py
git add conflicted-file.py
git commit
```

### Accidentally Committed Secrets

```bash
# Remove from staging
git reset HEAD config.yaml

# Remove from last commit (if not pushed)
git reset --soft HEAD~1
git reset HEAD config.yaml
git commit -m "Fix commit without secrets"

# If already pushed - contact team to rotate secrets
```

## Useful Aliases 📝

Add to `~/.gitconfig`:

```ini
[alias]
    st = status
    co = checkout
    br = branch
    ci = commit
    unstage = reset HEAD --
    last = log -1 HEAD
    visual = !gitk
    lg = log --oneline --graph --decorate --all
    pushf = push --force-with-lease
```

Then use:
```bash
git st           # git status
git lg           # pretty log
git last         # show last commit
```

## GitLab-Specific Features 🦊

### CI/CD Pipeline

Create `.gitlab-ci.yml`:
```yaml
stages:
  - test
  - build
  - deploy

test:
  stage: test
  script:
    - python -m pytest tests/
  only:
    - merge_requests

build:
  stage: build  
  script:
    - docker build -t fantasy-bot .
  only:
    - main

deploy:
  stage: deploy
  script:
    - ./deploy.sh
  only:
    - main
  when: manual
```

### Issue Tracking

Link commits to issues:
```bash
git commit -m "Fix token refresh bug

Closes #15
See #12"
```

This helps track which commits solve which problems.

---

**Remember: Keep your secrets safe and your commits clean! 🔐**
