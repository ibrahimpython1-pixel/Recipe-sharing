from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, abort, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Recipe, Ingredient, Rating, Category, recipe_ingredients, favorites, recipe_categories
from forms import LoginForm, RegistrationForm, RecipeForm, SearchForm, RatingForm, CategoryForm
from config import Config
from sqlalchemy import func, or_
from functools import wraps
import functools
import json
import os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

# Image upload configuration
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Create default categories function
def create_default_categories():
    default_categories = [
        ('Breakfast', 'bi-egg-fried', True),
        ('Lunch', 'bi-basket', True),
        ('Dinner', 'bi-moon-stars', True),
        ('Dessert', 'bi-cake', True),
        ('Vegetarian', 'bi-tree', True),
        ('Vegan', 'bi-flower1', True),
        ('Quick Meals', 'bi-clock', True),
        ('Healthy', 'bi-heart', True),
        ('Soups', 'bi-tsunami', True),
        ('Drinks', 'bi-cup-straw', True)
    ]
    
    for cat_name, cat_icon, is_default in default_categories:
        existing = Category.query.filter_by(name=cat_name).first()
        if not existing:
            category = Category(name=cat_name, icon=cat_icon, created_by=None, is_default=is_default)
            db.session.add(category)
    
    db.session.commit()

# Create tables
with app.app_context():
    db.create_all()
    create_default_categories()

# Helper decorator
def owner_required(f):
    @functools.wraps(f)
    def decorated_function(recipe_id, *args, **kwargs):
        recipe = db.session.get(Recipe, recipe_id)
        if recipe is None:
            abort(404)
        if recipe.user_id != current_user.id:
            abort(403)
        return f(recipe, *args, **kwargs)
    return decorated_function

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    sort_by = request.args.get('sort', 'newest')
    category_id = request.args.get('category', type=int)
    
    query = Recipe.query
    
    # Filter by category if specified
    if category_id:
        query = query.join(recipe_categories).filter(recipe_categories.c.category_id == category_id)
    
    if sort_by == 'rating':
        query = query.outerjoin(Rating).group_by(Recipe.id)\
            .order_by(func.avg(Rating.score).desc().nullslast(), Recipe.created_at.desc())
    else:
        query = query.order_by(Recipe.created_at.desc())
    
    recipes = query.paginate(page=page, per_page=12, error_out=False)
    
    # Get stats
    total_recipes = Recipe.query.count()
    total_ratings = Rating.query.count()
    categories = Category.query.all()
    
    return render_template('index.html', 
                         recipes=recipes, 
                         sort_by=sort_by,
                         total_recipes=total_recipes,
                         total_ratings=total_ratings,
                         categories=categories,
                         selected_category=category_id)

@app.route('/search', methods=['GET', 'POST'])
def search():
    form = SearchForm()
    recipes = []
    query = ''
    
    if request.method == 'POST' or request.args.get('query'):
        query = form.query.data if form.query.data else request.args.get('query', '')
        
        if query:
            search_terms = [term.strip().lower() for term in query.split(',')]
            
            # Search by ingredients (ANY match)
            recipes = Recipe.query.join(recipe_ingredients)\
                .join(Ingredient)\
                .filter(Ingredient.name.in_(search_terms))\
                .distinct()\
                .all()
            
            # Also search by title if no ingredients found
            if not recipes:
                recipes = Recipe.query.filter(
                    or_(
                        Recipe.title.ilike(f'%{query}%'),
                        Recipe.description.ilike(f'%{query}%')
                    )
                ).all()
            
            if not recipes:
                flash(f'No recipes found for "{query}". Try different ingredients!')
    
    return render_template('search.html', form=form, recipes=recipes, query=query)

