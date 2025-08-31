from flask import render_template, request, redirect, url_for, flash, abort, current_app, send_from_directory
from flask_login import login_required, current_user
from . import recipes_bp
from ..extensions import db
from ..models import Recipe, RecipeImage, Review
from sqlalchemy import func
import os
from werkzeug.utils import secure_filename
import bleach
from markdown_it import MarkdownIt


@recipes_bp.route("/uploads/<path:filename>")
def uploaded_file(filename):
	upload_dir = current_app.config.get("UPLOAD_FOLDER", "uploads")
	return send_from_directory(upload_dir, filename)


@recipes_bp.route("/", methods=["GET"])
@recipes_bp.route("", methods=["GET"])
def index():
	page = max(int(request.args.get("page", 1)), 1)
	per_page = 10
	query = (
		db.session.query(
			Recipe,
			func.coalesce(func.avg(Review.rating), 0).label("avg_rating"),
			func.count(Review.id).label("reviews_count"),
		)
		.outerjoin(Review, Review.recipe_id == Recipe.id)
		.group_by(Recipe.id)
		.order_by(Recipe.created_at.desc())
	)
	pagination = query.paginate(page=page, per_page=per_page, error_out=False)
	return render_template("recipes/index.html", pagination=pagination)


@recipes_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
	if request.method == "POST":
		title = request.form.get("title", "").strip()
		description = request.form.get("description", "").strip()
		cook_time_minutes = request.form.get("cook_time_minutes", type=int)
		servings = request.form.get("servings", type=int)
		ingredients = request.form.get("ingredients", "").strip()
		steps = request.form.get("steps", "").strip()

		# Basic validation
		if not (title and description and cook_time_minutes is not None and servings is not None and ingredients and steps):
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("recipes/form.html")

		# Sanitize dangerous HTML (we store sanitized markdown text; render to HTML on view)
		allowed_tags = [
			"p", "br", "ul", "ol", "li", "strong", "em", "b", "i", "u", "blockquote", "code", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "a"
		]
		allowed_attrs = {"a": ["href", "title", "target", "rel"]}
		description_clean = bleach.clean(description, tags=allowed_tags, attributes=allowed_attrs)
		ingredients_clean = bleach.clean(ingredients, tags=allowed_tags, attributes=allowed_attrs)
		steps_clean = bleach.clean(steps, tags=allowed_tags, attributes=allowed_attrs)

		try:
			recipe = Recipe(
				title=title,
				description=description_clean,
				cook_time_minutes=cook_time_minutes,
				servings=servings,
				ingredients=ingredients_clean,
				steps=steps_clean,
				author_id=current_user.id,
			)
			db.session.add(recipe)
			db.session.flush()  # get recipe.id before commit

			# Handle multiple image uploads
			upload_dir = current_app.config.get("UPLOAD_FOLDER", "uploads")
			os.makedirs(upload_dir, exist_ok=True)
			files = request.files.getlist("images")
			for f in files:
				if not f or f.filename == "":
					continue
				filename = secure_filename(f.filename)
				file_path = os.path.join(upload_dir, filename)
				# ensure unique filename
				base, ext = os.path.splitext(filename)
				counter = 1
				while os.path.exists(file_path):
					filename = f"{base}_{counter}{ext}"
					file_path = os.path.join(upload_dir, filename)
					counter += 1
				f.save(file_path)
				img = RecipeImage(filename=filename, mime_type=f.mimetype or "application/octet-stream", recipe_id=recipe.id)
				db.session.add(img)

			db.session.commit()
			flash("Рецепт успешно создан", "success")
			return redirect(url_for("recipes.detail", recipe_id=recipe.id))
		except Exception:
			db.session.rollback()
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("recipes/form.html")
	return render_template("recipes/form.html")


@recipes_bp.route("/<int:recipe_id>", methods=["GET"])
def detail(recipe_id: int):
	recipe = Recipe.query.get_or_404(recipe_id)
	images = RecipeImage.query.filter_by(recipe_id=recipe.id).all()
	reviews = Review.query.filter_by(recipe_id=recipe.id).order_by(Review.created_at.desc()).all()
	# Render Markdown to HTML safely
	md = MarkdownIt()
	allowed_tags = [
		"p", "br", "ul", "ol", "li", "strong", "em", "b", "i", "u", "blockquote", "code", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "a"
	]
	allowed_attrs = {"a": ["href", "title", "target", "rel"]}
	description_html = bleach.clean(md.render(recipe.description or ""), tags=allowed_tags, attributes=allowed_attrs)
	ingredients_html = bleach.clean(md.render(recipe.ingredients or ""), tags=allowed_tags, attributes=allowed_attrs)
	steps_html = bleach.clean(md.render(recipe.steps or ""), tags=allowed_tags, attributes=allowed_attrs)
	
	# Render reviews text as HTML
	reviews_with_html = []
	for review in reviews:
		review_text_html = bleach.clean(md.render(review.text or ""), tags=allowed_tags, attributes=allowed_attrs)
		reviews_with_html.append((review, review_text_html))
	
	return render_template("recipes/detail.html", recipe=recipe, images=images, reviews=reviews_with_html, description_html=description_html, ingredients_html=ingredients_html, steps_html=steps_html)


