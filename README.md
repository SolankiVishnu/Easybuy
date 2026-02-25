# EasyBuy - Full Stack Django Ecommerce

A production-ready ecommerce web application built with Django and a modern Purple-themed UI.

## 🚀 Features

- **User Authentication** — Register, Login, OTP Password Reset
- **Product Management** — Categories, Subcategories, Variants, Multiple Images
- **Live Search** — AJAX-powered search with suggestions
- **Cart System** — Add/Remove, Quantity Update (AJAX), Save for Later, Coupons
- **Checkout** — Address Selection, Multiple Payment Methods
- **Razorpay Integration** — Mock Razorpay payment gateway
- **Order Management** — Track orders, Order history, Cancel orders
- **Wishlist** — AJAX wishlist toggle
- **Reviews & Ratings** — Star ratings, Verified purchase badges
- **Admin Panel** — Full Django admin with custom configurations
- **Responsive UI** — Mobile-first Purple-themed design

## ⚙️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django 4.2 (Python) |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Database | SQLite (dev) → PostgreSQL (prod) |
| Payments | Razorpay (Mock) |
| Storage | Local Media (extendable to AWS S3) |

## 📁 Project Structure

```
easybuy/
├── manage.py
├── requirements.txt
├── easybuy/          # Main config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/         # Auth, profiles
├── products/         # Products, categories, reviews, wishlist
├── cart/             # Cart, AJAX updates, coupons
├── orders/           # Checkout, order management, addresses
├── payments/         # Razorpay integration
├── core/             # Homepage, context processors
├── templates/        # All HTML templates
│   ├── base.html
│   ├── core/
│   ├── accounts/
│   ├── products/
│   ├── cart/
│   ├── orders/
│   ├── payments/
│   └── partials/
├── static/
│   ├── css/style.css
│   └── js/main.js
└── media/            # User uploaded files
```

## 🛠️ Setup & Run

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations
python manage.py makemigrations
python manage.py migrate

# 4. Create superuser
python manage.py createsuperuser

# 5. Load sample data (optional)
python manage.py loaddata fixtures/sample_data.json

# 6. Run server
python manage.py runserver
```

Visit: http://127.0.0.1:8000
Admin: http://127.0.0.1:8000/admin

## 💳 Razorpay Setup (Production)

1. Create account at https://razorpay.com
2. Get API keys from Dashboard → Settings → API Keys
3. Update `settings.py`:
   ```python
   RAZORPAY_KEY_ID = 'rzp_live_your_key'
   RAZORPAY_KEY_SECRET = 'your_secret'
   ```

## 📱 Pages

| Page | URL |
|------|-----|
| Home | `/` |
| Products | `/products/` |
| Product Detail | `/products/<slug>/` |
| Search | `/products/search/?q=...` |
| Cart | `/cart/` |
| Checkout | `/orders/checkout/` |
| Order History | `/orders/history/` |
| Profile | `/accounts/profile/` |
| Wishlist | `/products/wishlist/` |
| Admin | `/admin/` |

## 🎨 Theme

Primary color: **Purple (#7c3aed)**  
Payment gateway: **Razorpay (Mock)**

---
Built with ❤️ using Django
