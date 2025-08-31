import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
	SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
	SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'app.db'}")
	SQLALCHEMY_TRACK_MODIFICATIONS = False
	UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
	MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
	
	# Для Railway: исправляем URL базы данных
	@classmethod
	def init_app(cls, app):
		# Railway предоставляет DATABASE_URL в формате postgresql://, но мы используем MySQL
		database_url = os.getenv("DATABASE_URL")
		if database_url and database_url.startswith("postgresql://"):
			# Конвертируем PostgreSQL URL в MySQL URL для Railway
			database_url = database_url.replace("postgresql://", "mysql+pymysql://", 1)
			app.config["SQLALCHEMY_DATABASE_URI"] = database_url

class DevelopmentConfig(Config):
	DEBUG = True

class ProductionConfig(Config):
	DEBUG = False

config_by_name = {
	"development": DevelopmentConfig,
	"production": ProductionConfig,
}


def get_config():
	env = os.getenv("FLASK_ENV", "development")
	return config_by_name.get(env, DevelopmentConfig) 