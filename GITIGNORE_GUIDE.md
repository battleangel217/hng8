# .gitignore Documentation

This `.gitignore` file has been added to the project to prevent unnecessary files from being committed to version control.

## What's Being Ignored

### 🐍 Python Files
- `__pycache__/` - Python bytecode cache
- `*.pyc`, `*.pyo` - Compiled Python files
- `*.egg-info/` - Egg package info
- `*.egg` - Egg packages
- `*.so` - Compiled C extensions

### 🔒 Virtual Environments
- `venv/` - Python virtual environment
- `ENV/`, `env/` - Alternative environment folders
- `.venv` - Hidden virtual environment

### 💻 IDE & Editor Files
- `.vscode/` - VS Code settings
- `.idea/` - PyCharm/IntelliJ settings
- `*.swp`, `*.swo` - Vim swap files
- `*.sublime-project/workspace` - Sublime Text files

### 🗄️ Django Specific
- `db.sqlite3` - Local database
- `*.log` - Log files
- `/media/` - Uploaded media files
- `/static/` - Collected static files
- `/staticfiles/` - Static files directory

### 🔐 Sensitive Files
- `.env` - Environment variables (NEVER commit!)
- `.env.local` - Local environment overrides
- `.env.*.local` - Environment-specific files

### 🧪 Testing Files
- `.coverage` - Code coverage data
- `.pytest_cache/` - Pytest cache
- `htmlcov/` - HTML coverage reports

### 🖥️ Operating System Files
- `.DS_Store` - macOS system files
- `Thumbs.db` - Windows thumbnail cache
- `._*` - macOS resource files

### 📦 Package Manager Files
- `node_modules/` - Node dependencies
- `*.lock` - Lock files (Pipfile.lock, etc.)

---

## Important Notes

### ⚠️ NEVER Commit
- `.env` file with credentials
- `db.sqlite3` production database
- `*.log` files
- `/media/` or `/static/` directories
- Virtual environment folder

### ✅ DO Commit
- `.env.example` - Template for credentials
- `requirements.txt` - Python dependencies
- `manage.py` - Django management script
- `api/` - Source code
- `hng_task8/` - Configuration files
- Documentation files (`.md`)

---

## Git Commands to Check

### See what will be ignored
```bash
git status --ignored
```

### Check if file will be ignored
```bash
git check-ignore -v filename
```

### Force add ignored file (if needed)
```bash
git add -f filename
```

### Remove file from Git but keep locally
```bash
git rm --cached filename
```

---

## If You Already Committed Ignored Files

If you accidentally committed files that should be ignored:

```bash
# Remove from Git without deleting local file
git rm --cached db.sqlite3
git rm --cached .env
git rm -r --cached venv/

# Create commit
git commit -m "Remove ignored files from tracking"

# Push to remote
git push
```

---

## Updated Project Files

```
✅ .gitignore              - Added (this file)
```

Your project is now protected from committing:
- Sensitive credentials
- Database files
- Virtual environments
- IDE configurations
- Temporary/cache files
- OS-specific files

**Good to go!** 🎉
