from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash
from .extensions import db


class Role(db.Model):
	__tablename__ = "roles"
	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(64), nullable=False, unique=True)
	description = db.Column(db.Text, nullable=False)

	users = db.relationship("User", back_populates="role", lazy=True)


class User(UserMixin, db.Model):
	__tablename__ = "users"
	id = db.Column(db.Integer, primary_key=True)
	login = db.Column(db.String(64), nullable=False, unique=True)
	password_hash = db.Column(db.String(255), nullable=False)
	last_name = db.Column(db.String(128), nullable=False)
	first_name = db.Column(db.String(128), nullable=False)
	middle_name = db.Column(db.String(128), nullable=True)
	role_id = db.Column(db.Integer, db.ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)

	role = db.relationship("Role", back_populates="users")
	recipes = db.relationship("Recipe", back_populates="author", lazy=True)
	reviews = db.relationship("Review", back_populates="user", lazy=True)

	@property
	def is_admin(self) -> bool:
		return (self.role is not None) and (self.role.name.lower() == "admin" or self.role.name.lower() == "administrator")

	@property
	def full_name(self) -> str:
		parts = [self.last_name, self.first_name, self.middle_name or ""]
		return " ".join([p for p in parts if p]).strip()

	def set_password(self, raw_password: str):
		self.password_hash = generate_password_hash(raw_password)


class Recipe(db.Model):
	__tablename__ = "recipes"
	id = db.Column(db.Integer, primary_key=True)
	title = db.Column(db.String(255), nullable=False)
	description = db.Column(db.Text, nullable=False)
	cook_time_minutes = db.Column("cooking_time", db.Integer, nullable=False)
	servings = db.Column(db.Integer, nullable=False)
	ingredients = db.Column(db.Text, nullable=False)
	steps = db.Column("cooking_steps", db.Text, nullable=False)
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

	author = db.relationship("User", back_populates="recipes")
	images = db.relationship("RecipeImage", back_populates="recipe", cascade="all, delete", lazy=True)
	reviews = db.relationship("Review", back_populates="recipe", cascade="all, delete", lazy=True)


class RecipeImage(db.Model):
	__tablename__ = "recipe_images"
	id = db.Column(db.Integer, primary_key=True)
	filename = db.Column(db.String(255), nullable=False)
	mime_type = db.Column(db.String(128), nullable=False)
	recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False)

	recipe = db.relationship("Recipe", back_populates="images")


class Review(db.Model):
	__tablename__ = "reviews"
	id = db.Column(db.Integer, primary_key=True)
	recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False)
	user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
	rating = db.Column(db.Integer, nullable=False)
	text = db.Column("review_text", db.Text, nullable=False)
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

	recipe = db.relationship("Recipe", back_populates="reviews")
	user = db.relationship("User", back_populates="reviews")

	__table_args__ = (
		db.UniqueConstraint("recipe_id", "user_id", name="uq_review_recipe_user"),
	) 