@recipes_bp.route("/<int:recipe_id>/review", methods=["GET", "POST"])
@login_required
def add_review(recipe_id: int):
	recipe = Recipe.query.get_or_404(recipe_id)
	# disallow multiple reviews by same user
	existing = Review.query.filter_by(recipe_id=recipe.id, user_id=current_user.id).first()
	if existing:
		flash("Вы уже оставили отзыв на этот рецепт", "info")
		return redirect(url_for("recipes.detail", recipe_id=recipe.id))
	if request.method == "POST":
		try:
			rating = int(request.form.get("rating", 5))
		except Exception:
			rating = 5
		text = (request.form.get("text", "") or "").strip()
		if rating < 0 or rating > 5 or not text:
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("reviews/form.html", recipe=recipe)
		allowed_tags = ["p", "br", "ul", "ol", "li", "strong", "em", "b", "i", "u", "blockquote", "code", "pre", "a"]
		allowed_attrs = {"a": ["href", "title", "target", "rel"]}
		text_clean = bleach.clean(text, tags=allowed_tags, attributes=allowed_attrs)
		try:
			rev = Review(recipe_id=recipe.id, user_id=current_user.id, rating=rating, text=text_clean)
			db.session.add(rev)
			db.session.commit()
			flash("Отзыв добавлен", "success")
			return redirect(url_for("recipes.detail", recipe_id=recipe.id))
		except Exception:
			db.session.rollback()
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("reviews/form.html", recipe=recipe)
	return render_template("reviews/form.html", recipe=recipe)


@recipes_bp.route("/<int:recipe_id>/edit", methods=["GET", "POST"])
@login_required
def edit(recipe_id: int):
	recipe = Recipe.query.get_or_404(recipe_id)
	if not (current_user.is_admin or current_user.id == recipe.author_id):
		flash("У вас недостаточно прав для выполнения данного действия", "warning")
		return redirect(url_for("recipes.index"))
	if request.method == "POST":
		title = request.form.get("title", "").strip()
		description = request.form.get("description", "").strip()
		cook_time_minutes = request.form.get("cook_time_minutes", type=int)
		servings = request.form.get("servings", type=int)
		ingredients = request.form.get("ingredients", "").strip()
		steps = request.form.get("steps", "").strip()

		if not (title and description and cook_time_minutes is not None and servings is not None and ingredients and steps):
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("recipes/form.html", recipe=recipe)

		allowed_tags = [
			"p", "br", "ul", "ol", "li", "strong", "em", "b", "i", "u", "blockquote", "code", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "a"
		]
		allowed_attrs = {"a": ["href", "title", "target", "rel"]}
		recipe.title = title
		recipe.description = bleach.clean(description, tags=allowed_tags, attributes=allowed_attrs)
		recipe.cook_time_minutes = cook_time_minutes
		recipe.servings = servings
		recipe.ingredients = bleach.clean(ingredients, tags=allowed_tags, attributes=allowed_attrs)
		recipe.steps = bleach.clean(steps, tags=allowed_tags, attributes=allowed_attrs)
		try:
			db.session.commit()
			flash("Изменения сохранены", "success")
			return redirect(url_for("recipes.detail", recipe_id=recipe.id))
		except Exception:
			db.session.rollback()
			flash("При сохранении данных возникла ошибка. Проверьте корректность введённых данных.", "danger")
			return render_template("recipes/form.html", recipe=recipe)
	return render_template("recipes/form.html", recipe=recipe)


@recipes_bp.route("/<int:recipe_id>/delete", methods=["POST"])
@login_required
def delete(recipe_id: int):
	recipe = Recipe.query.get_or_404(recipe_id)
	if not (current_user.is_admin or current_user.id == recipe.author_id):
		flash("У вас недостаточно прав для выполнения данного действия", "warning")
		return redirect(url_for("recipes.index"))
	try:
		# delete files for images
		upload_dir = current_app.config.get("UPLOAD_FOLDER", "uploads")
		for img in RecipeImage.query.filter_by(recipe_id=recipe.id).all():
			file_path = os.path.join(upload_dir, img.filename)
			if os.path.exists(file_path):
				try:
					os.remove(file_path)
				except Exception:
					pass
		# delete recipe (cascades images/reviews by FK in DB or ORM cascade)
		db.session.delete(recipe)
		db.session.commit()
		flash("Рецепт удалён", "success")
	except Exception:
		db.session.rollback()
		flash("Не удалось удалить рецепт", "danger")
	return redirect(url_for("recipes.index")) 