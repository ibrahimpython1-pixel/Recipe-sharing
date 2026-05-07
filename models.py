from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Association table for many-to-many relationship (users <-> favorites)
favorites = db.Table('favorites',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('recipe_id', db.Integer, db.ForeignKey('recipe.id'), primary_key=True)
)

# Association table for many-to-many relationship (recipes <-> ingredients)
recipe_ingredients = db.Table('recipe_ingredients',
    db.Column('recipe_id', db.Integer, db.ForeignKey('recipe.id'), primary_key=True),
    db.Column('ingredient_id', db.Integer, db.ForeignKey('ingredient.id'), primary_key=True),
    db.Column('quantity', db.String(100)),
    db.Column('unit', db.String(50))
)

# Association table for many-to-many relationship (recipes <-> categories)
recipe_categories = db.Table('recipe_categories',
    db.Column('recipe_id', db.Integer, db.ForeignKey('recipe.id'), primary_key=True),
    db.Column('category_id', db.Integer, db.ForeignKey('category.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    recipes = db.relationship('Recipe', backref='author', lazy='dynamic')
    ratings = db.relationship('Rating', backref='user', lazy='dynamic')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'

class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    
    def __repr__(self):
        return f'<Ingredient {self.name}>'

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    icon = db.Column(db.String(50), default='bi-tag')
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_default = db.Column(db.Boolean, default=False)
    
    recipes = db.relationship('Recipe', secondary=recipe_categories, backref='categories')
    creator = db.relationship('User', backref='created_categories')
    
    def can_delete(self, user):
        """Check if category can be deleted"""
        if self.is_default:
            return False  # Default categories cannot be deleted
        if self.created_by == user.id:
            return True  # User can delete their own categories
        return False  # Others cannot delete
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Recipe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False)
    prep_time = db.Column(db.Integer)
    cook_time = db.Column(db.Integer)
    servings = db.Column(db.Integer)
    image_url = db.Column(db.String(500))
    image_filename = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign Keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Relationships
    ingredients = db.relationship('Ingredient', secondary=recipe_ingredients, lazy='subquery',
        backref=db.backref('recipes', lazy=True))
    ratings = db.relationship('Rating', backref='recipe', lazy='dynamic', cascade='all, delete-orphan')
    favorited_by = db.relationship('User', secondary=favorites, lazy='subquery',
        backref=db.backref('favorite_recipes', lazy=True))

    def get_image(self):
        from flask import url_for
        if self.image_filename:
            return url_for('uploaded_file', filename=self.image_filename)
        return self.image_url or None

    def get_ingredient_info(self, ingredient_id):
        from sqlalchemy import select
        stmt = select(recipe_ingredients).where(
            recipe_ingredients.c.recipe_id == self.id,
            recipe_ingredients.c.ingredient_id == ingredient_id
        )
        result = db.session.execute(stmt).first()
        if result:
            return {
                'quantity': result.quantity or '',
                'unit': result.unit or ''
            }
        return {'quantity': '', 'unit': ''}

    def get_all_ingredients_with_details(self):
        from sqlalchemy import select
        stmt = select(
            Ingredient, 
            recipe_ingredients.c.quantity,
            recipe_ingredients.c.unit
        ).join(
            recipe_ingredients, 
            Ingredient.id == recipe_ingredients.c.ingredient_id
        ).where(
            recipe_ingredients.c.recipe_id == self.id
        )
        result = db.session.execute(stmt).all()
        return [{
            'id': ing.id,
            'name': ing.name,
            'quantity': quantity,
            'unit': unit
        } for ing, quantity, unit in result]

    def average_rating(self):
        ratings = self.ratings.all()
        if not ratings:
            return 0
        return sum(r.score for r in ratings) / len(ratings)

    def rating_count(self):
        return self.ratings.count()

    def is_favorited_by(self, user):
        return user in self.favorited_by if user else False

    def __repr__(self):
        return f'<Recipe {self.title}>'

class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    review = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipe.id'), nullable=False)

    __table_args__ = (db.UniqueConstraint('user_id', 'recipe_id', name='unique_user_recipe_rating'),)

    def __repr__(self):
        return f'<Rating {self.score} by User {self.user_id}>'

from flask import url_for