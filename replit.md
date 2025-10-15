# B.C POS - BlackCelestial Developers Point of Sale System

## Overview
A comprehensive Flask-based Point of Sale system with role-based access control, inventory management, sales tracking, expense tracking with receipt images, mixed payment options (Cash + M-Pesa), and automated Excel export. Built with Python, Flask, SQLite, and Bootstrap 5.

**Branding**: B.C POS (BlackCelestial Developers) with custom logo branding throughout the application.

## Project Status
**Current State**: Fully functional POS system with admin and employee roles, Kenyan Shillings currency support
**Environment**: Successfully configured and running in Replit environment with production deployment ready
**Last Updated**: October 14, 2025
**Recent Changes**: 
- GitHub repository imported and configured for Replit environment
- Integrated B.C POS logo and branding across all templates
- Added favicon for professional appearance
- Improved form accessibility with autocomplete attributes
- Production deployment configured with Gunicorn
- Flask server running on port 5000 with proper host configuration (0.0.0.0)

## Features

### User Management
- **Admin Role**: Full system access including product management, expense tracking, and analytics
- **Employee Role**: Limited access for sales operations and viewing own sales history
- Role-based access control with secure authentication

### Admin Features
- **Dashboard**: Real-time overview with enhanced profit calculation (SP - BP - EXPE)
  - Displays Selling Price, Buying Cost, Expenses, and Final Profit separately
  - Shows profit formula: Profit = SP - BP - EXPE
  - Low stock alerts and product statistics
- **Product Management**: 
  - Add, edit, delete products with image upload support
  - **NEW**: Buying Price (BP) tracking for accurate profit calculation
  - Selling price and buying price fields for each product
- **Stock Management**: Track inventory levels with low stock warnings
- **Expense Tracking**: 
  - Record daily expenses with optional receipt/M-Pesa transaction image evidence
  - **NEW**: Recurring Expenses Management (rent, electricity, Wi-Fi, etc.)
  - Toggle active/inactive recurring expenses
  - Frequency options: daily, weekly, monthly
- **Sales Analytics**: View all sales, top-selling products, payment breakdowns, and detailed reports
- **Profit Calculation**: **ENHANCED** - Formula: Profit = SP - BP - EXPE
  - SP = Total Selling Price (revenue from sales)
  - BP = Total Buying Cost (cost of goods sold)
  - EXPE = Total Expenses (daily + active recurring)
  - PROF = Final Profit
- **Excel Export**: Export daily sales to Excel (.xlsx) with full payment details

### Employee Features
- **Sales Interface**: **NEW** Shopping cart system for multiple items per sale
  - Add multiple products to cart before checkout
  - View cart with running total
  - Adjust quantities or remove items
  - Product search and visual catalog
- **Mixed Payment Options**: Accept Cash + M-Pesa payments (or either individually)
- **Payment Validation**: Automatic validation that payment matches cart total
- **Product Catalog**: Visual product grid with images, prices, and stock levels
- **Sales Recording**: Process multi-item sales with automatic stock deduction
- **Sales History**: View personal sales transactions with payment breakdown

## Tech Stack
- **Backend**: Python 3.11, Flask 3.1.2
- **Authentication**: Flask-Login with password hashing (Werkzeug)
- **Database**: SQLite (local, no external dependencies)
- **Frontend**: Bootstrap 5, Bootstrap Icons
- **Template Engine**: Jinja2
- **Excel Export**: OpenPyxl for Excel file generation

## Database Schema

### Tables
1. **users**: User accounts with role-based access (admin/employee)
2. **products**: Product catalog with name, price, **buying_price**, stock, image, description
3. **sales**: Sales transactions with automatic stock tracking + payment breakdown
   - Fields: cash_amount, mpesa_amount, payment_mode
4. **expenses**: Business expense records with optional image evidence
5. **cart**: Shopping cart for multi-item sales (user_id, product_id, quantity, price, subtotal)
6. **recurring_expenses**: Recurring expenses (name, amount, frequency, active status)

## Default Accounts
- **Admin**: admin@pos.com / admin123
- **Employee**: employee@pos.com / employee123

## Currency
All amounts are displayed in **Kenyan Shillings (KES)**

## Project Structure
```
.
├── app.py                    # Main Flask application
├── pos_system.db             # SQLite database (auto-created)
├── templates/                # HTML templates
│   ├── base.html            # Base template with navigation & B.C POS branding
│   ├── login.html           # Login page with logo
│   ├── admin/               # Admin interface templates
│   │   ├── dashboard.html   # Dashboard with export button
│   │   ├── products.html    # Product management
│   │   ├── expenses.html    # Expenses with image evidence
│   │   └── sales.html       # Sales with payment breakdown
│   └── employee/            # Employee interface templates
│       ├── sell.html        # Sales with mixed payment options
│       └── sales.html       # Personal sales history
└── static/
    ├── logo.jpg             # B.C POS logo (favicon & app branding)
    └── uploads/             # Product images & expense receipts
```

## Running the Application

