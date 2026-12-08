# Politique de sécurité NexaNotes

Cette politique décide ce qui bloque la fusion et ce qui reste en suivi. Elle est appliquée par les jobs du pipeline : `sast`, `secrets`, `sca`, `image-scan` et `iac`.

## 1. Ce qui bloque

Une pull request ne peut pas être fusionnée si l'un de ces points est présent :

| Contrôle | Job | Condition de blocage |
|---|---|---|
| Analyse statique du code | `sast` | Tout finding de gravité `ERROR` (règles `p/python` et `rules/`) |
| Secrets dans l'historique | `secrets` | Tout secret détecté par Gitleaks, non déclaré dans `.gitleaksignore` |
| Dépendances Python | `sca` | Toute CVE `HIGH` ou `CRITICAL` qui a un correctif disponible (`ignore-unfixed: true`) |
| Image Docker | `image-scan` | Toute CVE `HIGH` ou `CRITICAL` corrigeable, toute mauvaise configuration ou tout secret trouvé dans l'image |
| Infrastructure et Kubernetes | `iac` | Tout contrôle Checkov en échec qui n'est pas listé dans `.checkov.yaml` |

Les jobs `sast`, `secrets`, `sca`, `image-scan` et `iac` sont des checks obligatoires sur `main`.

## 2. Délais de correction

Les délais courent à partir de la date de détection.

| Gravité | Délai de correction |
|---|---|
| CRITICAL | 7 jours |
| HIGH | 30 jours |
| MEDIUM | 90 jours (backlog) |
| LOW | Traitée au fil de l'eau |

Une CVE sans correctif disponible n'est pas bloquante. Elle est suivie dans le backlog, et le risque est réévalué chaque mois.

## 3. Exceptions

Une exception est acceptée seulement si la correction est impossible à court terme. Elle est écrite dans le fichier concerné et contient toujours :

- l'identifiant (CVE ou contrôle) ;
- la justification technique ;
- le responsable nommé ;
- le ticket de suivi ;
- la date d'expiration, notée `exp: AAAA-MM-JJ`.

Format dans `.trivyignore` :

```
# CVE-XXXX-YYYY : justification ; responsable : NOM ; ticket : TKT-000 ; exp: 2027-01-31
CVE-XXXX-YYYY
```

Format dans `.checkov.yaml` : une ligne par contrôle, commentée de la même manière.

Validation : chaque exception est revue par un membre de l'équipe sécurité avant la fusion. Elle expire au plus tard 90 jours après sa création. Une exception sur une CVE `CRITICAL` n'est acceptée que si un plan de correction avec une date est joint.

## 4. Ce qui est interdit

- Déposer un secret, une clé ou un mot de passe dans le dépôt, même dans l'historique (utiliser une variable d'environnement).
- Désactiver ou contourner un job pour faire passer une fusion.
- Pousser directement sur `main` (la règle de protection le refuse).
- Utiliser le tag `latest` pour une image déployée.
- Faire tourner un conteneur en root.
- Rendre public le bucket d'exports ou une ACL publique sur un bucket de données.
- Ajouter une exception sans responsable, sans ticket ou sans date d'expiration.

## 5. Cohérence avec les jobs

- `sca` : `scan-type: fs`, `severity: CRITICAL,HIGH`, `ignore-unfixed: true`, `exit-code: "1"`.
- `image-scan` : même action, `scanners: vuln,misconfig,secret`, sur l'image construite par `build-test`.
- `sast` : `--severity ERROR --error`.
- `secrets` : Gitleaks sur tout l'historique (`fetch-depth: 0`).
- `iac` : `checkov -d infra/ -d k8s/` avec `.checkov.yaml`.
