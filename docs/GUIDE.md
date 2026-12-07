# Guide pas à pas · TP DevSecOps NexaNotes (TP 1 et TP 2)

Ce guide décrit ce qu'on a fait, dans l'ordre, et comment le refaire ou le montrer. Les menus GitHub sont en français.

## Avant de commencer

1. Vérifier les outils dans le terminal :

```bash
git --version
docker run hello-world
```

2. Connecter GitHub au terminal avec le bon compte :

```bash
gh auth login --hostname github.com --git-protocol https --web
```

Choisir le compte **roschMGit1**, puis terminer dans le navigateur. Vérifier avec `gh api user -q .login` : la réponse doit être `roschMGit1`.

3. Dans le navigateur, se connecter aussi à **roschMGit1**. Sans cela, les logs des jobs ne s'affichent pas.

## TP 1 · Premier pipeline CI

### Étape 1 · Importer le code

1. Sur GitHub, cliquer sur **+** en haut à droite > **Nouveau dépôt**. Nom : `nexanotes`, sans README, sans .gitignore, sans licence. (Ici il existait déjà et était vide.)
2. Dans le terminal :

```bash
mkdir nexanotes && cd nexanotes
unzip ~/Downloads/NexaNotes_code_depart.zip
git init -b main
git add .
git commit -m "chore: import du code de départ NexaNotes"
git remote add origin https://github.com/roschMGit1/nexanotes.git
git push -u origin main
```

3. Vérifier en local : créer un environnement Python 3.12, installer `requirements-dev.txt`, lancer `pytest -q`. Résultat attendu : `6 passed`. Sans Python 3.12, voir la section « Astuce » en bas.

### Étape 2 · Écrire le workflow CI

1. Créer `.github/workflows/ci.yml`. Il se déclenche sur un push vers `main` et sur une pull request, met `permissions: contents: read`, et contient un job `build-test` : checkout, Python 3.12 avec cache pip, installation, `pytest -q`, puis `docker build -t nexanotes:${{ github.sha }} .`
2. Pousser sur une branche :

```bash
git switch -c feat/ci
git add .github/workflows/ci.yml
git commit -m "ci: pipeline build et tests"
git push -u origin feat/ci
```

### Étape 3 · Pull request

1. Sur GitHub, onglet **Pull requests** > **Nouvelle pull request** > base `main`, compare `feat/ci` > **Créer la pull request**.
2. Onglet **Actions** : le run apparaît. Attendre le vert, puis cliquer dessus : le job `build-test` doit être coché.
3. Noter la durée du job dans `RAPPORT.md`.

### Étape 4 · Provoquer un échec

1. Sur `feat/ci`, rendre une assertion fausse dans `tests/test_notes.py` (par exemple remplacer `"Courses"` par `"FAUX"`).
2. Commit et push. Dans **Actions**, le job est rouge.
3. Cliquer sur le job puis sur la ligne en rouge : on lit le fichier et la ligne (`tests/test_notes.py:25`).
4. Annuler la modification (revert) et pousser : le job repasse au vert.

### Étape 5 · Protéger `main`

1. Sur GitHub : **Settings** (Paramètres) > **Rules** > **Rulesets** > **New branch ruleset**.
2. Nom : `protect-main`. Statut : **Active**. Cible : la branche par défaut (`main`).
3. Cocher : **Exiger une demande de fusion avant la fusion** (PR obligatoire), **Exiger que les contrôles d'état réussissent** (ajouter `build-test`), **Les forces de blocage poussent** (pas de push forcé).
4. Enregistrer.
5. Fusionner la PR (**Merge pull request**).
6. Tester le refus : sur `main`, faire un commit vide puis `git push origin main`. Le push doit être refusé avec `push declined due to repository rule violations`. Garder cette preuve pour le RAPPORT.

## TP 2 · SAST, secrets et quality gate

### Étape 1 · Job `sast` (Semgrep)

1. Ajouter à `ci.yml` un job `sast` : `container: semgrep/semgrep`, `permissions` avec `security-events: write` (ce job seulement), puis checkout, puis `semgrep scan --config p/python --config rules/ --severity ERROR --error --sarif --output semgrep.sarif`, puis `github/codeql-action/upload-sarif` avec `if: always()`.
2. Lire les deux règles maison : `rules/sqli.yml` (injection SQL par concaténation) et `rules/yaml-load.yml` (`yaml.load` non sûr).

### Étape 2 · Job `secrets` (Gitleaks)

1. Ajouter un job `secrets` : checkout avec `fetch-depth: 0` (tout l'historique), puis `docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:v8.28.0 git /repo --redact -v`.
2. `fetch-depth: 0` permet de voir tout l'historique. `--redact` masque la valeur du secret dans les logs.

### Étape 3 · Pull request qui échoue

1. Pousser sur `feat/securite`, ouvrir la PR vers `main`.
2. Onglet **Checks** de la PR : `sast` et `secrets` sont rouges. Cliquer pour lire les findings.
3. Noter chaque finding dans le RAPPORT : règle, fichier:ligne, gravité, décision.

Findings obtenus :
- `app/routes.py` lignes 52-53 : injection SQL (règles `sqli-string-concat` et `tainted-sql-string`).
- `app/routes.py` ligne 61 : `yaml.load` non sûr (règles `unsafe-yaml-load` et `avoid-pyyaml-load`).
- `app/config.py` ligne 8 : clé `PAPERVAULT_API_KEY` (Gitleaks, règle `generic-api-key`).

### Étape 4 · Corriger le code

- Recherche : `WHERE title LIKE ?` avec `(f"%{q}%",)` à la place de la concaténation.
- Import : `yaml.safe_load`, et `abort(400)` si le YAML est invalide.
- Ajouter deux tests : une recherche `x' OR '1'='1` ne renvoie rien, et un YAML invalide renvoie 400.
- Lancer `pytest -q` : `8 passed`.

### Étape 5 · Traiter le secret

1. Considérer la clé comme réelle : la révoquer chez le fournisseur (étape simulée, à noter dans le RAPPORT).
2. Lire la clé depuis la variable d'environnement `PAPERVAULT_API_KEY`.
3. La clé reste dans l'historique : Gitleaks échoue toujours. Ajouter l'empreinte affichée par Gitleaks dans `.gitleaksignore`, avec un commentaire.

### Étape 6 · Rendre les contrôles obligatoires

1. **Settings** > **Rules** > **Rulesets** > `protect-main`.
2. Dans **Vérifications d'état requises**, ajouter `sast` et `secrets` (en plus de `build-test`).
3. Fusionner la PR une fois tout vert.

## Ce que l'on montre au prof

| Quoi | Où le trouver |
|---|---|
| Dépôt | github.com/roschMGit1/nexanotes |
| Import et CI verte | PR #1 > onglet **Checks** |
| Échec volontaire | Onglet **Actions** > run en rouge |
| Règle de protection | **Settings** > **Rules** > **Rulesets** > `protect-main` |
| Push refusé | Le terminal, message `push declined...` |
| Findings TP 2 | PR #4 > onglet **Checks** du run en échec, et RAPPORT.md |
| Checks obligatoires | Ruleset `protect-main` |

## Astuce : tests sans Python 3.12 local

```bash
docker run --rm -v "$PWD:/app" -w /app python:3.12-slim sh -c "pip install -q -r requirements-dev.txt && pytest -q"
```

Le détail, avec les liens vers les runs et les captures, est dans `RAPPORT.md`.
