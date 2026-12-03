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
- Revue : relecture avec commentaire par **Loupox78**, collaborateur du dépôt (« Relu et valider, test ok. »). Un premier commentaire de l'auteur avait ouvert une discussion : la PR est restée bloquée tant qu'elle n'était pas résolue (règle « conversation resolution »), puis a été fusionnée.

- Durée du pipeline avant / après cache : `pip install` ≈ 3-4 s sans cache, 2-4 s au 1er passage avec cache, 2-3 s au 2e passage ; job complet ≈ 10 s dans tous les cas (détail et analyse dans la section TP 1C).
- Difficultés rencontrées :
  - Authentification Git non configurée : push refusé (`Permission denied (publickey)`). Résolu en générant une clé SSH ed25519 et en l'ajoutant au compte GitHub.
  - Remote enregistré en minuscules (`mems932`) : message « This repository moved », corrigé avec `git remote set-url`.
  - Le Bloc-notes avait nommé le fichier `CODEOWNERS.txt` : renommé en `CODEOWNERS`, sinon GitHub l'ignore.
  - Le premier commit (import du code de départ) porte par erreur le message `test: priorite ...` ; non corrigé car cela exigerait un push forcé sur `main`, justement interdit.
  - Revue de PR d'abord laissée « en attente » (pending) : il faut cliquer sur « Submit review » pour qu'elle soit publiée.

### TP 1B · Premier pipeline d'intégration continue

Le TP 1B a d'abord été réalisé dans la PR #4 (fusionnée), puis **refait pas à pas avec captures** dans la PR #7, branche `ci/premier-pipeline`. La PR #7 est une démonstration non fusionnée, car `main` contient déjà la version industrialisée du pipeline (TP 1C). Les mesures ci-dessous sont celles de la PR #7.

