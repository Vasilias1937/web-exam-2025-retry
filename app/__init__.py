import os
from flask import Flask, flash, redirect, url_for
from dotenv import load_dotenv
from .extensions import db, migrate, login_manager
from .models import User, Role
from config import get_config
import click

load_dotenv()


@login_manager.user_loader
def load_user(user_id: str):
	return User.query.get(int(user_id))

@login_manager.unauthorized_handler
def unauthorized():
	flash("Для выполнения данного действия необходимо пройти процедуру аутентификации", "warning")
	return redirect(url_for("auth.login"))


def create_app() -> Flask:
	app = Flask(__name__, instance_relative_config=False)
	config = get_config()
	app.config.from_object(config)
	
	# Инициализация конфигурации для Railway
	if hasattr(config, 'init_app'):
		config.init_app(app)

	# Ensure folders exist and normalize upload folder to absolute path
	upload_folder = app.config.get("UPLOAD_FOLDER", "uploads")
	if not os.path.isabs(upload_folder):
		upload_folder = os.path.join(os.path.dirname(__file__), "..", upload_folder)
		upload_folder = os.path.abspath(upload_folder)
	app.config["UPLOAD_FOLDER"] = upload_folder
	os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

	# Init extensions
	db.init_app(app)
	migrate.init_app(app, db)
	login_manager.init_app(app)
	login_manager.login_view = "auth.login"
	login_manager.login_message = "Для выполнения данного действия необходимо пройти процедуру аутентификации"

	# Blueprints
	from .auth.routes import auth_bp
	from .recipes.routes import recipes_bp
	app.register_blueprint(auth_bp)
	app.register_blueprint(recipes_bp)

	# CLI command to create compatibility views
	@app.cli.command("create-compat-views")
	def create_compat_views():
		"""Create MySQL views to match expected plural table names if dump has singular names."""
		statements = [
			"""
			CREATE OR REPLACE VIEW recipes AS
			SELECT id, title, description, cook_time_minutes, servings, ingredients, steps, created_at, updated_at, author_id
			FROM recipe;
			""",
			"""
			CREATE OR REPLACE VIEW reviews AS
			SELECT id, recipe_id, user_id, rating, text, created_at
			FROM review;
			""",
			"""
			CREATE OR REPLACE VIEW recipe_images AS
			SELECT id, filename, mime_type, recipe_id
			FROM image;
			""",
			"""
			CREATE OR REPLACE VIEW users AS
			SELECT id, login, password_hash, last_name, first_name, middle_name, role_id
			FROM user;
			""",
			"""
			CREATE OR REPLACE VIEW roles AS
			SELECT id, name, description
			FROM role;
			""",
		]
		with db.engine.begin() as conn:
			for stmt in statements:
				try:
					conn.exec_driver_sql(stmt)
				except Exception as e:
					print(f"Skip/Failed: {e}")
		print("Compatibility views created (where possible)")

	# CLI command to inspect DB tables/columns
	@app.cli.command("inspect-db")
	def inspect_db():
		"""Print list of base tables and their columns in current database."""
		with db.engine.begin() as conn:
			current_db = conn.exec_driver_sql("SELECT DATABASE()").scalar()
			print(f"Current schema: {current_db}")
			rows = conn.exec_driver_sql(
				"""
				SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
				FROM information_schema.COLUMNS
				WHERE TABLE_SCHEMA = DATABASE()
				ORDER BY TABLE_NAME, ORDINAL_POSITION
				"""
			).all()
			last_table = None
			for table_name, column_name, data_type in rows:
				if table_name != last_table:
					print(f"\nTable: {table_name}")
					last_table = table_name
				print(f"  - {column_name} ({data_type})")

	# CLI command to list users
	@app.cli.command("list-users")
	def list_users():
		"""Print users: id, login, full name, role name."""
		users = User.query.all()
		if not users:
			print("Users: (empty)")
			return
		for u in users:
			role_name = u.role.name if getattr(u, 'role', None) else None
			print(f"{u.id}\t{u.login}\t{u.full_name}\t{role_name}")

	# CLI: set password for existing user
	@app.cli.command("set-password")
	@click.option("--login", required=True, help="Логин пользователя")
	@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="Новый пароль")
	def set_password(login: str, password: str):
		"""Set a new password for an existing user."""
		u = User.query.filter_by(login=login).first()
		if not u:
			print("User not found")
			return
		u.set_password(password)
		db.session.commit()
		print(f"Password updated for {login}")

	# CLI: create a new user
	@app.cli.command("create-user")
	@click.option("--login", required=True)
	@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
	@click.option("--last-name", required=True)
	@click.option("--first-name", required=True)
	@click.option("--middle-name", default="")
	@click.option("--role", required=True, help="Имя роли, например: admin или user")
	def create_user(login: str, password: str, last_name: str, first_name: str, middle_name: str, role: str):
		"""Create a new user with a known password and role name."""
		if User.query.filter_by(login=login).first():
			print("Login already exists")
			return
		role_obj = Role.query.filter(Role.name.ilike(role)).first()
		if not role_obj:
			print("Role not found. Create role first in DB: roles table")
			return
		u = User(login=login, last_name=last_name, first_name=first_name, middle_name=middle_name or None, role=role_obj)
		u.set_password(password)
		db.session.add(u)
		db.session.commit()
		print(f"User created: {login}")

	# Index route alias
	@app.route("/")
	def index_redirect():
		from flask import redirect, url_for
		return redirect(url_for("recipes.index"))

	return app 