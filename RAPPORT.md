# RAPPORT DevSecOps · NexaNotes

Nom(s) : Michel Kouakou
Dépôt GitHub : https://github.com/roschMGit1/nexanotes

## Jour 1 · Pipeline CI, SAST et secrets
- Lien de la première exécution verte : https://github.com/roschMGit1/nexanotes/actions/runs/47817175974 (job build-test, PR [#1](https://github.com/roschMGit1/nexanotes/pull/1))
- Tests en local (`pytest -q`, Python 3.12 dans Docker) : `6 passed`
- Durée du job build-test : 55 s
- Preuve de l'échec volontaire (étape 4) : run [47817412833](https://github.com/roschMGit1/nexanotes/actions/runs/47817412833), échec sur tests/test_notes.py:25 (`test_search`, `['Courses', 'Cours DevSecOps'] == ['FAUX', 'Cours DevSecOps']`), puis assertion rétablie par revert (ec955d8)
- Protection de main : ruleset « protect-main » (id 28931191) : PR obligatoire, status check build-test requis, non-fast-forward bloqué. Capture :

![Ruleset protect-main](docs/protect-main-ruleset.jpg)

Règles visibles : « Exiger une demande de fusion avant la fusion », « Exiger que les contrôles d'état réussissent », « Les forces de blocage poussent » (non-fast-forward bloqué)
- Preuve du refus de push direct : `remote rejected main -> main (push declined due to repository rule violations)`
- Findings Semgrep (règle, fichier:ligne, décision, justification) : voir « TP 2 » ci-dessous
- Findings Gitleaks (règle, fichier, décision, justification) : voir « TP 2 » ci-dessous

## Jour 2 · Dépendances, image et IaC
- Nombre de CVE HIGH/CRITICAL avant / après (trivy fs, trivy image) :
- Exceptions déclarées (.trivyignore) et justification :
- Contrôles Checkov en échec avant / après, suppressions justifiées :

## Jour 3 · DAST, SBOM et pipeline complet
- Alertes ZAP avant / après :
- SBOM : nombre de composants, dont transitifs ; composant le plus surprenant :
- Branche piège : quel job a arrêté chaque faille ?
- Mini-audit : non-conformités trouvées et corrections proposées :

## TP 2 · SAST, secrets et quality gate bloquant