@app.route('/recipe/<int:recipe_id>', methods=['GET', 'POST'])
def recipe_detail(recipe_id):
    recipe = db.session.get(Recipe, recipe_id)
    if recipe is None:
        abort(404)
    
    rating_form = RatingForm()
    user_rating = None
    
    if current_user.is_authenticated:
        user_rating = Rating.query.filter_by(
            user_id=current_user.id, 
            recipe_id=recipe.id
        ).first()
    
    if rating_form.validate_on_submit():
        if not current_user.is_authenticated:
            flash('Please login to rate recipes.')
            return redirect(url_for('login'))
        
        if user_rating:
            user_rating.score = int(rating_form.score.data)
            user_rating.review = rating_form.review.data
        else:
            rating = Rating(
                score=int(rating_form.score.data),
                review=rating_form.review.data,
                user_id=current_user.id,
                recipe_id=recipe.id
            )
            db.session.add(rating)
        
        db.session.commit()
        flash('Your rating has been submitted!')
        return redirect(url_for('recipe_detail', recipe_id=recipe.id))
    
    return render_template('recipe_detail.html', 
                         recipe=recipe, 
                         rating_form=rating_form,
                         user_rating=user_rating)

@app.route('/recipe/create', methods=['GET', 'POST'])
@login_required
def create_recipe():
    form = RecipeForm()
    
    # Populate category choices
    categories = Category.query.all()
    form.category.choices = [(0, '-- Select Category --')] + [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        recipe = Recipe(
            title=form.title.data,
            description=form.description.data,
            instructions=form.instructions.data,
            prep_time=form.prep_time.data,
            cook_time=form.cook_time.data,
            servings=form.servings.data,
            user_id=current_user.id
        )
        
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                recipe.image_filename = filename
        elif form.image_url.data:
            recipe.image_url = form.image_url.data
        
        db.session.add(recipe)
        db.session.flush()
        
        # Add category
        if form.category.data and form.category.data != 0:
            category = Category.query.get(form.category.data)
            if category:
                recipe.categories.append(category)
        
        # Process ingredients
        ingredients_json = request.form.get('ingredients_json')
        if ingredients_json:
            ingredients_data = json.loads(ingredients_json)
            
            for ing_data in ingredients_data:
                ingredient = Ingredient.query.filter_by(name=ing_data['name'].lower()).first()
                if not ingredient:
                    ingredient = Ingredient(name=ing_data['name'].lower())
                    db.session.add(ingredient)
                    db.session.flush()
                
                stmt = recipe_ingredients.insert().values(
                    recipe_id=recipe.id,
                    ingredient_id=ingredient.id,
                    quantity=ing_data.get('quantity', ''),
                    unit=ing_data.get('unit', '')
                )
                db.session.execute(stmt)
        
        db.session.commit()
        flash('Recipe created successfully!')
        return redirect(url_for('recipe_detail', recipe_id=recipe.id))
    
    return render_template('create_recipe.html', form=form)

@app.route('/recipe/<int:recipe_id>/edit', methods=['GET', 'POST'])
@login_required
@owner_required
def edit_recipe(recipe):
    form = RecipeForm(obj=recipe)
    
    # Populate category choices
    categories = Category.query.all()
    form.category.choices = [(0, '-- Select Category --')] + [(c.id, c.name) for c in categories]
    
    # Set current category
    if recipe.categories:
        form.category.data = recipe.categories[0].id
    
    if form.validate_on_submit():
        form.populate_obj(recipe)
        
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                if recipe.image_filename:
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], recipe.image_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                filename = secure_filename(f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                recipe.image_filename = filename
                recipe.image_url = None
        elif form.image_url.data:
            recipe.image_url = form.image_url.data
        
        # Update category
        recipe.categories.clear()
        if form.category.data and form.category.data != 0:
            category = Category.query.get(form.category.data)
            if category:
                recipe.categories.append(category)
        
        # Update ingredients
        ingredients_json = request.form.get('ingredients_json')
        if ingredients_json:
            ingredients_data = json.loads(ingredients_json)
            
            stmt = recipe_ingredients.delete().where(recipe_ingredients.c.recipe_id == recipe.id)
            db.session.execute(stmt)
            
            for ing_data in ingredients_data:
                ingredient = Ingredient.query.filter_by(name=ing_data['name'].lower()).first()
                if not ingredient:
                    ingredient = Ingredient(name=ing_data['name'].lower())
                    db.session.add(ingredient)
                    db.session.flush()
                
                stmt = recipe_ingredients.insert().values(
                    recipe_id=recipe.id,
                    ingredient_id=ingredient.id,
                    quantity=ing_data.get('quantity', ''),
                    unit=ing_data.get('unit', '')
                )
                db.session.execute(stmt)
        
        db.session.commit()
        flash('Recipe updated successfully!')
        return redirect(url_for('recipe_detail', recipe_id=recipe.id))
    
    return render_template('edit_recipe.html', form=form, recipe=recipe)

@app.route('/recipe/<int:recipe_id>/delete', methods=['POST'])
@login_required
@owner_required
def delete_recipe(recipe):
    if recipe.image_filename:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], recipe.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    db.session.delete(recipe)
    db.session.commit()
    flash('Recipe deleted successfully!')
    return redirect(url_for('index'))

