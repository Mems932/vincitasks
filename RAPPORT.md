# Rapport de TP – CI/CD M1

Nom(s) : Ben Khelifa (travail individuel, sans binôme)
Dépôt : https://github.com/Mems932/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de contribution (PR #1)
- `.github/CODEOWNERS` : `@Mems932` est propriétaire de tout le dépôt et du dossier `/.github/workflows/`. Sa revue est demandée automatiquement sur chaque PR ; les workflows sont isolés car modifier le pipeline revient à modifier ce qui contrôle le code.
- `.github/pull_request_template.md` : chaque PR explique pourquoi, quoi, comment tester et son impact sécurité, ce qui structure la revue et rappelle les points de vigilance (secrets, dépendances).

### Règles de protection choisies et justification
Ruleset `protection-main`, cible : branche par défaut (`main`), statut **Active**.

| Règle | Réglage | Justification (risque couvert) |
|---|---|---|
| Require a pull request before merging | activé | Plus aucun code n'arrive sur `main` sans PR visible et relue : c'est la cause directe des deux incidents de production (code poussé sans revue ni test). |
| Required approvals | **0** (travail seul) | GitHub interdit à l'auteur d'une PR de l'approuver : avec 1 approbation obligatoire et sans binôme, aucune fusion ne serait possible. La relecture est faite en commentaire (voir PR #2). À passer à 1 dès qu'un binôme rejoint le dépôt. |
| Dismiss stale approvals on new commits | activé | Une approbation ne vaut que pour le code relu : un commit ajouté ensuite impose une nouvelle revue. |
| Require review from Code Owners | désactivé (travail seul) | Le seul code owner est l'auteur des PR, il ne peut pas s'approuver lui-même. À activer en binôme. |
| Require conversation resolution | activé | Une remarque de revue ne peut pas être ignorée : toutes les discussions doivent être résolues avant la fusion (constaté sur la PR #2, bloquée tant que le commentaire n'était pas résolu). |
| Block force pushes | activé | Empêche de réécrire ou d'effacer l'historique partagé de `main` ; on annule par `git revert`, jamais par `push --force`. |
| Restrict deletions | activé | Empêche la suppression accidentelle ou malveillante de la branche principale. |
| Bypass list | **vide** | Personne, administrateur compris, ne peut contourner les règles : une règle contournable n'est pas un contrôle. |

### Preuve du refus de push direct (capture)
Commit `test: push direct interdit` sur `main` puis `git push` : refus `GH013: Repository rule violations found for refs/heads/main` / `Changes must be made through a pull request`. Le commit local a ensuite été annulé (`git reset --hard origin/main`).

![Refus du push direct sur main](docs/push-refuse.png)

### Pull Request « priorite » (PR #2)
- Branche `feat/priorite-taches`, commits conventionnels : `feat: ajout du champ priorite`, `test: priorite par defaut, explicite et invalide refusee (400)`.
- Champ `priority` (`basse`, `normale`, `haute`, défaut `normale`) ; valeur invalide → 400. 3 tests ajoutés, 9 tests au vert, `ruff check .` OK.
- Revue : faute de binôme, relecture en commentaire par l'auteur ; la PR est restée bloquée tant que la conversation n'était pas résolue, puis a été fusionnée.

- Durée du pipeline avant / après cache : _TP 1B / 1C_
- Difficultés rencontrées :
  - Authentification Git non configurée : push refusé (`Permission denied (publickey)`). Résolu en générant une clé SSH ed25519 et en l'ajoutant au compte GitHub.
  - Remote enregistré en minuscules (`mems932`) : message « This repository moved », corrigé avec `git remote set-url`.
  - Le Bloc-notes avait nommé le fichier `CODEOWNERS.txt` : renommé en `CODEOWNERS`, sinon GitHub l'ignore.
  - Le premier commit (import du code de départ) porte par erreur le message `test: priorite ...` ; non corrigé car cela exigerait un push forcé sur `main`, justement interdit.
  - Revue de PR d'abord laissée « en attente » (pending) : il faut cliquer sur « Submit review » pour qu'elle soit publiée.

### TP 1B · Premier pipeline d'intégration continue (PR #4)

**Workflow** `.github/workflows/ci.yml` : déclenché sur `push` vers `main` et sur les PR vers `main` ; un job `test` (ubuntu-latest, Python 3.12) qui installe les dépendances, lance `ruff check .` puis `pytest --junitxml=rapport-tests.xml`. Permissions limitées à `contents: read` (le pipeline n'a besoin que de lire le code).

**Mesures du premier run (sans cache)**

| Mesure | Durée |
|---|---|
| Durée totale du job `test` | ≈ 11 s |
| Étape `pip install -r requirements-dev.txt` | ≈ 6 s (plus de la moitié du job) |
| `ruff check .` / `pytest` | < 1 s chacun |

**Échec volontaire** : `test_health` modifié pour attendre `"ko"`, commit poussé. La PR #4 affiche une croix rouge ; dans les logs, l'étape `Run pytest` échoue avec la ligne :

```text
FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
========================= 1 failed, 8 passed in 0.12s ==========================
```

La modification a ensuite été annulée par `git revert HEAD` (pas de réécriture d'historique) et le pipeline est repassé au vert.

**Combien de temps entre le push et la connaissance de l'échec ?** Environ **21 s** (push à 13:39:48 UTC, résultat en échec à 13:40:09 UTC) : ~8 s pour que GitHub démarre le run, ~12 s d'exécution du job.

**Pourquoi cette durée est importante pour l'équipe ?** Plus le retour est rapide, plus l'erreur est corrigée tant que le développeur a encore le contexte en tête, sans être passé à autre chose ni avoir bâti d'autres changements par-dessus. Un retour en quelques secondes ou minutes permet de bloquer le défaut au stade de la PR, avant qu'il n'atteigne `main` puis la production (cause des deux incidents du mois dernier). Si le pipeline devenait lent, les développeurs attendraient moins volontiers son résultat ou regrouperaient leurs changements, ce qui retarderait la détection et compliquerait l'identification de la cause : d'où l'intérêt du cache et de la parallélisation (TP 1C).

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
