import os
from flask import Flask


def create_app():
    app = Flask(__name__)
    app.config['BASE_URl'] = os.environ.get('BASE_URL')
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
    from app import routes
    app.register_blueprint(routes.bp)

    return app