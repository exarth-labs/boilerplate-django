#!/bin/bash
# =============================================================================
# DJANGO BOILERPLATE - Create Superuser Script
# =============================================================================
# Description: Create Django admin superuser
# Usage: ./docs/bash/superuser.sh (from any directory)
# =============================================================================

set -e  # Exit on error

# Get the project root directory (2 levels up from docs/bash/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$PROJECT_ROOT"
echo "📁 Working in: $PROJECT_ROOT"

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "❌ Error: Virtual environment not found. Run setup.sh first."
    exit 1
fi

echo ""
echo "=========================================="
echo "   CREATE SUPERUSER"
echo "=========================================="
echo ""

python manage.py createsuperuser

echo ""
echo "=========================================="
echo "   ✅ SUPERUSER SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "You can now login at: /admin/"
echo ""