PR [#4](https://github.com/roschMGit1/nexanotes/pull/4) (branche `feat/securite`). Guide pas à pas : [docs/GUIDE.md](https://github.com/roschMGit1/nexanotes/blob/main/docs/GUIDE.md).

### Étapes 1 à 3 · Premier passage : les deux jobs échouent (voulu)

- Run en échec (sast et secrets rouges, build-test vert) : https://github.com/roschMGit1/nexanotes/actions/runs/47823999917
- Capture : ![Échecs sast et secrets](docs/tp2-echec-sast-secrets.jpg)

**Findings Semgrep** (4 findings, bloquants, job `sast`) :

| Règle | Fichier:ligne | Gravité | Décision | Justification |
|---|---|---|---|---|
| `sqli-string-concat` (rules/sqli.yml) | app/routes.py:52 | ERROR | Corriger | Concaténation du paramètre `q` dans la requête de recherche : injection SQL. Remplacée par une requête paramétrée (`LIKE ?`). |
| `tainted-sql-string` (p/python) | app/routes.py:53 | ERROR | Corriger | Même faille, détectée par la règle communautaire. Même correction. |
| `unsafe-yaml-load` (rules/yaml-load.yml) | app/routes.py:61 | ERROR | Corriger | `yaml.load` avec `yaml.Loader` : instanciation d'objets Python arbitraires. Remplacé par `yaml.safe_load`, erreur 400 si YAML invalide. |
| `avoid-pyyaml-load` (p/python) | app/routes.py:61 | ERROR | Corriger | Même faille que ci-dessus. |

**Findings Gitleaks** (1 finding, job `secrets`) :

| Règle | Fichier:ligne | Commit | Gravité | Décision | Justification |
|---|---|---|---|---|---|
| `generic-api-key` | app/config.py:8 | a7f4a62 (import initial) | Élevée (clé de partenaire) | Corriger + révoquer + exception justifiée pour l'historique | La clé est lue désormais depuis `PAPERVAULT_API_KEY`. Elle est considérée comme réelle et révoquée chez le fournisseur (étape simulée). Elle reste dans l'historique : empreinte déclarée dans `.gitleaksignore` avec commentaire. |

### Étape 2 · Questions

- **Règles maison (`rules/`)** : `sqli.yml` cherche un `execute(...)` dont la requête est construite par concaténation ou f-string (injection SQL). `yaml-load.yml` cherche un `yaml.load(...)` sans Loader sûr (désérialisation arbitraire).
- **Pourquoi `fetch-depth: 0`** : par défaut, `checkout` ne récupère que le dernier commit. Sans l'historique complet, Gitleaks ne voit pas un secret ajouté puis supprimé dans un commit précédent.
- **Pourquoi `--redact`** : il masque la valeur du secret dans les logs CI. Sans lui, la clé serait affichée en clair dans un journal lisible par tous les membres du dépôt.

### Étape 4 · Corrections

- Recherche : requête paramétrée `title LIKE ?` avec `(f"%{q}%",)`.
- Import YAML : `yaml.safe_load` et `abort(400)` si le YAML est invalide.
- Tests ajoutés : `test_search_resiste_a_l_injection_sql` (la charge `x' OR '1'='1` renvoie `[]`) et `test_import_yaml_invalide_renvoie_400`. Résultat local (Python 3.12 dans Docker) : 8 passed.

### Étape 5 · Traitement du secret

1. Révocation : clé `PAPERVAULT_API_KEY` révoquée chez le fournisseur (étape simulée).
2. Le code lit la clé depuis `os.environ` (`app/config.py`).
3. `.gitleaksignore` contient l'empreinte `a7f4a62e535d4e800d3b2dabd799c07a55c9ec98:app/config.py:generic-api-key:8`, avec un commentaire.

### Étape 3 bis · Pipeline vert

- Run vert (build-test, sast, secrets réussis, 35 s) : https://github.com/roschMGit1/nexanotes/actions/runs/47825336521
- Capture : ![Pipeline vert](docs/tp2-pipeline-vert.jpg)

### Étape 6 · Checks obligatoires sur main

- Ruleset `protect-main` : `build-test`, `sast` et `secrets` sont requis avant fusion.
- Capture : ![Status checks obligatoires](docs/tp2-status-checks-main.jpg)
- Note : Chrome affiche le check `build-test` traduit en « test de compilation » (traduction automatique du navigateur). L'API GitHub confirme le nom réel `build-test`.

## Bonus TP 1 · Matrice et actions épinglées

PR [#6](https://github.com/roschMGit1/nexanotes/pull/6).

- **Matrice Python** : `strategy.matrix.python-version: ["3.11", "3.12"]`. Les checks sont `build-test (3.11)` et `build-test (3.12)`. Run : https://github.com/roschMGit1/nexanotes/actions/runs/47846479242
- **Ruleset mis à jour** : les checks obligatoires de `protect-main` sont désormais `build-test (3.11)`, `build-test (3.12)`, `sast` et `secrets`. Sans cette mise à jour, la PR était bloquée car le nom `build-test` n'existait plus.
- **Actions épinglées sur le SHA complet**, version en commentaire :
  - `actions/checkout` : `3d3c42e5aac5ba805825da76410c181273ba90b1` (# v7)
  - `actions/setup-python` : `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (# v7)
  - `github/codeql-action/upload-sarif` : `915412ff23e8b7659517e607487dbeae018f2934` (# v4)
  - Les SHA ont été récupérés avec `git ls-remote --tags`.

## Liens récapitulatifs

- Dépôt : https://github.com/roschMGit1/nexanotes
- Guide pas à pas : https://github.com/roschMGit1/nexanotes/blob/main/docs/GUIDE.md
- PR #1, workflow CI (TP 1) : https://github.com/roschMGit1/nexanotes/pull/1
- PR #2, rapport TP 1 : https://github.com/roschMGit1/nexanotes/pull/2
- PR #3, capture protect-main : https://github.com/roschMGit1/nexanotes/pull/3
- PR #4, jobs sast et secrets (TP 2) : https://github.com/roschMGit1/nexanotes/pull/4
- PR #5, guide : https://github.com/roschMGit1/nexanotes/pull/5
- PR #6, bonus matrice et actions épinglées : https://github.com/roschMGit1/nexanotes/pull/6
- PR #7, bonus dans le rapport : https://github.com/roschMGit1/nexanotes/pull/7
- Runs CI : [vert TP 1](https://github.com/roschMGit1/nexanotes/actions/runs/47817175974), [échec volontaire TP 1](https://github.com/roschMGit1/nexanotes/actions/runs/47817412833), [échec TP 2](https://github.com/roschMGit1/nexanotes/actions/runs/47823999917), [vert TP 2](https://github.com/roschMGit1/nexanotes/actions/runs/47825336521), [bonus matrice](https://github.com/roschMGit1/nexanotes/actions/runs/47846479242)

