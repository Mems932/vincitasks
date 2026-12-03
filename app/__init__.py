"""VinciTasks : API de gestion de tâches (fil rouge du module CI/CD M1)."""
from flask import Flask

from app.config import Config
from app.db import init_db
from app.routes import bp

# En-têtes de sécurité ajoutés à toutes les réponses (alertes du scan DAST ZAP)
EN_TETES_SECURITE = {
    # 10021 : le navigateur ne devine pas le type de contenu (pas d'interprétation en HTML/JS)
    "X-Content-Type-Options": "nosniff",
    # 10038 : API JSON, aucune ressource ne doit être chargée ni la page encadrée
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; form-action 'none'",
    # 10049 : les données des tâches ne sont jamais conservées par un cache ou un proxy
    "Cache-Control": "no-store",
    # 10063 : aucune fonctionnalité sensible du navigateur n'est autorisée
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",
    # 90004 : les réponses ne peuvent être lues que par la même origine
    "Cross-Origin-Resource-Policy": "same-origin",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(bp)

    @app.after_request
    def ajouter_en_tetes_securite(response):
        for nom, valeur in EN_TETES_SECURITE.items():
            response.headers.setdefault(nom, valeur)
        return response

    return app
