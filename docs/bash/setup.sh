#!/bin/bash
# =============================================================================
# DJANGO BOILERPLATE - Initial Setup Script
# =============================================================================
# Description: Complete project setup including venv, dependencies, migrations
# Usage: ./docs/bash/setup.sh (from any directory)
# =============================================================================

set -e  # Exit on error

# Get the project root directory (2 levels up from docs/bash/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$PROJECT_ROOT"
echo "📁 Working in: $PROJECT_ROOT"

echo ""
echo "=========================================="
echo "   DJANGO BOILERPLATE - INITIAL SETUP"
echo "=========================================="
echo ""

# Step 1: Create virtual environment
echo "🔧 Step 1: Creating virtual environment..."
if ! python3 -c "import sys; sys.exit(sys.version_info < (3, 12))"; then
    echo "❌ Error: Python 3.12 or newer is needed."
    exit 1
fi
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "   ✅ Virtual environment created"
else
    echo "   ⏭️  Virtual environment already exists"
fi

# Step 2: Activate virtual environment
echo "🔧 Step 2: Activating virtual environment..."
source venv/bin/activate
echo "   ✅ Virtual environment activated"

# Step 3: Install requirements
echo "🔧 Step 3: Installing requirements..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt
echo "   ✅ Requirements installed"

# Step 4: Copy .env file if not exists
echo "🔧 Step 4: Setting up environment file..."
if [ ! -f ".env" ]; then
    cp docs/configs/.env.example .env
    echo "   ✅ .env file created from template"
else
    echo "   ⏭️  .env file already exists"
fi

# Step 5: Apply migrations
echo "🔧 Step 5: Applying migrations..."
python manage.py migrate
echo "   ✅ Migrations applied"

# Step 6: Collect static files
echo "🔧 Step 6: Collecting static files..."
python manage.py collectstatic --noinput
echo "   ✅ Static files collected"

# Step 7: Create superuser (optional)
echo ""
read -p "🔧 Step 7: Do you want to create a superuser? (y/N): " create_superuser

if [[ "$create_superuser" == "y" || "$create_superuser" == "Y" ]]; then
    python manage.py createsuperuser
else
    echo "   ⏭️  Skipping superuser creation"
fi

echo ""
echo "=========================================="
echo "   ✅ SETUP COMPLETE!"
echo "=========================================="
echo ""
echo "To start the server, run:"
echo "  source venv/bin/activate"
echo "  python manage.py runserver"
echo ""
