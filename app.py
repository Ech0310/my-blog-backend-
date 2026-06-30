import os
from flask import Flask
from extensions import db, cors


def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', '123456')

    # Render provides postgres:// but SQLAlchemy needs postgresql://
    database_url = os.environ.get(
        'DATABASE_URL',
        'postgresql://postgres:postgres@localhost:5432/informations'
    )
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    app.config['SQLALCHEMY_DATABASE_URI'] = database_url

    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    is_production = os.environ.get('PRODUCTION', 'false') == 'true'

    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'None' if is_production else 'Lax'
    app.config['SESSION_COOKIE_SECURE'] = is_production

    # CORS origins: dev uses localhost, production uses env var
    cors_origins = os.environ.get('CORS_ORIGINS', 'http://localhost:5173').split(',')

    db.init_app(app)

    cors.init_app(
        app,
        supports_credentials=True,
        origins=cors_origins
    )

    from routes.auth import auth_bp
    from routes.article import article_bp
    from routes.draft import draft_bp
    from routes.profile import profile_bp

    app.register_blueprint(auth_bp, url_prefix='/api')
    app.register_blueprint(article_bp, url_prefix='/api')
    app.register_blueprint(draft_bp, url_prefix='/api')
    app.register_blueprint(profile_bp, url_prefix='/api')

    return app


app = create_app()

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(
        debug=False if os.environ.get('PRODUCTION') == 'true' else True,
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000))
    )