**Étape 7 · Workflow** `.github/workflows/ci.yml` : déclenché sur `push` vers `main` et sur les PR vers `main` ; un job `test` (ubuntu-latest, Python 3.12) qui installe les dépendances, lance `ruff check .` puis `pytest --junitxml=rapport-tests.xml`. Permissions limitées à `contents: read` (le pipeline n'a besoin que de lire le code).

![Branche ci/premier-pipeline et workflow ci.yml](docs/1b-etape7-workflow.png)

**Étape 8 · Mesures du run (sans cache)**

| Mesure | Durée |
|---|---|
| Durée totale du job `test` | 8 s |
| Étape `pip install -r requirements-dev.txt` | 3 s (la plus longue étape, ≈ 40 % du job) |
| `ruff check .` / `pytest` | < 1 s chacun |

![Durées des étapes du job test](docs/1b-etape8-durees.png)

**Étape 9 · Échec volontaire** : `test_health` modifié pour attendre `"ko"` alors que l'API répond `"ok"`, commit poussé.

![Commit qui casse volontairement test_health](docs/1b-etape9-commit-casse.png)

La PR affiche une croix rouge ; dans les logs, l'étape `Run pytest` échoue. Ligne qui indique la cause de l'échec :

```text
FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
```

![Logs du job en échec](docs/1b-etape9-log-echec.png)

La modification a ensuite été annulée par `git revert HEAD` (pas de réécriture d'historique) et le pipeline est repassé au vert (voir l'historique des commits de la PR #7 : vert → rouge → vert).

**Combien de temps entre le push et la connaissance de l'échec ?** Environ **22 s** (push à 15:05:33, résultat en échec à 15:05:54, heure de Paris) : quelques secondes pour que GitHub démarre le run, puis ~7 s d'exécution du job. Mesure cohérente avec le premier essai de la PR #4 (≈ 21 s).

**Pourquoi cette durée est importante pour l'équipe ?** Plus le retour est rapide, plus l'erreur est corrigée tant que le développeur a encore le contexte en tête, sans être passé à autre chose ni avoir bâti d'autres changements par-dessus. Un retour en quelques secondes ou minutes permet de bloquer le défaut au stade de la PR, avant qu'il n'atteigne `main` puis la production (cause des deux incidents du mois dernier). Si le pipeline devenait lent, les développeurs attendraient moins volontiers son résultat ou regrouperaient leurs changements, ce qui retarderait la détection et compliquerait l'identification de la cause : d'où l'intérêt du cache et de la parallélisation (TP 1C).

### TP 1C · Industrialiser le pipeline (PR #5)

**Étape 10 · Deux jobs et une matrice.** Le workflow comporte un job `Lint (ruff)` et un job `Tests` qui en dépend (`needs: lint`) : inutile de lancer les tests si le style est déjà en échec. Le job `Tests` s'exécute sur une matrice Python **3.11 et 3.12**, ce qui vérifie la compatibilité avec les deux versions supportées. Le rapport JUnit de chaque version est archivé avec `actions/upload-artifact@v4` et `if: always()`, pour qu'il reste consultable **même quand les tests échouent**, c'est justement là qu'il est utile. Permissions toujours limitées à `contents: read`.

![Workflow : jobs lint et test](docs/1c-etape10-workflow.png)

![Graphe des jobs (Lint puis matrice de tests) et 2 artefacts](docs/1c-etape10-jobs-artefacts.png)

**Étape 11 · Cache des dépendances.** `actions/setup-python` avec `cache: pip` et `cache-dependency-path: requirements-dev.txt` : la clé du cache dépend du contenu de `requirements-dev.txt`, il est donc invalidé automatiquement quand une dépendance change.

| Passage | `pip install` Lint / Tests 3.11 / Tests 3.12 | Remarque |
|---|---|---|
| Sans cache (run de l'étape 10) | 4 s / 4 s / 3 s | tous les paquets téléchargés (`Downloading …`) |
| 1er passage avec cache | 4 s / 4 s / 2 s | cache absent → créé en fin de job (`Cache saved`) ; Tests 3.12 profite déjà du cache créé par Lint (même version de Python) |
| 2e passage (relance) | 3 s / 2 s / 3 s | `Cache restored successfully`, paquets lus en local (`Using cached …`) |

![Cache restauré au second passage](docs/1c-etape11-cache.png)

**Analyse.** Le cache fonctionne (restauration confirmée dans les logs), mais le gain est faible ici, de l'ordre d'une seconde : le projet n'a que 6 dépendances directes, légères et déjà distribuées en paquets précompilés, et la restauration du cache (~15 Mo) coûte elle-même 1 à 2 s. Les mesures sont à la seconde près et varient d'un runner à l'autre. Le cache deviendra rentable quand les dépendances grossiront (bibliothèques lourdes, compilation) : il évite aussi de dépendre de la disponibilité de PyPI à chaque exécution.

**Étape 12 · Pipeline obligatoire.** Dans le ruleset `protection-main` : **Require status checks to pass** avec les checks `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)`, et **Require branches to be up to date before merging**. Une PR ne peut donc être fusionnée que si le pipeline est vert **sur le code à jour de `main`** : on évite qu'une branche testée sur une ancienne base casse `main` une fois fusionnée.

![Checks obligatoires dans le ruleset](docs/1c-etape12-ruleset.png)

Vérification : la PR #6 casse volontairement `test_health`. Les checks obligatoires `Tests (Python 3.11)` échouent (`Tests (Python 3.12)` est annulé automatiquement par la matrice), et la branche n'est plus à jour avec `main` : le bouton **Merge pull request est grisé**, la fusion est impossible. La PR a ensuite été fermée sans fusion.

![PR #6 bloquée : checks requis en échec, bouton Merge grisé](docs/1c-etape12-pr-bloquee.png)

**Étape 13 · Badge et annulation des exécutions obsolètes.** Badge CI en haut du README : l'état du pipeline sur `main` est visible dès l'arrivée sur le dépôt. Bloc `concurrency` (`group: ci-${{ github.ref }}`, `cancel-in-progress: true`) : si un nouveau commit est poussé sur une branche alors qu'un pipeline tourne encore pour le précédent, celui-ci est annulé, ce qui économise des minutes de runner et donne plus vite le résultat utile.

![Badge CI dans le README](docs/1c-etape13-badge.png)

![Bloc concurrency dans ci.yml](docs/1c-etape13-concurrency.png)

### Bonus · Hook pre-commit
`.pre-commit-config.yaml` lance `ruff` (même version 0.7.4 que le projet) avant chaque commit, après `pip install pre-commit` puis `pre-commit install`. Testé : un commit contenant un import inutilisé est refusé localement (`F401 'os' imported but unused`) avant même d'atteindre GitHub. L'erreur est détectée en moins d'une seconde au lieu d'attendre le pipeline.

## Jour 2 – Build, versionnement et déploiement continu

Approbateurs de l'environnement `production` : **Loupox78** et **ERM-ops** (collaborateurs du dépôt).

### TP 2A · Construire et publier l'image (PR #11)

**Étape 1 · Dockerfile** (`Dockerfile`, `.dockerignore`)

| Exigence | Mise en œuvre |
|---|---|
| Multi-stage | étape `build` : `pip install --prefix=/install -r requirements.txt` ; l'image finale ne fait que `COPY --from=build /install /usr/local` (pas de cache pip ni d'outils de build) |
| Image de base | `python:3.12-slim` pour les deux étapes |
| Non root | `useradd --uid 10001` puis `USER 10001` : une faille dans l'application ne donne pas les droits root dans le conteneur |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app` (serveur de production, pas le serveur de développement Flask) |
| Version | `ARG APP_VERSION` recopié dans `ENV APP_VERSION`, renvoyé par `/health` |
| Base SQLite | `VINCITASKS_DB=/tmp/vincitasks.db` (dossier inscriptible par l'utilisateur non root) |
| HEALTHCHECK | appel de `/health` toutes les 30 s ; l'image slim n'ayant pas `curl`, le test utilise `python -c "urllib.request.urlopen(...)"` |
| Cache des couches | `requirements.txt` copié et installé **avant** le code : modifier le code ne réinstalle pas les dépendances |

`.dockerignore` exclut `.git`, `.venv`, `tests`, `*.db`, ainsi que `.github`, `docs`, les caches Python et le rapport : le contexte de build est plus petit et aucun fichier inutile ou sensible n'entre dans l'image.

**Étape 2 · Test en local**

```text
docker build --build-arg APP_VERSION=0.0.1-local -t vincitasks:local .
curl http://localhost:8000/health   → {"status":"ok","version":"0.0.1-local"}
docker exec vt id                   → uid=10001(vincitasks) gid=10001(vincitasks)
```

Le HEALTHCHECK passe à l'état `healthy`, et l'écriture d'une tâche en base fonctionne avec l'utilisateur non root.

![Test local : /health et utilisateur non root](docs/2a-etape2-test-local.png)

**Taille des images**

| Image | Base | Taille sur disque | Taille compressée (téléchargée) |
|---|---|---|---|
| `vincitasks:local` | `python:3.12-slim` | **196 MB** | **47,3 MB** |
| `vincitasks:full` | `python:3.12` | 1,62 GB | 416 MB |

L'image slim est **environ 8 à 9 fois plus légère**. L'image complète embarque un système Debian complet (compilateurs, en-têtes, outils) inutile à l'exécution. L'image slim se télécharge et démarre plus vite, coûte moins en stockage et réduit la surface d'attaque, avec moins de paquets donc moins de vulnérabilités potentielles.

![Comparaison des tailles](docs/2a-etape2-tailles.png)

**Étape 3 · Publication depuis le pipeline** (`.github/workflows/cd.yml`)
- Déclenché sur `push` dans `main` et sur les tags `v*.*.*`.
- Permissions : `permissions: {}` au niveau du workflow, puis le job `image` ne reçoit que `contents: read` et `packages: write`.
- `docker/setup-buildx-action@v3`, connexion à `ghcr.io` avec `secrets.GITHUB_TOKEN` (jeton éphémère fourni par GitHub, aucun secret en clair), tags calculés par `docker/metadata-action@v5` (`type=sha`, `type=semver,pattern={{version}}`), build et push par `docker/build-push-action@v6` avec `APP_VERSION=${{ steps.meta.outputs.version }}`.
- Cache de build `cache-from: type=gha` / `cache-to: type=gha,mode=max` : au second build, les couches de dépendances sont `CACHED` et l'étape de build passe de **17 s à 12 s**.

**Étape 4 · Première version**

Tag `v1.0.0` poussé : le pipeline publie `ghcr.io/mems932/vincitasks` avec les tags `1.0.0`, `sha-b5d5c46` et `latest`. Package public, téléchargé et lancé en local : `/health` renvoie `"version":"1.0.0"`.

**Digest de l'image 1.0.0** : `sha256:5d24d7a9c8550288e86dd9ba76807fa77c9ca25ad4cbad6ac2acc534ad4427e0`

![Package GHCR et ses tags](docs/2a-etape4-package.png)

**Tag ou digest ?** Un tag (`1.0.0`, `latest`) est une étiquette lisible et **mobile** : on peut la republier pour la faire pointer vers une autre image. Le digest (`sha256:…`) est l'empreinte du contenu de l'image : il est **immuable**, garantit qu'on déploie exactement l'image testée, et c'est pourquoi on déploie par digest.

### TP 2B · Déploiement continu en recette et en production (PR #13)

**Étape 5 · Environnements**

| Environnement | Règles de protection | Justification |
|---|---|---|
| `recette` | aucune approbation ; déploiements autorisés depuis `main` et les tags `v*` | la recette doit recevoir chaque version sans attendre, pour tester au plus tôt |
| `production` | **Required reviewers : Loupox78 et ERM-ops** ; **Prevent self-review** activé ; **contournement par les administrateurs désactivé** ; déploiements autorisés depuis `main` et les tags `v*` | une mise en production doit être validée par une autre personne que celle qui l'a déclenchée, sans exception (même pour l'administrateur du dépôt) ; une branche de travail ne peut jamais atteindre la production |

![Règles de l'environnement production](docs/2b-etape5-production.png)

**Étape 6 · Jobs de déploiement**
- `.gitattributes` (`*.sh text eol=lf`) : les scripts restent en LF même s'ils sont édités sous Windows, sinon `bash` échoue sur le runner Linux.
- `scripts/deploy.sh` remplace le conteneur de l'environnement, et `scripts/smoke-test.sh` interroge `/health` (20 essais) puis **échoue si la version n'est pas celle attendue**. Testé en local : succès avec la bonne version, `exit 1` avec une mauvaise.
- Le job `image` expose `version` et `image`, la référence immuable `ghcr.io/mems932/vincitasks@sha256:…`, calculée avec `${GITHUB_REPOSITORY,,}` (minuscules) et la sortie `digest` de `build-push-action`.
- `deploy-recette` (`needs: image`, `environment: recette`) puis `deploy-production` (`needs: [image, deploy-recette]`, `environment: production`) : connexion à GHCR, **déploiement par digest**, test de fumée sur la version. La production écrit un résumé dans `$GITHUB_STEP_SUMMARY` (image, version, commit, auteur).

**Permissions par job** (`permissions: {}` au niveau du workflow) :

| Job | Permissions | Pourquoi |
|---|---|---|
| `image` | `contents: read`, `packages: write` | lire le code, publier l'image |
| `deploy-recette` / `deploy-production` | `contents: read`, `packages: read` | lire les scripts de déploiement (checkout), tirer l'image |

Aucun secret en clair : l'authentification à GHCR utilise `GITHUB_TOKEN`, jeton éphémère limité au run.

**Pourquoi déployer par digest ?** Le tag `sha-44a7a1d` ou `1.0.0` pourrait être republié entre la recette et la production. Le digest garantit que la production reçoit **exactement** l'image validée en recette : dans le run, recette et production déploient toutes deux `sha256:dc96ce7e…`.

**Étape 7 · Processus complet** (run CD #4, fusion de la PR #13)

1. `Construire et publier l'image` (33 s), puis `Déployer en recette` (12 s, test de fumée OK).
2. Le pipeline **s'arrête** devant la production : « production require an approval to start deploying changes ». L'auteur (`Mems932`) ne peut pas approuver lui-même (`Prevent self-review`).

![Attente d'approbation avant la production](docs/2b-etape7-attente-approbation.png)

3. **Approbation par Loupox78**, puis déploiement en production et test de fumée réussis.

![Pipeline complet : image, recette, production](docs/2b-etape7-pipeline-complet.png)

4. Résumé de déploiement écrit par le job de production :

![Résumé du déploiement en production](docs/2b-etape7-resume-deploiement.png)

| Élément | Valeur |
|---|---|
| Image | `ghcr.io/mems932/vincitasks@sha256:dc96ce7e3cf7feae4a3ee53dd355fc566a2793b443b3a1e8cdee66efc260b407` |
| Version | `sha-44a7a1d` |
| Commit | `44a7a1d10b2879de069573ea5dd5e4f137ff11b5` |
| Approbateur | Loupox78 |

La durée totale du run (≈ 14 min) correspond presque entièrement à l'attente de l'approbation humaine. L'automatisation elle-même prend moins d'une minute.

### TP 2C · Release versionnée et retour arrière (PR #15)

**Étape 8 · Release automatique.** Le job `release` de `cd.yml` ne s'exécute que sur les tags (`if: startsWith(github.ref, 'refs/tags/v')`), **après** la production (`needs: deploy-production`), avec la seule permission `contents: write`. Il lance `gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag`. Une release n'est donc publiée que pour une version **réellement déployée et validée en production**.

Tag `v1.1.0` poussé : image publiée, recette, approbation de la production par **Loupox78**, puis release **v1.1.0** créée automatiquement par `github-actions`, avec des notes générées à partir des PR fusionnées (#12 à #15).

![Pipeline v1.1.0 : image, recette, production, release](docs/2c-etape8-pipeline-v1.1.0.png)

![Release v1.1.0 générée automatiquement](docs/2c-etape8-release-v1.1.0.png)

**Pourquoi un incrément mineur (1.0.0 → 1.1.0) ?** Avec le versionnement sémantique `MAJEUR.MINEUR.CORRECTIF` :
- le champ `priorite` est une **fonctionnalité ajoutée** : nouveau champ en réponse et nouveau paramètre **facultatif** à la création, avec une valeur par défaut `normale` ;
- elle est **rétrocompatible** : un client existant qui n'envoie pas `priority` continue de fonctionner à l'identique, et aucune route ni aucun champ existant n'est supprimé ou modifié ;
- une fonctionnalité nouvelle et compatible relève donc du **MINEUR**. Ce n'est pas un CORRECTIF, car il ne s'agit pas d'une correction de bug, ni un MAJEUR, car rien n'est cassé pour les clients.

_Remarque de traçabilité :_ dans ce dépôt, le tag `v1.0.0` a été posé après la fusion du Jour 1, si bien que le champ `priorite` est déjà présent dans l'image 1.0.0. Les changements effectivement livrés entre 1.0.0 et 1.1.0 (`v1.0.0...v1.1.0`) sont le déploiement continu, la release automatique et le retour arrière : de nouvelles capacités **sans aucun changement incompatible de l'API**, ce qui correspond aussi à un incrément mineur.

**Étape 9 · Workflow de retour arrière** (`.github/workflows/rollback.yml`, « Rollback production »)
- Déclenché manuellement (`workflow_dispatch`) avec une entrée **obligatoire** `version`.
- Job dans l'environnement **`production`** : même approbation obligatoire qu'un déploiement normal (Loupox78 ou ERM-ops, sans auto-approbation ni contournement).
- Vérifie le format `X.Y.Z`. L'entrée passe par une variable d'environnement, jamais directement dans le script, ce qui évite les injections.
- Tire `ghcr.io/mems932/vincitasks:<version>` et **échoue explicitement** si l'image n'existe pas (`::error::L'image … n'existe pas`).
- Résout le tag en **digest** puis déploie par digest, lance le test de fumée sur la version demandée et écrit un résumé.
- Permissions : `contents: read` et `packages: read`.

**Étape 10 · Exercice d'incident** : la 1.1.0 est déclarée défectueuse, retour à la 1.0.0.

| Jalon | Heure (Paris) |
|---|---|
| 1. Décision de revenir à 1.0.0, lancement de « Rollback production » avec `1.0.0` | **14:54:22** |
| Approbation par Loupox78, démarrage du job | 14:55:25 |
| 3. Test de fumée réussi (`"version":"1.0.0"`) | **14:55:36** |

![Retour arrière en attente d'approbation](docs/2c-etape10-rollback-attente.png)

![Retour arrière réussi](docs/2c-etape10-rollback-succes.png)

![Résumé : version 1.0.0 restaurée, approuvée par Loupox78](docs/2c-etape10-rollback-resume.png)

L'image restaurée est `sha256:5d24d7a9…`, **exactement le digest de la 1.0.0** relevé au TP 2A : on est certain d'avoir remis en production le même binaire qu'avant.

**Temps de restauration mesuré : 74 s.**
- 63 s d'**attente de l'approbation humaine** (85 % du total) ;
- 11 s d'**exécution** : tirage de l'image en 3 s, déploiement en 2 s, test de fumée en 2 s.

**Deux idées pour le réduire :**
1. **Raccourcir l'attente d'approbation**, qui représente l'essentiel du temps. On peut désigner une astreinte d'approbateurs toujours disponibles et notifiés immédiatement (Slack ou téléphone plutôt qu'un e-mail), ou réserver aux retours arrière un environnement `production-rollback` qui demande une approbation allégée, avec un seul approbateur parmi l'équipe d'astreinte. En effet, revenir à une version **déjà validée en production** est moins risqué que livrer du nouveau code.
2. **Supprimer le temps de déploiement visible** : garder la version précédente déjà tirée ou déjà démarrée à côté de la nouvelle, en **blue/green**, pour que le retour arrière se réduise à une bascule du trafic quasi instantanée. On peut aussi l'**automatiser** : si le test de fumée ou la supervision détecte une régression juste après un déploiement, le pipeline relance de lui-même la version précédente, sans attendre qu'une personne prenne la décision.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### TP 3A · Chasse aux secrets et durcissement

#### Étape 1 · Inventaire des secrets

`gitleaks git -v` (gitleaks 8.30.1), lancé à la racine du dépôt, analyse **les 29 commits de l'historique** :

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (commit `f92121a`) | `generic-api-key` | **Vrai secret** | `STORAGE_SECRET_ACCESS_KEY` : clé d'accès secrète au stockage, chaîne aléatoire de 40 caractères à forte entropie (5,13). Elle donnerait accès aux données stockées. Elle est présente depuis le premier commit et publiée dans un dépôt public. |

![gitleaks : 1 secret trouvé dans l'historique](docs/3a-etape1-gitleaks.png)

`bandit -r app wsgi.py` : 2 alertes **B105** (`hardcoded_password_string`).

| Alerte bandit | Emplacement | Analyse |
|---|---|---|
| B105 | `app/config.py:8` `SECRET_KEY = "vinci-super-secret-key-2026"` | **vrai secret** : clé de signature Flask (sessions, cookies), lisible et devinable |
| B105 | `app/config.py:10` `STORAGE_SECRET_ACCESS_KEY = "u7Kp…9Pq"` | **vrai secret** : le même que celui trouvé par gitleaks |

bandit signale aussi B104 (écoute sur `0.0.0.0` dans `wsgi.py`), B608 (injection SQL dans `/tasks/search`) et B506 (`yaml.load` non sûr dans `/tasks/import`). Ces trois alertes ne concernent pas les secrets et seront traitées dans la suite du jour 3.

![bandit : alertes B105](docs/3a-etape1-bandit.png)

À noter : `STORAGE_ACCESS_KEY_ID = "AKIAZ7…0001"` n'est détectée par **aucun** des deux outils. C'est pourtant un identifiant de clé : seul, il ne donne pas accès, mais il doit être révoqué avec la clé secrète associée.

**Les deux outils trouvent-ils les mêmes choses ? Non, ils sont complémentaires :**
- **gitleaks** recherche des **formes de secrets** (expressions régulières par fournisseur et entropie) dans **tout l'historique Git** et dans tous les types de fichiers. Il trouve la clé à forte entropie, mais il ignore `SECRET_KEY`, dont l'entropie est trop faible, et `AKIAZ7…0001`, qui ne respecte pas le format exact d'une clé AWS (`[A-Z2-7]{16}`).
- **bandit** est un analyseur **de code Python** : il repère une **chaîne littérale affectée à une variable dont le nom évoque un mot de passe ou une clé**, sans regarder la valeur. Il trouve donc `SECRET_KEY`, mais il ne voit **que le code actuel**, ni l'historique ni les fichiers non Python, et produit plus de faux positifs (n'importe quelle variable nommée `…_KEY`).

Il faut donc les deux : gitleaks pour l'historique et les formats connus, bandit pour le code Python.

#### Étape 2 · Procédure de remédiation

Principe : **un secret publié est compromis**, même s'il a été supprimé. La priorité est de **le rendre inutilisable**, pas de le cacher.

1. **Révoquer et remplacer immédiatement** (dans l'heure, et au plus tard sous 24 h d'après la règle R1 de la PSSI) :
   - désactiver puis supprimer la clé de stockage (`STORAGE_ACCESS_KEY_ID` et sa clé secrète) chez le fournisseur, et en créer une nouvelle ;
   - générer une nouvelle `SECRET_KEY` Flask : toutes les sessions et tous les cookies signés avec l'ancienne deviennent invalides, et les utilisateurs devront se reconnecter.
2. **Stocker les nouveaux secrets dans un coffre** (secrets d'environnement GitHub, ou un gestionnaire de secrets dédié selon la règle R7), jamais dans le code, puis **redéployer** l'application pour qu'elle les utilise.
3. **Prévenir**, dans cet ordre :
   - le **RSSI** (incident de sécurité, traçabilité PSSI) ;
   - le **responsable du service** concerné (propriétaire du stockage) et l'**équipe d'astreinte** ;
   - le **DPO** si des données personnelles ont pu être lues, car une notification à la CNIL sous 72 h peut s'imposer (RGPD) ;
   - l'**équipe de développement**, pour expliquer la cause et la correction.
4. **Vérifier qu'aucun usage frauduleux n'a eu lieu**, sur toute la période d'exposition (du premier commit `f92121a` jusqu'à la révocation) :
   - **journaux d'accès du fournisseur de stockage** : appels faits avec la clé exposée, adresses IP inhabituelles, volumes de téléchargement, objets lus, créés ou supprimés ;
   - **journaux de l'application** : sessions forgées avec l'ancienne `SECRET_KEY`, connexions anormales ;
   - **facturation** du fournisseur (pic de consommation) et **alertes de secret scanning** de GitHub ;
   - consigner les résultats, et conserver les preuves au moins 90 jours (règle R10).
5. **Nettoyer et empêcher la récidive** : retirer les valeurs du code, ajouter gitleaks en CI et en pre-commit, activer la protection des push de GitHub (étapes 3 et 4), puis rédiger un retour d'expérience.

**Faut-il réécrire l'historique Git ?** Non dans notre cas : la **révocation suffit**, et l'historique n'est réécrit que si le secret ne peut pas être révoqué.

| | |
|---|---|
| **Avantages** | le secret disparaît du dépôt pour les futurs clones, et les outils de scan ne le signalent plus |
| **Risques** | `git filter-repo` change les empreintes de **tous** les commits suivants : il faut un **push forcé sur `main`**, interdit par notre ruleset (il faudrait le désactiver temporairement) ; tous les clones, branches et PR ouvertes deviennent incohérents et chaque développeur doit re-cloner ; les liens vers les anciens commits, les tags et les releases sont cassés |
| **Ce que cela ne résout pas** | le secret **a déjà été publié** : il peut avoir été copié par des clones, des forks, des caches, des robots qui surveillent GitHub en temps réel, ou être encore visible dans d'anciennes PR et vues de commits. Réécrire l'historique **ne révoque rien** : seule la révocation protège réellement |

Les secrets révoqués et laissés dans l'historique sont donc **documentés dans `.gitleaksignore`** (empreinte et date de révocation), pour que la CI reste utile sans masquer de nouveaux secrets.

![Procédure de remédiation](docs/3a-etape2-remediation.png)

#### Étape 3 · Externaliser les secrets

- `app/config.py` : chaque valeur en dur est remplacée par `os.environ.get("NOM", "")` (`SECRET_KEY`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`). Le code ne contient plus aucun secret, et `bandit` ne signale plus de B105.
- **Secret d'environnement** `SECRET_KEY` créé dans **Settings › Environments › production**. Sa valeur est aléatoire (48 octets), générée localement, et n'a jamais été affichée ni écrite dans un fichier. Elle n'est accessible qu'aux jobs de l'environnement `production`, donc **après approbation** : c'est ce qui répond à la règle R7 (secrets dans un coffre).
- Transmission au conteneur : `scripts/deploy.sh` lance `docker run … -e SECRET_KEY …`, et le job de production (ainsi que le retour arrière) fournit la valeur via `env: SECRET_KEY: ${{ secrets.SECRET_KEY }}`. `-e SECRET_KEY` sans `=valeur` reprend la variable de l'environnement du job : la valeur n'apparaît ni dans la commande ni dans les logs, et GitHub masque de toute façon les secrets dans les journaux.
- Tests : **9 tests passent toujours**, et `ruff check .` ne signale rien.

#### Étape 4 · gitleaks en CI et en pre-commit

**Workflow `.github/workflows/security.yml`**, job « Secrets (gitleaks) » : `actions/checkout` avec `fetch-depth: 0` (historique complet), puis `gitleaks/gitleaks-action`. Le job se déclenche sur les PR, sur les push vers `main` et à la demande (`workflow_dispatch`, pour un scan complet de l'historique).

**Le job échoue-t-il alors que les secrets ont été retirés ? Oui**, et c'est normal :
- **supprimer un secret du code ne le supprime pas de Git** : il reste dans les commits précédents (`f92121a`), et un scan de l'historique (`gitleaks git`, ou le job lancé à la demande) le retrouve toujours. En local, `gitleaks git` renvoie encore `leaks found: 1` (code de sortie 1) après la correction ;
- sur la PR, le premier passage du job a échoué : il signalait l'identifiant de clé `AKIAZ7…0001`, que j'avais **recopié en entier dans ce rapport** pour l'analyser. C'est un bon exemple de fuite involontaire **dans la documentation**. Ce premier passage utilisait aussi une version de gitleaks différente de celle du poste, dont la règle AWS est plus large.

![Premier passage : le job gitleaks échoue](docs/3a-etape4-gitleaks-ci-echec.png)

Corrections apportées :
- la CI utilise désormais **la même version de gitleaks (8.30.1)** que le poste et le hook pre-commit (`GITLEAKS_VERSION`), pour que les résultats soient **reproductibles** partout ;
- l'identifiant est masqué dans le rapport (`AKIAZ7…0001`) ;
- **`.gitleaksignore`** liste les **empreintes** (champ `Fingerprint`) des seuls secrets **révoqués**, chacune avec un commentaire qui précise la date de révocation (2026-12-02). Un secret nouveau, ou non révoqué, continue donc de faire échouer le job.

Après correction, le job passe au vert :

![Job gitleaks au vert après correction](docs/3a-etape4-gitleaks-ci-succes.png)

**Hook pre-commit** : `.pre-commit-config.yaml` contient le hook officiel gitleaks, avant ruff. Sur ce poste, Windows (Smart App Control) bloque le binaire que pre-commit télécharge : on utilise donc la variante officielle **`gitleaks-docker`** du même dépôt, et pre-commit est lancé avec `python -m pre_commit`. Test : un commit contenant un faux jeton `ghp_` suivi de 36 caractères est **refusé** (`Detect hardcoded secrets… Failed`, règle `github-pat`), et aucun commit n'est créé.

![Commit refusé par le hook gitleaks](docs/3a-etape4-precommit-refus.png)

**Protection côté GitHub** : **Secret scanning** et **Push protection** sont activés. GitHub les active par défaut sur les dépôts publics, et on l'a vérifié par l'API. La push protection bloque côté serveur un push contenant un secret connu, même si le hook local n'est pas installé : c'est la défense en profondeur.

![Secret scanning et push protection activés](docs/3a-etape4-secret-scanning.png)

#### Étape 5 · Durcir les workflows

Appliqué aux **4 workflows** (`ci.yml`, `cd.yml`, `rollback.yml`, `security.yml`) :

| Mesure | Mise en œuvre | Risque couvert |
|---|---|---|
| `permissions: {}` au niveau du workflow, puis droits **par job** | ex. `lint` et `test` : `contents: read` ; `image` : `+ packages: write` ; `release` : `contents: write` seulement | un job compromis n'obtient que les droits strictement nécessaires (règle R7, moindre privilège) |
| `persist-credentials: false` sur **tous** les `actions/checkout` | aucun job n'a besoin de pousser du code | le jeton n'est pas laissé dans `.git/config`, où une étape suivante (dépendance, script) pourrait le lire |
| Actions **épinglées par SHA de commit complet**, version en commentaire | **toutes** les actions, y compris `checkout` et `setup-python`, comme `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0` | un tag comme `v4` peut être déplacé vers du code malveillant si l'action est compromise ; un SHA est immuable |
| Aucune expression `${{ }}` directement dans un `run:` | les valeurs (`needs.*.outputs`, `inputs.version`, `github.event.head_commit.author.name`) passent par `env:` | injection de commandes : un nom d'auteur ou une entrée contenant `"; curl … \| sh` serait exécuté par le shell |

Les noms des jobs `Lint (ruff)` et `Tests (Python 3.x)` sont conservés, car ce sont les checks obligatoires du ruleset de `main`. Dependabot (étape 6) mettra à jour automatiquement les SHA épinglés.

#### Étape 6 · Dependabot

`.github/dependabot.yml` : mises à jour **hebdomadaires** pour trois écosystèmes. Chacun a son préfixe de commit conventionnel : `pip` (`chore(deps)`), `github-actions` (`chore(ci)`) et `docker` (`chore(docker)`).

Dès la fusion, Dependabot a ouvert **11 PR**. Conformément au TP, elles ne sont **pas fusionnées** pour l'instant.

![PR ouvertes par Dependabot](docs/3a-etape6-dependabot.png)

| Écosystème | PR ouvertes | Observations |
|---|---|---|
| `pip` (5) | flask 3.0.3 → 3.1.3, jinja2 3.1.4 → 3.1.6, requests 2.31.0 → 2.34.2, pyyaml 6.0.2 → 6.0.4, pytest 8.3.3 → 9.2.0 | flask, jinja2 et requests **corrigent des vulnérabilités connues** (confirmé par `pip-audit -r requirements.txt` : 25 vulnérabilités dans 4 paquets). Ces PR relèvent de la règle R3 et sont **prioritaires** |
| `github-actions` (5) | checkout 4 → 7, setup-python 5 → 7, upload-artifact 4 → 7, docker/login-action 3 → 4, docker/metadata-action 5 → 6 | Dependabot met à jour **les SHA épinglés et le commentaire de version**. Ce sont des **versions majeures** : à relire (notes de version) et à valider par la CI une par une |
| `docker` (1) | `python:3.12-slim` → `3.15-slim` | changement de version de Python : à tester, car la matrice CI couvre 3.11 et 3.12 seulement |

**Observations :**
- **werkzeug 3.0.3 est vulnérable** (7 avis `pip-audit` distincts, le premier corrigé en 3.0.6), mais **aucune PR** n'a été ouverte pour lui. Par défaut, Dependabot limite à **5 PR ouvertes par écosystème** (`open-pull-requests-limit`), et le quota `pip` est atteint. Une vulnérabilité peut donc rester sans PR : il faut compléter Dependabot par un **audit bloquant en CI** (pip-audit, partie suivante du TP), ou grouper les mises à jour (`groups:`).
- Chaque PR Dependabot passe par la **même chaîne de contrôle** que le code : PR obligatoire, CI (lint, tests 3.11/3.12), gitleaks. Aucune n'est fusionnée automatiquement.

**Scan complet de l'historique** : lancé à la demande (`workflow_dispatch`) après fusion, avec gitleaks 8.30.1 et le `.gitleaksignore`, il est **vert**. Seuls les secrets révoqués et documentés sont ignorés.

### TP 3B · Pipeline de sécurité (PR #31)

#### Étape 7 · Compléter `security.yml`

Déclencheurs : `push` sur `main`, `pull_request` vers `main`, `schedule` hebdomadaire (`cron: "0 6 * * 1"`, chaque lundi à 06:00 UTC) et `workflow_dispatch`. Le déclenchement planifié détecte les **nouvelles CVE publiées sur du code qui n'a pas changé** : une dépendance saine aujourd'hui peut devenir vulnérable la semaine prochaine.

Les 5 jobs tournent **en parallèle** (aucun `needs`). Chacun n'a que ses propres permissions, et toutes les actions sont épinglées par SHA, comme au 3A.

| Job | Outil | Configuration | Bloquant ? | Règle PSSI |
|---|---|---|---|---|
| `secrets` | gitleaks | historique complet, `.gitleaksignore` | **Oui** | R1 |
| `sast` | Semgrep (conteneur `semgrep/semgrep`) | `semgrep scan --config p/python --config p/owasp-top-ten --sarif --output semgrep.sarif`, puis `github/codeql-action/upload-sarif@v3` (permission `security-events: write`) | Non (rapport dans Code scanning) | R4 |
| `bandit` | Bandit | `bandit -r app wsgi.py --severity-level medium` | **Oui** | R4 (moyenne et plus = bloquant) |
| `sca` | pip-audit et Trivy | `pip-audit -r requirements.txt`, puis Trivy `scan-type: fs`, `severity: HIGH,CRITICAL`, `ignore-unfixed: true`, `exit-code: "1"` | **Oui** | R3 |
| `image` | Trivy et SBOM | `docker build`, scan de l'image (mêmes seuils), puis SBOM `format: cyclonedx` archivé avec `upload-artifact` (`retention-days: 90`) | **Oui** | R5, R6, R10 |

Choix de conception :
- dans `sca`, Trivy s'exécute **même si pip-audit a échoué** (`if: success() || failure()`) : un seul passage montre tous les problèmes, au lieu de les découvrir un par un ;
- dans `image`, le **SBOM est produit et archivé même si l'image est vulnérable**. L'inventaire sert justement à savoir ce qui est livré, et il est d'autant plus utile en cas de vulnérabilité.

Le SBOM CycloneDX 1.6 recense **104 composants** (paquets Debian de l'image de base et bibliothèques Python). Il est conservé **90 jours** : expiration le 2027-03-02, conformément aux règles R6 et R10.

![SBOM archivé 90 jours](docs/3b-etape7-sbom.png)

#### Étape 8 · Rendre les contrôles obligatoires

Les jobs `Secrets (gitleaks)`, `Bandit`, `SCA (pip-audit, Trivy)` et `Image (Trivy, SBOM)` sont ajoutés aux **status checks requis** du ruleset `protection-main`, en plus de `Lint (ruff)` et des deux jobs de tests. `SAST (Semgrep)` n'est pas requis : il est non bloquant par conception. La branche doit aussi être à jour avec `main`, et personne ne peut contourner les règles (bypass vide).

![Checks obligatoires du ruleset de main](docs/3b-etape8-checks-obligatoires.png)

**Preuve du blocage** : une PR de démonstration (#33, modification sans effet du README) a été ouverte après l'activation. La CI et gitleaks passent, mais `Bandit`, `SCA` et `Image` échouent : la PR est **BLOCKED** et ne peut pas être fusionnée. Elle a ensuite été fermée sans fusion.

![PR #33 bloquée par les contrôles de sécurité](docs/3b-etape8-pr-bloquee.png)

**Lancé sur le code actuel, le workflow échoue**, comme attendu : 3 jobs bloquants sont en échec.

![Résultat des jobs : Bandit, SCA et Image en échec](docs/3b-etape8-resultat-jobs.png)

**Problèmes détectés :**

| Outil | Règle ou CVE | Fichier | Sévérité | Commentaire |
|---|---|---|---|---|
| Bandit | B104 `hardcoded_bind_all_interfaces` | `wsgi.py:6` | MEDIUM | `app.run(host="0.0.0.0", debug=True)` : serveur de développement exposé sur toutes les interfaces, avec le débogueur Werkzeug |
| Bandit | B608 `hardcoded_sql_expressions` | `app/routes.py:70` | MEDIUM | **injection SQL** : `q` est concaténé dans la requête de `/tasks/search` |
| Bandit | B506 `yaml_load` | `app/routes.py:78` | MEDIUM | `yaml.load(..., Loader=yaml.Loader)` sur des données envoyées par l'utilisateur (`/tasks/import`) : **exécution de code** possible |
| Semgrep | `python.flask.security.injection.tainted-sql-string` | `app/routes.py:70` | Error (élevée) | même injection SQL, confirmée par analyse de flux (donnée de requête → SQL) |
| Semgrep | `python.lang.security.deserialization.avoid-pyyaml-load` | `app/routes.py:78` | Error (élevée) | même désérialisation non sûre |
| Semgrep | `python.flask.security.audit.app-run-param-config.avoid_app_run_with_bad_host` | `wsgi.py:6` | Warning | même écoute sur `0.0.0.0` |
| Semgrep | `dependabot-missing-cooldown` (×3) | `.github/dependabot.yml:5`, `:13`, `:21` | Warning | pas de délai avant d'adopter une nouvelle version : une version piégée publiée sur PyPI serait proposée immédiatement |
| pip-audit | PYSEC-2026-2151 | `requirements.txt` (flask 3.0.3) | non fournie | corrigée en 3.1.3 |
| pip-audit | PYSEC-2026-2045, -1860, -3417 (corrigées en 3.0.6), -2046 (3.1.4), -2044 (3.1.5), -2320 (3.1.6), -4312 (3.1.9) | `requirements.txt` (werkzeug 3.0.3, dépendance de Flask) | non fournie | 7 vulnérabilités, corrigées à partir de 3.1.9 |
| pip-audit | PYSEC-2026-1475, -1472 (3.1.5), -1471 (3.1.6) | `requirements.txt` (jinja2 3.1.4) | non fournie | corrigées en 3.1.6 |
| pip-audit | PYSEC-2026-1873 (2.32.0), -1872 (2.32.4), -2275 (2.33.0) | `requirements.txt` (requests 2.31.0) | non fournie | corrigées en 2.33.0 |
| Trivy fs | aucune | `requirements.txt` | — | 0 vulnérabilité HIGH ou CRITICAL corrigeable |
| Trivy image | **CVE-2026-124851** | paquet Debian `libzstd1` 1.5.7+dfsg-1 (image de base `python:3.12-slim`, Debian 13.8) | **HIGH** | corrigée dans 1.5.7+dfsg-1+deb13u1 : il faut reconstruire sur une image de base à jour |

pip-audit annonce « 25 known vulnerabilities in 4 packages » parce qu'il affiche chaque avis plusieurs fois. Après dédoublonnage, il y a **14 vulnérabilités distinctes**.

![Bandit : 3 anomalies de sévérité moyenne](docs/3b-etape8-bandit.png)

![pip-audit : 14 vulnérabilités dans 4 paquets](docs/3b-etape8-pip-audit.png)

![Trivy : 1 CVE HIGH dans l'image, rien sur requirements.txt](docs/3b-etape8-trivy.png)

**Security › Code scanning** : les 6 alertes Semgrep sont publiées sur `main`, avec la règle, le fichier et la ligne. Elles restent ouvertes tant que le code n'est pas corrigé.

![Security › Code scanning : 6 alertes Semgrep](docs/3b-etape8-code-scanning.png)

**Analyse :**
- **Bandit et Semgrep se recoupent** sur les 3 failles du code (B104/B608/B506). Semgrep va plus loin : il **suit la donnée** depuis la requête HTTP jusqu'au SQL (`tainted-sql-string`), ce qui réduit les faux positifs (Bandit ne donne qu'une confiance « Low » à B608). Il analyse aussi les fichiers de configuration (`dependabot.yml`).
- **pip-audit et Trivy fs ne disent pas la même chose** sur `requirements.txt`. pip-audit échoue dès **qu'une** vulnérabilité connue existe, quelle que soit sa sévérité, alors que Trivy n'échoue que sur du **HIGH ou CRITICAL corrigeable** (règle R3) et ne trouve rien. pip-audit est donc **plus strict que la PSSI**. On le garde bloquant, car toutes ces vulnérabilités ont un correctif disponible.
- **L'image** est vulnérable par sa **couche système**, et non par le code de l'application. Le Dockerfile est correct (image slim, utilisateur non root), mais une image de base se périme : il faut la reconstruire régulièrement. C'est ce que permettent le déclenchement hebdomadaire de Trivy et la PR Dependabot `docker`.
- Les corrections (code, dépendances, image) sont l'objet de la **partie C**. Tant qu'elles ne sont pas faites, **plus rien ne peut être fusionné dans `main`** : c'est l'effet recherché par la règle « contrôles obligatoires ».

### TP 3C · Remédiation, non-régression et conformité (PR #35)

#### Étape 9 · Corriger le code (tests d'abord)

Méthode suivie sur la branche `fix/securite` : **les tests sont écrits et commités seuls**, avant toute correction (commit `e978b95`, « tests de non-régression, échouent sur le code actuel »). Les corrections arrivent dans un second commit (`22062d8`). L'historique Git garde donc la trace de la méthode.

| Faille | Test de non-régression (`tests/test_security.py`) | Correction |
|---|---|---|
| Injection SQL dans `/tasks/search` (B608, `tainted-sql-string`) | `test_recherche_injection_sql_ne_renvoie_rien` : `?q=' OR '1'='1` doit renvoyer **aucune** tâche. `test_recherche_normale_fonctionne_toujours` vérifie qu'on ne casse pas la fonctionnalité | **requête paramétrée** `LIKE ?` avec `f"%{q}%"` : la saisie n'est plus jamais interprétée comme du SQL |
| Désérialisation YAML (B506, `avoid-pyyaml-load`) | `test_import_yaml_refuse_os_system` : un document `!!python/object/apply:os.system` doit être **refusé (400)**. `test_import_yaml_n_execute_aucun_code` : un `!!python/object/apply:builtins.open` ne doit **créer aucun fichier**. Plus un test de document qui n'est pas une liste, et un test d'import valide | `yaml.safe_load` (types simples uniquement), `YAMLError` → 400, et validation que le document est **une liste de titres** |
| Serveur de développement (B104, `avoid_app_run_with_bad_host`) | `test_serveur_dev_sans_debug` et `test_serveur_dev_n_ecoute_pas_toutes_les_interfaces` analysent `wsgi.py` (AST) | `app.run(host="127.0.0.1", port=8000)`, sans `debug=True`. La production utilise gunicorn (Dockerfile) |

**Avant correction : 6 tests sur 8 échouent.** Les 2 tests « fonctionne toujours » passent, ce qui est normal. Le test `n_execute_aucun_code` échoue avec `io.UnsupportedOperation` : l'ancien code a **réellement exécuté** `open()` à partir du YAML reçu, ce qui prouve que la faille était exploitable.

![Tests de sécurité : 6 échecs avant correction](docs/3c-etape9-tests-avant-echec.png)

**Après correction : 8 tests sur 8 passent, et 17 tests au total** (les 9 tests existants plus les 8 nouveaux). Bandit `--severity-level medium` ne signale plus rien.

![Tests de sécurité : succès après correction, Bandit propre](docs/3c-etape9-tests-apres-succes.png)

#### Étape 10 · Mettre à jour les dépendances

| Paquet | Avant | Après | Vulnérabilités corrigées |
|---|---|---|---|
| Flask | 3.0.3 | **3.1.3** | 1 (PYSEC-2026-2151) |
| Werkzeug | 3.0.3 | **3.1.9** | 7 (aucune PR Dependabot à cause de la limite de 5 PR) |
| Jinja2 | 3.1.4 | **3.1.6** | 3 |
| requests | 2.31.0 | **2.34.2** | 3 |
| PyYAML | 6.0.2 | **6.0.4** | — (alignement sur Dependabot) |
| gunicorn | 22.0.0 | 22.0.0 | aucune vulnérabilité connue : passer à la version majeure 27 sans besoin de sécurité serait un risque inutile |

Résultat : `pip-audit -r requirements.txt` affiche **« No known vulnerabilities found »**, et les 17 tests passent. Les PR Dependabot correspondantes deviennent sans objet.

![pip-audit propre après mise à jour](docs/3c-etape10-pip-audit-propre.png)

**Image** : la CVE HIGH `CVE-2026-124851` (`libzstd1`) venait de la **couche Debian** de `python:3.12-slim`. Le Dockerfile applique désormais les correctifs de sécurité Debian dans l'image finale (`apt-get update && apt-get upgrade -y`, puis nettoyage de `/var/lib/apt/lists`). `libzstd1` passe en `1.5.7+dfsg-1+deb13u1`, la version corrigée, et Trivy image ne signale plus rien. L'image reste non root (`uid=10001`) et ne grossit que de 5 Mo (196 → 201 MB).

**Configuration Dependabot** : ajout d'un `cooldown` de **7 jours** par écosystème (valeur recommandée par la règle Semgrep : un premier essai à 3 jours restait signalé), ce qui ferme les 3 alertes `dependabot-missing-cooldown`. Une nouvelle version n'est proposée qu'après 7 jours, le temps qu'une éventuelle version piégée soit repérée et retirée.

**Résultat final sur `main`** : les 5 jobs du workflow Security sont verts, et les 3 alertes Code scanning du code (SQL, YAML, serveur de développement) sont **fermées comme corrigées**.

![Pipeline de sécurité entièrement vert sur main](docs/3c-pipeline-securite-vert.png)

#### Étape 11 · Documenter une exception (`.trivyignore`)

Plus aucune vulnérabilité ne reste sans correctif : il n'y a donc **aucune exception réelle**. Le fichier contient une **exception fictive commentée**, qui montre le format exigé par la règle R8 :

```text
# Identifiant   : CVE-2026-99999 (fictif)
# Justification : composant non exposé, aucun correctif publié par l'éditeur à ce jour
# Validé par    : RSSI (validation fictive) le 2026-12-02
# Expiration    : 2027-01-01 (30 jours) – à réévaluer avant cette date
CVE-2026-99999 exp:2027-01-01
```

La syntaxe `exp:` est interprétée par Trivy : **passé le 2027-01-01, l'exception cesse d'elle-même de s'appliquer** et le job redevient bloquant. La limite de 30 jours de R8 est donc appliquée par l'outil, pas seulement écrite.

#### Étape 12 · Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** Aucun secret dans le code ni l'historique ; révocation sous 24 h | gitleaks (historique complet), hook pre-commit gitleaks, secret scanning et push protection de GitHub | `security.yml` › `secrets` (check obligatoire), poste du développeur (pre-commit), serveur GitHub (push protection) | logs et rapport SARIF gitleaks, alertes Secret scanning, `.gitleaksignore` daté | la **révocation sous 24 h** est un processus humain, non automatisable ; un secret au format inconnu (faible entropie, comme l'ancienne `SECRET_KEY`) peut échapper aux règles ; le hook pre-commit se contourne avec `--no-verify` (la CI reste le filet) |
| **R2** Revue par une personne distincte et approbation tracée avant déploiement | PR obligatoire sur `main` (ruleset, sans contournement) ; environnement `production` avec approbateurs requis et **Prevent self-review** | ruleset `protection-main`, `cd.yml` › `deploy-production` | historique des PR, approbations des déploiements (Loupox78), résumé de déploiement | **partiellement couverte** : la revue de code en PR n'exige **0 approbation** (configuration choisie au Jour 1, en solo). Proposition : passer à 1 approbation et à la revue des Code Owners, maintenant que des collaborateurs existent |
| **R3** Aucune vulnérabilité haute ou critique corrigeable en production | pip-audit (toute sévérité), Trivy fs et image (HIGH/CRITICAL, `ignore-unfixed`), Dependabot, scan hebdomadaire | `security.yml` › `sca` et `image` (checks obligatoires), `schedule` du lundi | logs pip-audit et Trivy, PR Dependabot | une CVE publiée **après** le déploiement n'est détectée qu'au prochain scan (au plus 7 jours) ; l'image déjà en production n'est pas re-scannée ; `ignore-unfixed` masque les vulnérabilités sans correctif |
| **R4** Analyse de sécurité automatisée à chaque modification ; sévérité moyenne et plus bloquante | Bandit `--severity-level medium` (bloquant), Semgrep `p/python` + `p/owasp-top-ten` | `security.yml` › `bandit` (obligatoire) et `sast` (rapport) | logs Bandit, alertes **Security › Code scanning** (SARIF Semgrep) | Semgrep est non bloquant par choix du TP : une alerte Semgrep sans équivalent Bandit (par exemple sur la configuration) ne bloque pas. Faux négatifs possibles : aucune analyse statique ne voit toutes les failles logiques |
| **R5** Image minimale maintenue, non root, analysée avant publication | Dockerfile `python:3.12-slim` multi-stage, `USER 10001`, `apt-get upgrade` ; Trivy image ; Dependabot `docker` | `Dockerfile`, `security.yml` › `image` (obligatoire, sur la PR avant fusion, donc avant publication par `cd.yml`) | logs Trivy image, test `uid=10001` (Jour 2) | l'image publiée par `cd.yml` est reconstruite après le scan de la PR : en théorie, l'image de base peut changer entre les deux. Proposition : scanner aussi dans `cd.yml`, juste avant le push |
| **R6** SBOM produit et conservé pour chaque version livrée | Trivy `format: cyclonedx` | `security.yml` › `image`, artefact `sbom-cyclonedx` (90 jours) | SBOM CycloneDX 1.6 (104 composants) | **partiellement couverte** : le SBOM est produit par `security.yml` et non par `cd.yml`, il n'est donc pas rattaché au **digest exact** de chaque version livrée. Il n'est conservé que 90 jours, moins longtemps que la durée de vie d'une version. Proposition : générer le SBOM dans `cd.yml` et l'attacher à la release GitHub (conservation permanente) ou à l'image comme attestation |
| **R7** Moindre privilège ; secrets dans un coffre | `permissions: {}` puis droits par job, `persist-credentials: false`, actions épinglées par SHA ; secret `SECRET_KEY` dans l'environnement `production` | tous les workflows ; Settings › Environments | fichiers de workflow versionnés, secrets d'environnement | le moindre privilège est vérifié **à la relecture**, sans contrôle automatique : on pourrait ajouter zizmor ou actionlint en CI. GitHub Secrets n'est pas un coffre dédié (pas de rotation automatique) |
| **R8** Dérogation justifiée, validée par le RSSI, 30 jours maximum | `.trivyignore` avec `exp:` (expiration appliquée par Trivy), `.gitleaksignore` daté | fichiers d'exception versionnés, lus par `sca`, `image` et `secrets` | historique Git des fichiers d'exception | la **validation par le RSSI** n'est pas imposée techniquement, et rien n'oblige la date d'expiration à respecter les 30 jours. Proposition : CODEOWNERS sur `.trivyignore` et `.gitleaksignore` avec le RSSI comme propriétaire et la revue des Code Owners obligatoire ; un job qui refuse une ligne sans `exp:` ou avec une date à plus de 30 jours |
| **R9** Tests de sécurité dynamiques en recette avant la production | *(Jour 3 : non couverte)* → **Jour 4 : OWASP ZAP baseline** sur l'application démarrée en recette simulée, avec règles `zap-rules.tsv` (FAIL bloquant) | `dast.yml`, déclenché après le CD (`workflow_run`) ou à la demande | rapport ZAP HTML et JSON archivé 90 jours ; test de non-régression `tests/test_en_tetes.py` | **partiellement couverte** : comme le demande le TP, le DAST tourne **après** le workflow CD, donc après la production, et non **avant**. Proposition : déplacer le scan dans `cd.yml`, entre `deploy-recette` et `deploy-production`, pour qu'un FAIL empêche réellement la mise en production. Le scan baseline est passif : il ne teste ni l'injection SQL ni l'authentification (scan actif `zap-full-scan` à prévoir) |
| **R10** Journaux et preuves conservés au moins 90 jours | rétention GitHub Actions des journaux et artefacts réglée à **90 jours** (maximum autorisé pour le dépôt) ; artefact SBOM `retention-days: 90` | paramètres du dépôt, `security.yml` | journaux des runs, artefacts SBOM et SARIF, alertes Code scanning | 90 jours est **le minimum exigé et aussi le maximum** de GitHub pour ce dépôt : aucune marge. Proposition : exporter périodiquement les preuves (SBOM, SARIF, résumés) vers un stockage d'archives dédié |

## Jour 4 – DAST, non-régression, performance du pipeline

### Étape 1 · DAST avec OWASP ZAP

**Workflow `.github/workflows/dast.yml`** :
- **déclencheurs** : `workflow_run` après le workflow `CD` (`types: [completed]`) et `workflow_dispatch` (lancement manuel) ;
- **condition** : le job ne s'exécute que si le CD a réussi (`github.event.workflow_run.conclusion == 'success'`) ;
- **recette simulée** : construction de l'image, démarrage avec `scripts/deploy.sh`, test de fumée, puis création d'une tâche de test (`POST /tasks`) ;
- **scan** : `zap-baseline.py -t http://localhost:8000/tasks -c zap-rules.tsv -r zap-rapport.html -J zap-rapport.json -I`, dans le conteneur `ghcr.io/zaproxy/zaproxy:stable` ;
- **archivage** : `zap-rapport.html` et `zap-rapport.json` avec `upload-artifact` (`if: always()`, conservés 90 jours, règle R10) ;
- **durcissement** : `permissions: contents: read` seulement, `timeout-minutes: 15`, actions épinglées par SHA. Le code extrait est celui de `main` et **jamais celui du run déclencheur** : Semgrep l'avait signalé à la première version (`workflow-run-target-code-checkout`), car avec `workflow_run`, extraire `head_sha` peut exécuter du code non relu dans un contexte privilégié.

**Premier scan (code du Jour 3)** : **échec**, 1 FAIL et 3 WARN.

![Premier scan ZAP : 1 FAIL, 3 WARN](docs/4-etape1-zap-avant.png)

![Rapport HTML ZAP archivé : 1 alerte Medium, 3 Low, 1 Informational](docs/4-etape1-zap-rapport-html.png)

**Décision pour chaque alerte** (fichier `zap-rules.tsv`, séparateurs tabulation, `*.tsv text eol=lf` dans `.gitattributes`) :

| Règle | Alerte (risque ZAP) | Décision | Justification et lien PSSI |
|---|---|---|---|
| 10021 | X-Content-Type-Options manquant (Low) | **FAIL** | sans `nosniff`, un navigateur peut interpréter une réponse comme du HTML ou du JavaScript (XSS par confusion de type). Correction triviale, donc **bloquant** (R9 : défaut corrigeable avant la production) |
| 10038 | Content-Security-Policy absente (**Medium**) | WARN → **FAIL** | alerte de sévérité moyenne : la logique de la règle R4 (moyenne et plus = bloquant) s'applique aussi au DAST. Une fois corrigée, elle est **promue en FAIL** pour bloquer toute régression |
| 10063 | Permissions-Policy absente (Low) | **WARN** | API JSON sans fonctionnalité navigateur, risque faible. En-tête ajouté quand même, suivi sans bloquer |
| 90004 | Cross-Origin-Resource-Policy manquante (Low) | **WARN** | corrigée (`same-origin`), mais la valeur dépendra des futurs clients légitimes de l'API (front-end sur un autre domaine) : suivie sans bloquer |
| 10049 | Contenu stockable ou non stockable (Informational) | **IGNORE** | informatif. Avec `Cache-Control: no-store`, la réponse n'est plus conservée par les caches, donc plus de risque de fuite par un proxy |
| 10055 | CSP sans directive de repli (`form-action`), apparue après la correction (Low) | **WARN** | corrigée en ajoutant `form-action 'none'`. La politique CSP elle-même est déjà protégée en FAIL par 10038 |

#### Étape 2 · Corriger et protéger

- `app/__init__.py` : une fonction `@app.after_request` ajoute à **toutes** les réponses, y compris les erreurs 400 et 404, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; form-action 'none'`, `Cache-Control: no-store`, `Permissions-Policy` et `Cross-Origin-Resource-Policy: same-origin`.
- `tests/test_en_tetes.py`, le **test de non-régression du DAST**, vérifie les 5 en-têtes sur 6 réponses (`/health`, `/tasks`, recherche, 404, création réussie, création refusée en 400). Écrit avant la correction, il **échouait sur les 6 cas**, puis passe une fois l'application corrigée. Commits séparés : `5a6f602` (test), puis `9fdbcda` (correction).
- **Nouveau scan : succès**, avec 0 FAIL et 66 contrôles réussis.

![Scan ZAP après correction : 0 FAIL, en-têtes présents](docs/4-etape2-zap-apres.png)

#### Étape 3 · IAST pédagogique

**Fonctionnement** (`tests/test_iast.py`) :
1. Le test **instrumente le puits** : `get_db` est remplacé par une sonde qui intercepte chaque appel `execute(sql, params)`.
2. Les requêtes HTTP de test envoient un **marqueur** (`ZZTAINTZZ`) dans chaque entrée utilisateur (titre, `?q=`, YAML).
3. On suit le **flux** de la donnée : si le marqueur apparaît **dans le texte SQL lui-même**, et non dans les paramètres liés, c'est que la donnée a atteint la requête sans paramétrage. Une injection est possible, et le test échoue.

C'est de l'analyse **à l'exécution**, de l'intérieur de l'application : contrairement au SAST, on observe le chemin réellement emprunté par la donnée.

**Code de départ** (premier commit `f92121a`, extrait dans une copie temporaire) : **échec** sur `/tasks/search`. La requête exécutée contient `LIKE '%ZZTAINTZZ%'`, le marqueur dans le SQL.

![IAST : échec sur le code de départ](docs/4-etape3-iast-echec-code-depart.png)

**Code corrigé du Jour 3** (requête paramétrée `LIKE ?`) : **3 cas sur 3 passent**.

![IAST : succès sur le code corrigé](docs/4-etape3-iast-succes-code-corrige.png)

**Ce que ce test ne peut pas détecter, et pourquoi :**
- **la désérialisation YAML** (`yaml.load`, faille du Jour 3) : le seul puits instrumenté est `execute()`, et une faille qui ne passe pas par SQL est invisible ;
- **le débogueur et l'écoute sur `0.0.0.0`** de `wsgi.py`, les **en-têtes manquants**, les **dépendances vulnérables** : ce sont des problèmes de configuration ou de composants, pas de flux de données ;
- **les chemins non exercés** : seules 3 routes sont testées, et une nouvelle route vulnérable sans test ne serait pas vue (la couverture dépend des tests fonctionnels) ;
- **un marqueur transformé** (encodé, tronqué, mis en majuscules) avant d'atteindre le SQL : la recherche par sous-chaîne ne le reconnaît plus, ce qui crée un faux négatif ;
- **les failles d'autorisation ou de logique métier**, qui n'ont pas de « puits » à surveiller.

#### Étape 4 · Performance du pipeline

**Optimisations appliquées** (PR #41) :
1. **`concurrency`** sur le workflow Security : un nouveau push sur une branche annule le scan devenu obsolète. La CI l'avait déjà depuis le Jour 1.
2. **`timeout-minutes` sur chaque job** de tous les workflows (5 à 20 min selon le job). Sans cela, un job bloqué consomme jusqu'à **6 h** de runner.
3. **Cache des couches Docker** (`cache-from` / `cache-to: type=gha`) dans le job image de Security, avec une **reconstruction complète lors du scan hebdomadaire**. Sinon, la couche `apt-get upgrade` mise en cache figerait les correctifs Debian.
4. **`paths-ignore` sur le CD** (`RAPPORT.md`, `README.md`, `docs/**`) : une modification de documentation seule ne reconstruit ni ne redéploie plus rien. Je l'ai appliqué **uniquement au CD**, volontairement : CI et Security portent des **checks obligatoires**, et un workflow ignoré ne rapporterait jamais son statut, ce qui laisserait la PR **bloquée indéfiniment** (« Expected — waiting for status »).

| Workflow | Durée avant | Optimisation | Durée après |
|---|---|---|---|
| CI | 24 à 39 s | `concurrency` (déjà présent), `timeout-minutes` | 27 à 29 s (inchangé : déjà rapide, cache pip depuis le Jour 1) |
| Security | 37 à 52 s (job image 32 à 49 s, dont 8 à 13 s de build) | `concurrency`, `timeout-minutes`, cache Docker `type=gha` | 41 à 60 s. Le **build** passe de 12 s à **8 s** (8 couches `CACHED`), mais le job image ne raccourcit pas (53 → 55 s) : l'installation de Buildx et l'export du cache coûtent autant que le gain sur une si petite image |
| CD | environ 51 s d'automatisation (image 30 s, recette 9 s, production 12 s) **à chaque fusion**, plus l'attente d'approbation | `paths-ignore` sur la documentation, `timeout-minutes` | **0 s pour une fusion de documentation seule** (aucun run, aucune image, aucune approbation à demander). Inchangé pour une modification de code |
| DAST | nouveau | `timeout-minutes: 15` | environ 80 s (dont environ 40 s pour télécharger l'image ZAP) |

**Analyse honnête** : sur un projet aussi petit, le pipeline est déjà sous la minute. Le vrai gain n'est pas la durée d'un run, mais le **nombre de runs inutiles** évités (documentation, scans obsolètes annulés) et la **protection contre les jobs bloqués**. Le chemin critique de Security est **Semgrep, environ 37 s, dont environ 30 s pour télécharger son conteneur** : la prochaine optimisation serait d'utiliser une image Semgrep mise en cache, ou de ne lancer le SAST complet qu'une fois par nuit et un SAST incrémental (fichiers modifiés seulement) sur les PR.

#### Étape 5 · Indicateurs DORA et SLO

```text
=== Indicateurs DORA sur 7 jours ===
Fréquence de déploiement : 9, soit 1.29 par jour
Délai de mise en production : médiane 5.1 min
Taux d'échec des changements : 11 % (1 rollback(s))
Temps de restauration (rollback) : médiane 1.1 min

=== Performance de la CI (82 exécutions) ===
Durée médiane : 0.5 min, p95 : 0.8 min
Taux de succès : 95 %
SLO 95 % des CI < 10 min : respecté
```

![Sortie de scripts/dora.py](docs/4-etape5-dora.png)

**Critique des hypothèses du script :**

| Hypothèse du script | Réaliste ? | Ce qu'il faudrait changer pour une vraie équipe |
|---|---|---|
| **Un déploiement** = un run « CD » réussi | non : un run CD inclut l'approbation humaine, et plusieurs runs CD de **documentation** ont été comptés comme des « déploiements » (avant `paths-ignore`). Les runs CD jamais approuvés ne sont comptés ni comme succès ni comme échecs | compter les **déploiements effectifs en production** (API GitHub *Deployments* de l'environnement `production`, ou événements émis par la plateforme) |
| **Un échec de changement** = un run CD en échec ou un rollback | non : un run CD qui échoue **avant** la production (en recette) n'a rien cassé en production, c'est un contrôle qui a fonctionné. À l'inverse, un incident de production sans rollback (correctif rapide, désactivation d'une fonctionnalité) n'est pas compté. Ici, les 11 % viennent de **l'exercice d'incident simulé** du Jour 2 | relier les échecs aux **incidents réels** (outil de supervision, tickets d'incident) et compter les correctifs d'urgence (*hotfix*), pas seulement les rollbacks |
| **Temps de restauration** = durée du workflow de rollback | non : il ignore le temps de **détection** et de **décision**. Le script donne 1,1 min, alors que le temps mesuré au Jour 2, de la décision au test de fumée réussi, était de 74 s, attente d'approbation comprise. Dans la réalité, la détection d'un incident prend souvent bien plus longtemps | mesurer de **l'ouverture de l'incident** (alerte de supervision) jusqu'au **retour du service** |
| **Délai de mise en production** = date du commit → fin du CD réussi | partiellement : l'attente d'approbation y est incluse, ce qui est juste, mais la date de commit ne reflète pas le début du travail, et la **fusion** n'est pas distinguée du commit | mesurer du **premier commit de la PR** jusqu'au déploiement effectif, et suivre aussi la médiane et le p90 sur 30 jours (7 jours, c'est trop peu de données) |
| **SLO de la CI** : 95 % des CI en moins de 10 min | oui comme objectif, mais il est **trop large** pour ce projet (p95 = 0,8 min) : il ne détecterait pas une dégradation d'un facteur 10 | un SLO proche de la réalité (par exemple 95 % des CI en moins de 2 min) et un **taux de succès de la CI hors échecs voulus**. Les 5 % d'échecs incluent les PR cassées volontairement pour les exercices |

#### Étape 6 · Analyse de cause d'un échec réel

**Échec choisi** : le job **Secrets (gitleaks)** en échec sur la PR #18 (Jour 3), alors que le hook pre-commit gitleaks était passé en local sur les mêmes commits.

**1. Symptôme**
- **Où** : workflow **Security**, job **Secrets (gitleaks)**, étape `gitleaks/gitleaks-action`, run `46882901549` (PR #18).
- **Message** : `leaks found: 2`, règle `aws-access-token`, `RAPPORT.md` lignes 303 et 306, puis « Leaks detected ».
- **Le paradoxe** : sur **le même fichier**, gitleaks sur le poste (8.30.1) répond `no leaks found`.

![Symptôme : 2 fuites en CI (gitleaks 8.24.3), 0 sur le poste (8.30.1)](docs/4-etape6-symptome-gitleaks.png)

**2. Composant défaillant** : la **configuration de l'outil**. La version de gitleaks n'était pas fixée en CI : l'action installait la **8.24.3**, tandis que le poste et le hook utilisaient la **8.30.1**. Ni le code, ni l'infrastructure ne sont en cause.

**3. Cinq pourquoi**
1. *Pourquoi le job a-t-il échoué ?* Parce que gitleaks a détecté un identifiant de clé AWS (`AKIAZ7…0001`) dans `RAPPORT.md`.
2. *Pourquoi y avait-il un identifiant de clé dans le rapport ?* Parce que l'analyse de l'étape 1 du Jour 3 le citait **en entier** pour l'expliquer : c'était une fuite involontaire dans la documentation.
3. *Pourquoi le hook pre-commit ne l'a-t-il pas bloqué avant le push ?* Parce que le hook utilisait gitleaks **8.30.1**, dont la règle `aws-access-token` est plus stricte (`[A-Z2-7]{16}`) et ne reconnaît pas cette chaîne, alors que la **8.24.3** de la CI la reconnaît.
4. *Pourquoi les deux versions étaient-elles différentes ?* Parce que `gitleaks-action` installe **par défaut sa propre version** de gitleaks, et que la version n'était **fixée nulle part** dans le workflow, contrairement au hook (`rev: v8.30.1`).
5. *Pourquoi personne ne l'a-t-il vu ?* **Cause principale** : **aucune règle n'exigeait la même version d'un outil de contrôle sur le poste et en CI**. Les épinglages par SHA (Jour 3) portaient sur les *actions*, pas sur la *version de l'outil* qu'elles installent.

**4. Correction et contrôle ajouté**
- **Correction** (Jour 3, PR #18) : `GITLEAKS_VERSION: "8.30.1"` fixé dans le workflow, identifiant masqué dans le rapport (`AKIAZ7…0001`), empreintes de l'identifiant révoqué ajoutées à `.gitleaksignore`.
- **Contrôle ajouté** (Jour 4, PR #42) : le job `Secrets (gitleaks)`, qui est un **check obligatoire**, commence maintenant par une étape qui **échoue** si `.pre-commit-config.yaml` n'utilise pas exactement `GITLEAKS_VERSION`. Si Dependabot ou un développeur met à jour l'une sans l'autre, la PR est bloquée **avant** qu'un écart de résultats puisse réapparaître. Contrôle vérifié en local : versions alignées, OK ; version 8.24.3, désalignement détecté.
- **Leçon générale** : un outil de contrôle doit donner **le même verdict partout**. On fixe la version de l'outil, pas seulement celle de l'action qui l'installe.

