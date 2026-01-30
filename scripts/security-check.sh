#!/bin/bash
# =============================================================================
# Linly-Talker Security Check Script
# =============================================================================
# This script performs security checks:
# 1. Dependency vulnerability scanning with pip-audit
# 2. .env file protection verification
# 3. Git tracking check for sensitive files
#
# Usage: ./scripts/security-check.sh
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=========================================="
echo "  Linly-Talker Security Check"
echo "=========================================="
echo ""

# Track overall status
ERRORS=0
WARNINGS=0

# -----------------------------------------------------------------------------
# 1. Check pip-audit installation
# -----------------------------------------------------------------------------
echo "[1/4] Checking pip-audit..."

if command -v pip-audit &> /dev/null; then
    echo -e "  ${GREEN}✓${NC} pip-audit is installed"
else
    echo -e "  ${YELLOW}!${NC} pip-audit not found, installing..."
    pip install pip-audit --quiet
    if [ $? -eq 0 ]; then
        echo -e "  ${GREEN}✓${NC} pip-audit installed successfully"
    else
        echo -e "  ${RED}✗${NC} Failed to install pip-audit"
        ERRORS=$((ERRORS + 1))
    fi
fi

# -----------------------------------------------------------------------------
# 2. Run dependency vulnerability scan
# -----------------------------------------------------------------------------
echo ""
echo "[2/4] Scanning dependencies for vulnerabilities..."

if command -v pip-audit &> /dev/null; then
    # Run pip-audit and capture output
    AUDIT_OUTPUT=$(pip-audit --desc 2>&1) || true

    if echo "$AUDIT_OUTPUT" | grep -q "No known vulnerabilities found"; then
        echo -e "  ${GREEN}✓${NC} No known vulnerabilities found"
    elif echo "$AUDIT_OUTPUT" | grep -q "Found"; then
        echo -e "  ${YELLOW}!${NC} Vulnerabilities detected:"
        echo "$AUDIT_OUTPUT" | head -20
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "  ${GREEN}✓${NC} Scan completed"
        echo "$AUDIT_OUTPUT" | head -10
    fi
else
    echo -e "  ${YELLOW}!${NC} Skipping (pip-audit not available)"
    WARNINGS=$((WARNINGS + 1))
fi

# -----------------------------------------------------------------------------
# 3. Check .env protection in .gitignore
# -----------------------------------------------------------------------------
echo ""
echo "[3/4] Checking .env protection..."

if [ -f ".gitignore" ]; then
    if grep -q "^\.env$" .gitignore 2>/dev/null || grep -q "^\.env\*" .gitignore 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} .env is listed in .gitignore"
    else
        echo -e "  ${RED}✗${NC} WARNING: .env is NOT in .gitignore!"
        echo "      Add '.env' to your .gitignore file"
        WARNINGS=$((WARNINGS + 1))
    fi
else
    echo -e "  ${YELLOW}!${NC} No .gitignore file found"
    WARNINGS=$((WARNINGS + 1))
fi

# -----------------------------------------------------------------------------
# 4. Check if .env is tracked by git
# -----------------------------------------------------------------------------
echo ""
echo "[4/4] Checking for .env exposure..."

if [ -d ".git" ]; then
    if git ls-files --error-unmatch .env &> /dev/null; then
        echo -e "  ${RED}✗${NC} CRITICAL: .env is tracked by git!"
        echo "      Run: git rm --cached .env"
        echo "      Then commit the change"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "  ${GREEN}✓${NC} .env is not tracked by git"
    fi

    # Also check for .env in staged files
    if git diff --cached --name-only 2>/dev/null | grep -q "^\.env$"; then
        echo -e "  ${RED}✗${NC} CRITICAL: .env is staged for commit!"
        echo "      Run: git reset HEAD .env"
        ERRORS=$((ERRORS + 1))
    fi
else
    echo -e "  ${YELLOW}!${NC} Not a git repository, skipping git checks"
fi

# -----------------------------------------------------------------------------
# 5. Additional security checks
# -----------------------------------------------------------------------------
echo ""
echo "[Bonus] Additional checks..."

# Check for hardcoded API keys in Python files
echo "  Scanning for potential hardcoded secrets..."
HARDCODED=$(grep -r "sk-[a-zA-Z0-9]\{20,\}" --include="*.py" . 2>/dev/null | grep -v ".env" | grep -v "example" | head -5) || true
if [ -n "$HARDCODED" ]; then
    echo -e "  ${YELLOW}!${NC} Potential hardcoded API keys found:"
    echo "$HARDCODED"
    WARNINGS=$((WARNINGS + 1))
else
    echo -e "  ${GREEN}✓${NC} No obvious hardcoded API keys found"
fi

# Check logs directory permissions
if [ -d "logs" ]; then
    echo -e "  ${GREEN}✓${NC} logs/ directory exists"
else
    echo -e "  ${YELLOW}!${NC} logs/ directory not found (will be created on first run)"
fi

# -----------------------------------------------------------------------------
# Summary
# -----------------------------------------------------------------------------
echo ""
echo "=========================================="
echo "  Security Check Summary"
echo "=========================================="

if [ $ERRORS -gt 0 ]; then
    echo -e "  ${RED}ERRORS: $ERRORS${NC}"
fi

if [ $WARNINGS -gt 0 ]; then
    echo -e "  ${YELLOW}WARNINGS: $WARNINGS${NC}"
fi

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "  ${GREEN}All checks passed!${NC}"
    exit 0
elif [ $ERRORS -gt 0 ]; then
    echo ""
    echo -e "  ${RED}Please fix the errors above before proceeding.${NC}"
    exit 1
else
    echo ""
    echo -e "  ${YELLOW}Review the warnings above.${NC}"
    exit 0
fi
