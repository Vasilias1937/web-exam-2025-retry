#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных на Railway
"""
from app import create_app
from app.extensions import db
from app.models import User, Role

def init_database():
    app = create_app()
    with app.app_context():
        # Создаем таблицы
        db.create_all()
        
        # Создаем роли, если их нет
        admin_role = Role.query.filter_by(name='administrator').first()
        if not admin_role:
            admin_role = Role(
                name='administrator',
                description='Суперпользователь, имеет полный доступ к системе, включая редактирование и удаление рецептов и отзывов пользователей'
            )
            db.session.add(admin_role)
        
        user_role = Role.query.filter_by(name='user').first()
        if not user_role:
            user_role = Role(
                name='user',
                description='Может добавлять рецепты и отзывы, редактировать и удалять только свои рецепты и отзывы'
            )
            db.session.add(user_role)
        
        db.session.commit()
        
        # Создаем администратора, если его нет
        admin_user = User.query.filter_by(login='admin').first()
        if not admin_user:
            admin_user = User(
                login='admin',
                last_name='Admin',
                first_name='System',
                role=admin_role
            )
            admin_user.set_password('password')
            db.session.add(admin_user)
            
            # Создаем тестовых пользователей
            user1 = User(
                login='user1',
                last_name='Иванов',
                first_name='Иван',
                role=user_role
            )
            user1.set_password('password')
            db.session.add(user1)
            
            user2 = User(
                login='user2',
                last_name='Петрова',
                first_name='Мария',
                role=user_role
            )
            user2.set_password('password')
            db.session.add(user2)
            
            db.session.commit()
            print("База данных инициализирована успешно!")
            print("Созданы пользователи:")
            print("- admin/password (администратор)")
            print("- user1/password (пользователь)")
            print("- user2/password (пользователь)")
        else:
            print("База данных уже инициализирована")

if __name__ == '__main__':
    init_database() 