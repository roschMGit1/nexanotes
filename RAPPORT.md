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

PR [#9](https://github.com/roschMGit1/nexanotes/pull/9) (branche `feat/tp3-securite`). Run de référence : https://github.com/roschMGit1/nexanotes/actions/runs/48039024145

### TP 3 · Dépendances, image et politique

**Nombre de CVE HIGH/CRITICAL corrigeables, avant / après**

| Cible | Avant | Après | Détail |
|---|---|---|---|
| Dépendances (`trivy fs`) | 6 (1 CRITICAL, 5 HIGH) | 0 | [avant](docs/tp3/trivy-fs-avant.txt) / [après](docs/tp3/trivy-fs-apres.txt) |
| Image Docker (`trivy image`) | 140 (3 CRITICAL, 137 HIGH) | 0 | [avant](docs/tp3/trivy-image-avant.txt) / [après](docs/tp3/trivy-image-apres.txt) |

Avant : pyyaml 5.3.1, flask 2.2.2, werkzeug 2.2.2, gunicorn 20.0.4 ; dans l'image, en plus, `linux-libc-dev`, `openssl`, `urllib3` 1.26.20 et `libzstd1` de l'image de base.


**Détail des CVE des dépendances (`trivy fs`, avant)** :

| Gravité | Bibliothèque | Version installée | Version corrigée | CVE |
|---|---|---|---|---|
| CRITICAL | pyyaml | 5.3.1 | 5.4 | CVE-2020-14343 |
| HIGH | flask | 2.2.2 | 2.3.2, 2.2.5 | CVE-2023-30861 |
| HIGH | gunicorn | 20.0.4 | 22.0.0 | CVE-2024-1135 |
| HIGH | gunicorn | 20.0.4 | 22.0.0 | CVE-2024-6827 |
| HIGH | werkzeug | 2.2.2 | 2.2.3 | CVE-2023-25577 |
| HIGH | werkzeug | 2.2.2 | 3.0.3 | CVE-2024-34069 |

**Détail de l'image (`trivy image`, avant)** : 140 CVE. Le détail complet est dans [trivy-image-avant.txt](docs/tp3/trivy-image-avant.txt). Résumé par bibliothèque :

| Bibliothèque | Nombre | Gravités | Version installée | Version corrigée (exemple) |
|---|---|---|---|---|
| linux-libc-dev | 128 | CRITICAL 2, HIGH 126 | 6.12.118-1 | 6.12.121-1 |
| urllib3 | 6 | HIGH 6 | 1.26.20 | 2.8.0 |
| Werkzeug | 2 | HIGH 2 | 2.2.2 | 3.0.3 |
| gunicorn | 2 | HIGH 2 | 20.0.4 | 22.0.0 |
| Flask | 1 | HIGH 1 | 2.2.2 | 2.3.2, 2.2.5 |
| PyYAML | 1 | CRITICAL 1 | 5.3.1 | 5.4 |

**Lecture** : les CVE `linux-libc-dev` et une partie de `openssl` viennent de l'image de base Debian, pas de nos dépendances Python. C'est pourquoi la mise à jour des paquets système dans le Dockerfile a été nécessaire.

**Versions montées** (`requirements.txt`) : flask 3.0.3, werkzeug 3.0.6, pyyaml 6.0.2, requests 2.32.3, urllib3 2.8.0, gunicorn 22.0.0. Werkzeug 3 impose Flask 3, comme indiqué dans le sujet. `pytest` : 8 passed.

**Dockerfile durci** : image `python:3.12-slim`, build multi-étapes (dépendances installées dans `/install`), mise à jour des paquets système, utilisateur `appuser` UID 10001, base SQLite dans `/data`. `.dockerignore` exclut `.git`, `.venv`, `tests/`, `*.db`, `.env`, `infra/`, `k8s/` et d'autres fichiers inutiles à l'exécution. Vérifié : `id` renvoie `uid=10001`, et `/health` répond `{"status":"ok"}`.

**Exceptions** : `.trivyignore` ne contient aucune exception active. Le modèle de l'exception datée pour CVE-2024-34069 (justification, responsable, ticket, `exp:`) est écrit en commentaire, puisque la migration vers Flask 3 / Werkzeug 3.0.6 a été faite.

**Jobs** : `sca` (Trivy fs, `CRITICAL,HIGH`, `ignore-unfixed`, `exit-code: 1`) et `image-scan` (needs `build-test`, scanners `vuln,misconfig,secret`) sont verts sur la PR #9.

**Politique** : [SECURITY-POLICY.md](SECURITY-POLICY.md). Note : le modèle `SECURITY-POLICY_modele.md` n'était pas disponible, la politique a été rédigée à partir des quatre points du sujet.

**Question épinglage** : l'action Trivy est épinglée par SHA (`57a97c7e…`, v0.35.0) pour qu'une modification du tag ne puisse pas changer le code exécuté dans la CI sans être vue dans le dépôt.

### TP 4 · Scans IaC bloquants

**Contrôles Checkov en échec, avant / après**

| Dossier | Avant | Après (avec `.checkov.yaml`) | Détail |
|---|---|---|---|
| `infra/` | 12 (9 réussis) | 0 (39 réussis) | [avant](docs/tp3/checkov-avant.txt) / [après](docs/tp3/checkov-apres.txt) |
| `k8s/` | 19 (71 réussis) | 0 (89 réussis) | même fichiers |

**Terraform** : groupe de sécurité avec SSH limité à `var.admin_cidr`, description sur chaque règle, sortie limitée à HTTPS. Bucket `exports` : ACL `public-read` supprimée, blocage de l'accès public, chiffrement KMS (clé avec rotation et politique), versioning, cycle de vie avec abort multipart, journalisation vers le bucket `logs`. Le bucket de logs est lui aussi chiffré, versionné et soumis à un cycle de vie.

**Kubernetes** : profil restricted (`privileged: false`, `allowPrivilegeEscalation: false`, `runAsNonRoot`, UID 10001, `readOnlyRootFilesystem`, `capabilities.drop: [ALL]`, seccomp `RuntimeDefault`), requests et limits, sondes readiness et liveness sur `/health`, image versionnée `nexanotes:1.0.0`, `automountServiceAccountToken: false`. NetworkPolicy dans [k8s/networkpolicy.yaml](k8s/networkpolicy.yaml) : entrée sur le port 5000 seulement, sortie DNS seulement.

**Contrôles écartés** ([.checkov.yaml](.checkov.yaml)) :
- `CKV_AWS_144` : réplication inter-régions, le bucket d'exports est régénérable (TKT-TP4-001).
- `CKV2_AWS_62` : notifications d'événements, aucun consommateur défini (TKT-TP4-002).
- `CKV2_AWS_5` : groupe de sécurité non attaché, l'instance est hors de cet extrait (TKT-TP4-003).
- `CKV_K8S_43` : image sans digest, le digest est ajouté à la publication (TKT-TP4-004).

Les tickets sont des références fictives pour l'exercice.

**Job `iac`** : Checkov sur `infra/` et `k8s/` avec `.checkov.yaml`. Vert sur la PR #9.

**Checks obligatoires** : `sca`, `image-scan` et `iac` ont été ajoutés aux checks requis de `protect-main`, à côté de `build-test (3.11)`, `build-test (3.12)`, `sast` et `secrets`.
- Capture de la PR #9 avec les checks verts : ![Checks de la PR 9](docs/tp3/pr9-checks-verts.jpg)
- Capture du ruleset avec les sept checks requis : ![Checks obligatoires](docs/tp3/ruleset-checks-obligatoires.jpg)

Note : Chrome affiche certains noms traduits (« scan d'image » pour `image-scan`, « test de compilation » pour `build-test`). L'API GitHub confirme les noms réels.

**Bonus** : non fait.

## Jour 3 · DAST, SBOM et pipeline complet

PR [#12](https://github.com/roschMGit1/nexanotes/pull/12) (branche `feat/dast`, fusionnée). Run CI vert : https://github.com/roschMGit1/nexanotes/actions/runs/48294681744

### TP 5 · Scan DAST de NexaNotes

**Alertes ZAP avant / après** (`zap-baseline.py -I`, cible : NexaNotes démarré dans un conteneur) :

| Alerte | Avant | Après | Rapport |
|---|---|---|---|
| 10038 Content Security Policy absente | 3 | 0 | [avant](docs/tp5-tp6/zap-report-avant.html) / [après](docs/tp5-tp6/zap-report-apres.html) |
| 10063 Permissions-Policy absente | 3 | 0 | idem |
| 10049 Contenu mis en cache | 1 | 3 (informative, voulue : `Cache-Control: no-store`) | idem |
| 10055 CSP : directive sans repli | 0 | 0 (corrigée avec `form-action 'none'`) | idem |

**Correction** : les alertes portent sur les en-têtes de réponse (CSP, Permissions-Policy, anti-clickjacking, cache). La correction est dans `create_app` : un `@app.after_request` pose les en-têtes sur toutes les réponses. Un test pytest les vérifie (`test_en_tetes_securite_presents`). Résultat : `9 passed`.

**Étape 4 (mode bloquant `rules.tsv`)** : `rules.tsv` est copié à la racine du dépôt, et le job `dast` lance `zap-baseline.py ... -c rules.tsv`.
- Preuve de l'échec sur l'application **sans** en-têtes (image construite avant la PR #12) : `FAIL-NEW: 1`, règle **10038 (CSP absente)** en FAIL, sortie 1.
- Les règles 10020 (clickjacking) et 10021 (X-Content-Type-Options) du fichier sont en FAIL dans `rules.tsv`, mais ZAP ne les a pas remontées sur cette application. Le job échoue donc à cause de 10038 seulement. Je ne l'ai pas inventé.
- Rapport d'échec local : [zap-bloquant-avant.log](docs/tp5-tp6/zap-bloquant-avant.log)

**Étape 5 (correction)** : en-têtes ajoutés dans `create_app`, le job `dast` repasse au vert avec `FAIL-NEW: 0`.

**Deux ajustements au job `dast`, faits après la première exécution :**
- **Route racine `/`** : le spider ZAP recevait 404 sur `http://localhost:5000` (l'application n'avait pas de route `/`), ce qui faisait échouer le job sans qu'aucune règle soit en FAIL. J'ai ajouté `GET /` qui répond 200 (`{"service": "nexanotes", "status": "ok"}`), avec un test (`test_racine_repond`). PR [#16](https://github.com/roschMGit1/nexanotes/pull/16).
- **Option `-I`** : `zap-baseline` renvoyait 2 à cause des avertissements (10049, 90004), même sans règle FAIL. Le sujet précise que `-I` empêche l'échec sur les avertissements. Le job lance donc `zap-baseline.py ... -c rules.tsv -I` : seules les règles FAIL de `rules.tsv` bloquent (exit 1).

Une erreur de procédure est à signaler : la PR #15 a été fusionnée alors que `dast` était en échec, parce que la commande de fusion ne vérifiait pas le résultat des checks. Le correctif est sur `main` (PR #16), et le run `main` est vert, `dast` compris.

**Scan d'API (bonus)** : non fait.

### TP 6 · SBOM de NexaNotes

**Étape 2 · Explorer** (`sbom.cdx.json`, [fichier](docs/tp5-tp6/sbom.cdx.json)) :
- Composants au total (`jq '.components | length'`) : **2 871** (2 738 fichiers, 117 bibliothèques, 15 applications, 1 système d'exploitation).
- Paquets Python : **30**.
- Paquets Python absents de `requirements.txt` : **24**. Parmi eux, 4 sont des outils ou fixtures de l'image (`pip`, `setuptools`, `wheel`, `my-test-package`), et 20 sont des dépendances transitives (par exemple `click`, `jinja2`, `markupsafe`, `itsdangerous`, `packaging`, `certifi`, `idna`, `charset-normalizer`, `blinker`, `platformdirs`).
- **Le composant qui surprend** : `my-test-package 1.0`. Il ne figure dans aucun fichier du projet. Syft le trouve dans `/usr/local/lib/python3.12/site-packages/pkg_resources/tests/data/`, c'est-à-dire un fichier de test livré avec `setuptools`. Ma propre étape de build (`setuptools<81`, nécessaire pour `pkg_resources` avec gunicorn 20.x) le fait entrer dans l'image finale. Action corrective possible : retirer ce dossier de test dans le Dockerfile, ou monter gunicorn pour ne plus avoir besoin de `pkg_resources`.

**Étape 3 · Analyser (Grype) et comparaison avec Trivy** :
- Grype sans filtre (`--fail-on high`) : **61 CVE HIGH/CRITICAL**, dont **57 sans correctif** (« won't fix », principalement des paquets Debian) et **4 corrigeables** dans `libc6` / `libc-bin` (version corrigée `2.41-12+deb13u6`). Rapport : [grype-sbom-avant.txt](docs/tp5-tp6/grype-sbom-avant.txt).
- Trivy sur la même image (`trivy image`, `ignore-unfixed`) : **0 HIGH/CRITICAL corrigeable**.
- L'écart vient de deux choses : Grype compte aussi les CVE sans correctif (que Trivy filtre avec `ignore-unfixed`), et les bases de vulnérabilités des deux outils ne sont pas à la même date. Les deux CVE libc6 sont dans la base Grype, mais pas encore dans le dépôt Debian de l'image de base.

**Décision** : le job `sbom` utilise `--only-fixed --fail-on high`, pour bloquer uniquement sur les CVE corrigeables, comme le prévoit [SECURITY-POLICY.md](SECURITY-POLICY.md). Les deux CVE libc6 restantes (`CVE-2026-84243` et `CVE-2026-136270`) sont dans [.grype.yaml](.grype.yaml) avec une exception datée (ticket TKT-TP6-001, expiration 2027-01-31). Résultat : [grype-sbom-only-fixed.txt](docs/tp5-tp6/grype-sbom-only-fixed.txt).

**Étape 4 · Intégrer au pipeline** : jobs `sbom` (build de l'image, export, Syft, Grype, artefact `sbom`) et `dast` (ZAP, artefact `zap-report`). Vert sur la PR #12.

**Étape 5 · Épingler les actions** : toutes les actions de `ci.yml` sont épinglées par SHA complet, avec la version en commentaire. `actions/upload-artifact` est épinglé sur `cf430e030ddbb5b0abf93d22962f4752f3646cd9` (# v7).

### TP 7 · Assembler le pipeline complet

**Étape 1 · Vagues** (`.github/workflows/ci.yml`, PR [#18](https://github.com/roschMGit1/nexanotes/pull/18)) :
- **Vague 1** (en parallèle, dès la PR) : `build-test` (3.11 et 3.12), `sast`, `secrets`, `sca`, `iac`.
- **Vague 2** (`needs` : toute la vague 1) : `image-scan` et `sbom`.
- **Vague 3** : `dast` (`needs: [image-scan, sbom]`).
- **Publication GHCR** : job `publish`, seulement sur `push` vers `main`, après la vague 3 (`needs: [dast, image-scan, sbom]`). Le droit `packages: write` est accordé à ce seul job. Run de la publication sur `main` : https://github.com/roschMGit1/nexanotes/actions/runs/48312375160 (job `publish (GHCR)` en succès).

**Étape 2 · Quality gates** : aucun `continue-on-error` dans le workflow. Les jobs de sécurité sont tous bloquants. La « matrice des quality gates » du support n'était pas disponible : j'ai appliqué la règle du sujet (pas de `continue-on-error` sur un job de sécurité) et la logique des vagues.

**Étape 3 · Branche piège** (PR [#19](https://github.com/roschMGit1/nexanotes/pull/19), fermée sans fusion) : le script fourni injecte une faille par famille. Résultats du run : https://github.com/roschMGit1/nexanotes/actions/runs/48312392382

| Famille | Faille injectée | Job qui l'arrête | Constat |
|---|---|---|---|
| SAST | Injection SQL dans `app/routes.py` (`/notes/by-title`) | `sast` (échec, 2 findings bloquants) | Détecté |
| Secrets | Clé `PAPERVAULT_API_KEY` en clair dans `app/partner.py` | `secrets` (échec) avant l'exclusion ci-dessous | Détecté, puis masqué par l'exclusion (voir plus bas) |
| SCA | `pyyaml==5.3.1` (CVE-2020-14343, CRITICAL) | `sca` (échec) | Détecté |
| Image | `USER` supprimé du Dockerfile (DS-0002, root) | `image-scan` (échec, `DS-0002` HIGH) | Détecté, mais seulement après le correctif ci-dessous |
| IaC Terraform | SSH ouvert à `0.0.0.0/0` dans `infra/debug.tf` | `iac` (échec, `CKV_AWS_24`) | Détecté |
| IaC Kubernetes | Pod `privileged` dans `k8s/debug-pod.yaml` | `iac` (échec, `CKV_K8S_31`, `CKV_K8S_38` relevés) | Détecté |

**Deux failles dans mon pipeline, corrigées** :
1. **Le scan d'image ne tournait pas.** Avec `needs`, `image-scan` et `sbom` étaient *sautés* quand un job de la vague 1 échouait. Un job sauté ne montre aucun résultat, donc la faille `DS-0002` n'apparaissait pas. Correction : `if: always()` sur `image-scan` et `sbom` (PR [#20](https://github.com/roschMGit1/nexanotes/pull/20)). Après correction, `DS-0002` est remontée. Vérification locale : `trivy config` et `trivy image --scanners misconfig` la détectent aussi.
2. **Gitleaks scanne toutes les branches** (`git log --all`). Le faux secret de la branche piège faisait donc échouer `secrets` sur toutes les PR, dont la PR #20. J'ai ajouté une exclusion pour l'empreinte de ce commit dans `.gitleaksignore`. **Effet de bord à signaler** : sur la branche piège, `secrets` passe désormais, alors qu'il devrait échouer. Solution plus propre : supprimer la branche `piege` distante une fois le relevé fait, ce qui rendrait l'exclusion inutile.

**Étape 4 · Documenter** : ce rapport. La PR piège a été fermée sans fusion.

### Non faits dans ce TP

- Branche piège et mini-audit (TP 7 et audit de l'équipe Corp Apps) : hors de cette demande.
- Bonus : scan d'API ZAP, `trivy config`, chart Helm.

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

