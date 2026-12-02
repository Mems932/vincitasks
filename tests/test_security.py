"""Tests de non-régression de sécurité (TP Jour 3, partie C).

Chaque test reproduit une faille détectée par Bandit/Semgrep : il échoue sur
l'ancien code et passe une fois la faille corrigée.
"""

import ast
from pathlib import Path

WSGI = Path(__file__).resolve().parent.parent / "wsgi.py"


# --- B608 / tainted-sql-string : injection SQL dans /tasks/search -------------

def test_recherche_injection_sql_ne_renvoie_rien(client):
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    client.post("/tasks", json={"title": "Autre tâche"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_fonctionne_toujours(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    client.post("/tasks", json={"title": "Déployer en recette"})
    titres = [t["title"] for t in client.get("/tasks/search?q=CI").get_json()]
    assert titres == ["Configurer la CI"]


# --- B506 / avoid-pyyaml-load : désérialisation YAML non sûre -----------------

def test_import_yaml_refuse_os_system(client):
    charge = '!!python/object/apply:os.system ["echo test-non-regression"]'
    resp = client.post("/tasks/import", data=charge, content_type="application/x-yaml")
    assert resp.status_code == 400


def test_import_yaml_n_execute_aucun_code(client, tmp_path):
    temoin = tmp_path / "pwned.txt"
    charge = f'!!python/object/apply:builtins.open ["{temoin.as_posix()}", "w"]'
    resp = client.post("/tasks/import", data=charge, content_type="application/x-yaml")
    assert resp.status_code == 400
    assert not temoin.exists(), "le YAML a exécuté du code Python"


def test_import_yaml_valide_fonctionne_toujours(client):
    resp = client.post(
        "/tasks/import", data="- Écrire les tests\n- Corriger la faille\n",
        content_type="application/x-yaml",
    )
    assert resp.status_code == 201
    assert resp.get_json() == {"imported": 2}


def test_import_yaml_refuse_un_document_qui_n_est_pas_une_liste(client):
    resp = client.post(
        "/tasks/import", data="titre: pas une liste", content_type="application/x-yaml"
    )
    assert resp.status_code == 400


# --- B104 / avoid_app_run_with_bad_host : serveur de développement ------------

def _appel_app_run():
    arbre = ast.parse(WSGI.read_text(encoding="utf-8"))
    for noeud in ast.walk(arbre):
        if (isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Attribute)
                and noeud.func.attr == "run"):
            return {k.arg: k.value for k in noeud.keywords}
    return {}


def test_serveur_dev_sans_debug():
    debug = _appel_app_run().get("debug")
    assert not (isinstance(debug, ast.Constant) and debug.value is True)


def test_serveur_dev_n_ecoute_pas_toutes_les_interfaces():
    host = _appel_app_run().get("host")
    assert not (isinstance(host, ast.Constant) and host.value == "0.0.0.0")
