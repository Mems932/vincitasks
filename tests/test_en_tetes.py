"""Test de non-régression du DAST : en-têtes de sécurité sur toutes les réponses.

Reprend les alertes du scan ZAP baseline (10021, 10038, 10049, 10063, 90004).
"""

import pytest

EN_TETES_ATTENDUS = {
    "X-Content-Type-Options": "nosniff",                       # ZAP 10021
    "Content-Security-Policy": "default-src 'none'",           # ZAP 10038
    "Cache-Control": "no-store",                               # ZAP 10049
    "Permissions-Policy": "geolocation=(), camera=(), microphone=()",  # ZAP 10063
    "Cross-Origin-Resource-Policy": "same-origin",             # ZAP 90004
}


@pytest.mark.parametrize(
    "methode, url, corps",
    [
        ("get", "/health", None),
        ("get", "/tasks", None),
        ("get", "/tasks/search?q=test", None),
        ("get", "/tasks/9999", None),        # réponse d'erreur 404 : protégée aussi
        ("post", "/tasks", {"title": "Vérifier les en-têtes"}),
        ("post", "/tasks", {"title": ""}),   # réponse d'erreur 400 : protégée aussi
    ],
)
def test_en_tetes_de_securite_presents(client, methode, url, corps):
    appel = getattr(client, methode)
    resp = appel(url, json=corps) if corps is not None else appel(url)
    for nom, valeur in EN_TETES_ATTENDUS.items():
        assert resp.headers.get(nom, "").startswith(valeur), f"{nom} absent ou incorrect sur {url}"
