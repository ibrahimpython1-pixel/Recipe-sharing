# 🍳 Recipe Share - Share Your Culinary Masterpieces

A modern, feature-rich web application for food lovers to discover, create, and share delicious recipes with the world!

## 🌟 Live Demo

[Live Demo Coming Soon](#)

## ✨ Features

### 🎯 Core Features
- **User Authentication** - Register, login, and manage your profile
- **Create & Share Recipes** - Add detailed recipes with ingredients, instructions, and images
- **Image Upload** - Upload recipe images (JPG, PNG, GIF) instead of using URLs
- **Category System** - Organize recipes with custom categories
- **Favorites** - Save your favorite recipes for later
- **Ratings & Reviews** - Rate recipes and leave detailed reviews
- **Search Functionality** - Search by ingredients or recipe names
- **User Profiles** - View all recipes shared by a user

### 🎨 Advanced Features
- **Custom Categories** - Users can create their own categories with custom icons
- **Delete Categories** - Remove custom categories (recipes become uncategorized)
- **Smart Search** - Search by multiple ingredients separated by commas
- **Autocomplete** - Ingredient suggestions while typing
- **AJAX Favorites** - Add/remove favorites without page reload
- **Pagination** - Browse through recipes efficiently
- **Sorting** - Sort by newest or top-rated
- **Responsive Design** - Works perfectly on mobile, tablet, and desktop

### 🎯 Upcoming Features
- [ ] Recipe Comments System
- [ ] Shopping List Generator
- [ ] Meal Planner Calendar
- [ ] PDF Recipe Export
- [ ] Social Sharing
- [ ] Email Notifications
- [ ] Dark Mode Toggle

## 🛠️ Technology Stack

### Backend
- **Python 3.11+** - Main programming language
- **Flask 2.3+** - Web framework
- **SQLAlchemy** - ORM for database operations
- **Flask-Login** - User session management
- **SQLite** - Database (can be upgraded to PostgreSQL)

### Frontend
- **Bootstrap 5** - Responsive UI framework
- **Bootstrap Icons** - Beautiful icon set
- **jQuery** - DOM manipulation and AJAX
- **Custom CSS** - Professional gradients and animations

### Development Tools
- **Flask Debug Mode** - Development server with auto-reload
- **Werkzeug** - WSGI utilities

## 📦 Installation Guide

### Prerequisites

Make sure you have the following installed:
- Python 3.11 or higher
- pip (Python package manager)
- Git (optional)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/recipe-share.git
cd recipe-share

Step 2: Create Virtual Environment
Windows:
python -m venv venv
venv\Scripts\activate

Mac/Linux:
python3 -m venv venv
source venv/bin/activate

Step 3: Install Dependencies
pip install -r requirements.txt

Step 4: Configure Environment Variables
Create a .env file in the root directory:

SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///recipe.db
FLASK_APP=app.py
FLASK_ENV=development


Step 5: Initialize Database

python
>>> from app import db
>>> db.create_all()
>>> exit()

Step 6: Run the Application
python app.py
The application will start at http://127.0.0.1:5000

📁 Project Structure
recipe_share/
├── app.py                 # Main application file
├── models.py              # Database models
├── forms.py               # WTForms definitions
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── README.md              # Project documentation
├── templates/             # HTML templates
│   ├── base.html         # Base template
│   ├── index.html        # Homepage
│   ├── recipe_detail.html # Recipe view
│   ├── create_recipe.html # Create recipe form
│   ├── edit_recipe.html   # Edit recipe form
│   ├── search.html        # Search page
│   ├── login.html         # Login page
│   ├── register.html      # Registration page
│   ├── favorites.html     # Favorites page
│   ├── profile.html       # User profile
│   ├── create_category.html # Category creation
│   └── category_view.html  # Category recipes
├── static/                # Static files
│   ├── style.css         # Custom CSS
│   └── uploads/          # Uploaded images directory
└── instance/              # Database instance (auto-created)
    └── recipe.db          # SQLite database