### Development
The application runs automatically via the POS Server workflow on port 5000.
- Development server: Flask built-in server (debug mode enabled)
- Access via the Replit webview preview

### Production Deployment
The application is configured for Replit deployment using:
- **WSGI Server**: Gunicorn (production-ready)
- **Port**: 5000 (0.0.0.0 binding for Replit's proxy)
- **Command**: `gunicorn --bind=0.0.0.0:5000 --reuse-port app:app`
- **Deployment Type**: Autoscale (stateless, scales based on traffic)

## Key Functionality

### Latest Enhanced Features (October 2025 Update)

#### 1. Shopping Cart System ✨ NEW
- **Multi-Item Sales**: Add multiple products to cart before checkout
- **Cart Management**: Add, remove, adjust quantities in real-time
- **Visual Cart Display**: Shows all items, quantities, prices, and running total
- **Checkout**: Process entire cart with mixed payment options
- **Stock Validation**: Prevents checkout if insufficient stock for any item

#### 2. Enhanced Profit Calculation ✨ NEW
- **Formula**: Profit = SP - BP - EXPE
  - **SP (Selling Price)**: Total revenue from sales
  - **BP (Buying Price)**: Cost of goods sold (calculated from product buying prices)
  - **EXPE (Expenses)**: Daily expenses + active recurring expenses
  - **PROF (Profit)**: Final profit after all costs
- **Dashboard Display**: Shows all components separately for transparency
- **Buying Price Tracking**: Each product has both selling and buying price

#### 3. Recurring Expenses Management ✨ NEW
- **Automated Expense Tracking**: Set up recurring expenses like rent, electricity, Wi-Fi
- **Frequency Options**: Daily, weekly, or monthly recurring expenses
- **Active/Inactive Toggle**: Easily activate or deactivate recurring expenses
- **Automatic Inclusion**: Active recurring expenses automatically included in profit calculation
- **Full CRUD**: Add, edit, toggle, and delete recurring expenses

#### 4. Expense Image Evidence
- Admin can upload receipt/M-Pesa transaction screenshots when adding expenses
- View expense receipts directly from the expenses list
- Helps with record-keeping and audit trails

#### 5. Mixed Payment Options (Cash + M-Pesa)
- Employees can split payments between Cash and M-Pesa
- Real-time payment validation ensures total matches sale amount
- Payment breakdown stored in database and shown in reports
- All payments in Kenyan Shillings (KES)

#### 6. Daily Sales Excel Export
- Export daily sales to Excel (.xlsx) format
- Includes: Sale ID, Date, Product, Quantity, Total, Cash Amount, M-Pesa Amount, Payment Mode, Sold By
- Accessible from admin dashboard and sales page
- Can export specific date ranges

### Automated Features
- **Stock Management**: Sales automatically reduce product stock for all cart items
- **Profit Calculation**: Real-time calculation using formula: Profit = SP - BP - EXPE
  - Includes buying cost from products
  - Automatically includes active recurring expenses
- **Payment Validation**: System ensures payment amounts match cart totals
- **Low Stock Alerts**: Dashboard warnings when stock ≤ 3 units
- **Date Tracking**: All transactions timestamped automatically
- **Cart Persistence**: Cart items saved per user until checkout or manual clear

### Security
- Password hashing using Werkzeug security
- Session management with Flask-Login
- Role-based route protection
- Secure file upload handling for product images and expense receipts

## Future Enhancements
- ~~Shopping cart system for multiple items per sale~~ ✅ COMPLETED
- ~~Enhanced profit calculation (SP - BP - EXPE)~~ ✅ COMPLETED
- ~~Recurring expenses management~~ ✅ COMPLETED
- **Super Admin Account**: Create developer role with enhanced permissions
- **Product Edit Functionality**: Fix product editing UI
- **Account Management**: Admin can manage employee accounts, reset passwords
- **Forgot Password**: Password recovery system
- **Improved Formatting**: Remove KES prefix, add column totals in sales history
- Google Sheets API integration for automatic daily export sync
- Email notifications for daily sales reports
- Advanced date filtering for reports (weekly/monthly)
- Receipt printing/PDF generation for completed sales
- Product categories and advanced filtering
- Data export (CSV/PDF) for reports
- Multi-user employee management
- Barcode scanning support
- Custom date range exports

## Dependencies
- flask==3.1.2
- flask-login==0.6.3
- werkzeug==3.1.3
- openpyxl==3.1.5
- gunicorn==23.0.0 (production WSGI server)
- gspread==6.2.1 (for future Google Sheets integration)
- oauth2client==4.1.3 (for future Google Sheets integration)

## Replit Environment Setup
- **Python Version**: 3.11
- **Port Configuration**: 5000 (configured for Replit's proxy)
- **Workflow**: POS Server (Flask development server)
- **Deployment**: Configured with Gunicorn for production autoscale deployment
- **Database**: SQLite (pos_system.db) - auto-initialized on first run
- **Logo**: B.C POS branding integrated throughout application
