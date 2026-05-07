from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, IntegerField, SubmitField, PasswordField, SelectField, SelectMultipleField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, URL

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    submit = SubmitField('Register')

class RecipeForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[DataRequired()])
    instructions = TextAreaField('Instructions', validators=[DataRequired()])
    prep_time = IntegerField('Preparation Time (minutes)', validators=[Optional(), NumberRange(min=0)])
    cook_time = IntegerField('Cooking Time (minutes)', validators=[Optional(), NumberRange(min=0)])
    servings = IntegerField('Servings', validators=[Optional(), NumberRange(min=1)])
    image_url = StringField('Image URL (Optional)', validators=[Optional(), URL()])
    image = FileField('Upload Image', validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png', 'gif', 'webp'], 'Images only!')])
    category = SelectField('Category', choices=[], coerce=int, validators=[Optional()])
    submit = SubmitField('Submit Recipe')

class SearchForm(FlaskForm):
    query = StringField('Search by Ingredients', validators=[DataRequired()])
    submit = SubmitField('Search')

class RatingForm(FlaskForm):
    score = SelectField('Rating', choices=[(str(i), str(i)) for i in range(1, 6)], validators=[DataRequired()])
    review = TextAreaField('Review', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Submit Rating')

class CategoryForm(FlaskForm):
    name = StringField('Category Name', validators=[DataRequired(), Length(min=2, max=50)])
    icon = SelectField('Icon', choices=[
        ('bi-tag', 'Tag'),
        ('bi-egg-fried', 'Breakfast'),
        ('bi-basket', 'Lunch'),
        ('bi-moon-stars', 'Dinner'),
        ('bi-cake', 'Dessert'),
        ('bi-tree', 'Vegetarian'),
        ('bi-flower1', 'Vegan'),
        ('bi-cup-straw', 'Drinks'),
        ('bi-tsunami', 'Soup'),
        ('bi-fire', 'Spicy'),
        ('bi-heart', 'Healthy'),
        ('bi-clock', 'Quick')
    ], validators=[DataRequired()])
    submit = SubmitField('Create Category')