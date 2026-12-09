"""NexaNotes : API de prise de notes (application pédagogique VOLONTAIREMENT vulnérable)."""
from flask import Flask

from . import config, db
from .routes import bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    app.register_blueprint(bp)

    @app.after_request
    def en_tetes_securite(response):
        # En-têtes de sécurité sur toutes les réponses (ZAP : CSP, clickjacking, MIME sniffing)
        response.headers["Content-Security-Policy"] = "default-src 'none'; script-src 'none'; style-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cache-Control"] = "no-store"
        return response

    return app