@app.route('/recipe/<int:recipe_id>/favorite', methods=['POST'])
@login_required
def toggle_favorite(recipe_id):
    recipe = db.session.get(Recipe, recipe_id)
    if recipe is None:
        return jsonify({'error': 'Recipe not found'}), 404
    
    if current_user in recipe.favorited_by:
        recipe.favorited_by.remove(current_user)
        action = 'removed from'
    else:
        recipe.favorited_by.append(current_user)
        action = 'added to'
    
    db.session.commit()
    return jsonify({'status': 'success', 'action': action})

@app.route('/favorites')
@login_required
def user_favorites():
    recipes = current_user.favorite_recipes
    return render_template('favorites.html', recipes=recipes)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists.')
            return render_template('register.html', form=form)
        
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered.')
            return render_template('register.html', form=form)
        
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            flash('Welcome back!')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid username or password.')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.')
    return redirect(url_for('index'))

@app.route('/api/search/autocomplete')
def autocomplete_ingredients():
    term = request.args.get('term', '').lower()
    if len(term) < 2:
        return jsonify([])
    
    ingredients = Ingredient.query.filter(
        Ingredient.name.like(f'%{term}%')
    ).limit(10).all()
    
    return jsonify([{'id': ing.id, 'name': ing.name} for ing in ingredients])

@app.route('/api/recipe/<int:recipe_id>/ingredients')
def get_recipe_ingredients(recipe_id):
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        return jsonify({'error': 'Recipe not found'}), 404
    
    ingredients_data = []
    for ingredient in recipe.ingredients:
        info = recipe.get_ingredient_info(ingredient.id)
        ingredients_data.append({
            'name': ingredient.name,
            'quantity': info['quantity'],
            'unit': info['unit']
        })
    
    return jsonify(ingredients_data)

@app.route('/user/<username>')
def user_profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    return render_template('profile.html', user=user)

@app.route('/category/create', methods=['GET', 'POST'])
@login_required
def create_category():
    form = CategoryForm()
    if form.validate_on_submit():
        existing = Category.query.filter_by(name=form.name.data).first()
        if existing:
            flash('Category already exists!')
            return redirect(url_for('create_category'))
        
        category = Category(
            name=form.name.data,
            icon=form.icon.data,
            created_by=current_user.id,
            is_default=False
        )
        db.session.add(category)
        db.session.commit()
        flash(f'Category "{category.name}" created successfully!')
        return redirect(url_for('index'))
    
    return render_template('create_category.html', form=form)

@app.route('/category/<int:category_id>/delete', methods=['POST'])
@login_required
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)
    
    # Check if category can be deleted
    if not category.can_delete(current_user):
        flash('You cannot delete this category. Default categories cannot be deleted!', 'danger')
        return redirect(url_for('index'))
    
    # Remove category from all recipes (recipes become uncategorized)
    category.recipes = []
    db.session.commit()
    
    # Delete the category
    db.session.delete(category)
    db.session.commit()
    
    flash(f'Category "{category.name}" has been deleted successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/category/<int:category_id>')
def view_category(category_id):
    category = Category.query.get_or_404(category_id)
    page = request.args.get('page', 1, type=int)
    
    recipes = Recipe.query.join(recipe_categories)\
        .filter(recipe_categories.c.category_id == category_id)\
        .order_by(Recipe.created_at.desc())\
        .paginate(page=page, per_page=12, error_out=False)
    
    return render_template('category_view.html', category=category, recipes=recipes)

if __name__ == '__main__':
    app.run(debug=True)