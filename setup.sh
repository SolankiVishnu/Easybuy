#!/bin/bash
echo "================================================"
echo "  EasyBuy - Django Ecommerce Setup"
echo "================================================"

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install requirements
echo "Installing dependencies..."
pip install -r requirements.txt

# Run migrations
echo "Running database migrations..."
python manage.py makemigrations accounts
python manage.py makemigrations products
python manage.py makemigrations cart
python manage.py makemigrations orders
python manage.py makemigrations payments
python manage.py makemigrations core
python manage.py migrate

# Load sample categories
echo "Loading sample data..."
python manage.py loaddata fixtures/sample_categories.json

# Collect static files
python manage.py collectstatic --noinput

echo ""
echo "================================================"
echo "  Setup Complete!"
echo "  Run: python manage.py createsuperuser"
echo "  Then: python manage.py runserver"
echo "  Visit: http://127.0.0.1:8000"
echo "  Admin: http://127.0.0.1:8000/admin"
echo "================================================"
