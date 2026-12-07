# RAPPORT DevSecOps · NexaNotes

Nom(s) : Michel Kouakou
Dépôt GitHub : https://github.com/roschMGit1/nexanotes

## Jour 1 · Pipeline CI, SAST et secrets
- Lien de la première exécution verte : https://github.com/roschMGit1/nexanotes/actions/runs/47817175974 (job build-test, durée 55 s, PR #1)
- Durée du job build-test : 55 s
- Preuve de l'échec volontaire (étape 4) : run 47817412833, échec sur tests/test_notes.py:25 (`test_search`, `['Courses', 'Cours DevSecOps'] == ['FAUX', 'Cours DevSecOps']`), puis assertion rétablie par revert (ec955d8)
- Protection de main : ruleset « protect-main » (id 28931191) : PR obligatoire, status check build-test requis, non-fast-forward bloqué. Capture :

![Ruleset protect-main](docs/protect-main-ruleset.jpg)

Règles visibles : « Exiger une demande de fusion avant la fusion », « Exiger que les contrôles d'état réussissent », « Les forces de blocage poussent » (non-fast-forward bloqué)
- Preuve du refus de push direct : `remote rejected main -> main (push declined due to repository rule violations)`
- Capture de la protection de branche :
- Findings Semgrep (règle, fichier:ligne, décision, justification) :
- Findings Gitleaks (règle, fichier, décision, justification) :

## Jour 2 · Dépendances, image et IaC
- Nombre de CVE HIGH/CRITICAL avant / après (trivy fs, trivy image) :
- Exceptions déclarées (.trivyignore) et justification :
- Contrôles Checkov en échec avant / après, suppressions justifiées :

## Jour 3 · DAST, SBOM et pipeline complet
- Alertes ZAP avant / après :
- SBOM : nombre de composants, dont transitifs ; composant le plus surprenant :
- Branche piège : quel job a arrêté chaque faille ?
- Mini-audit : non-conformités trouvées et corrections proposées :
