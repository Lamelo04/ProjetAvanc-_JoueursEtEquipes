# Rapport de projet — Joueurs et équipes

## 1. Intitulé du sujet

**Conception et réalisation du bounded context « Joueurs et équipes » d’une application sportive avec Domain-Driven Design, microservices, Kafka et gRPC.**

## 2. Informations des étudiants

À compléter par le groupe :

| Nom et prénom | Matricule | Rôle / contribution |
|---|---|---|
| Étudiant(e) 1 | À renseigner | Modèle du domaine |
| Étudiant(e) 2 | À renseigner | API REST et cas d’utilisation |
| Étudiant(e) 3 | À renseigner | Kafka, gRPC et intégration |

**Encadrant :** à renseigner — **Groupe / section :** à renseigner.

## 3. Lien GitHub

**Dépôt :** à renseigner après création du dépôt GitHub.  
**Branche de travail :** `main` (à adapter selon votre organisation).

## 4. Présentation et périmètre

Le contexte « Joueurs et équipes » gère l’identité sportive d’un joueur, les équipes, et l’affectation d’un joueur à une équipe. Il constitue un microservice autonome, propriétaire de ses règles et de ses données. Les autres contextes (compétitions, matchs, statistiques) communiquent avec lui par gRPC pour une lecture immédiate ou par événements Kafka pour une intégration asynchrone.

**Règles métier principales :** un joueur et une équipe possèdent un identifiant unique; un joueur est affecté à zéro ou une équipe; une affectation référence des entités existantes; l’équipe conserve la liste des joueurs qui lui sont affectés.

## 5. Cas d’utilisation

1. **Créer un joueur** : saisir son nom et son poste; le système lui attribue un identifiant et publie `player.created`.
2. **Créer une équipe** : saisir son nom et son sport; le système crée l’équipe et publie `team.created`.
3. **Consulter un joueur ou une équipe** : obtenir la fiche et, pour l’équipe, la liste de ses joueurs.
4. **Affecter un joueur à une équipe** : vérifier les deux identifiants, retirer le joueur de son ancienne équipe si nécessaire, puis publier `player.assigned_to_team`.
5. **Lire depuis un autre microservice** : utiliser les méthodes gRPC `GetPlayer` et `GetTeam`.
6. **Réagir à un changement** : un consommateur Kafka d’un autre contexte peut mettre à jour sa propre projection à la réception d’un événement.

## 6. Langage ubiquitaire

| Terme | Définition dans ce contexte |
|---|---|
| Joueur | Personne enregistrée pour pratiquer un sport au sein du système. |
| Équipe | Groupe identifié de joueurs pratiquant un sport. |
| Affectation | Lien métier entre un joueur et son équipe actuelle. |
| Poste | Rôle sportif renseigné pour un joueur (ex. gardien, attaquant). |
| Identifiant | Clé unique permettant de référencer un joueur ou une équipe. |
| Événement de domaine | Fait métier déjà survenu, diffusé aux autres contextes via Kafka. |
| Bounded context | Frontière dans laquelle ces termes et règles ont un sens précis. |

## 7. Services et endpoints

### API REST (FastAPI, port 8000)

| Méthode | Endpoint | Usage |
|---|---|---|
| `POST` | `/players` | Créer un joueur (`name`, `position`). |
| `GET` | `/players/{player_id}` | Consulter un joueur. |
| `POST` | `/teams` | Créer une équipe (`name`, `sport`). |
| `GET` | `/teams/{team_id}` | Consulter une équipe et ses joueurs. |
| `PUT` | `/players/{player_id}/team` | Affecter le joueur à une équipe (`team_id`). |
| `GET` | `/docs` | Documentation interactive OpenAPI. |

### API gRPC (port 50051)

Service protobuf `sport.players_teams.v1.PlayersTeamsQuery` : `GetPlayer(GetPlayerRequest) → PlayerReply` et `GetTeam(GetTeamRequest) → TeamReply`. Les appels retournent `NOT_FOUND` si l’identifiant est inconnu.

### Événements Kafka

Topic `sports.players-teams`, encodage JSON : `player.created`, `team.created`, `player.assigned_to_team`. Chaque message contient le type d’événement et les identifiants utiles à ses consommateurs.

## 8. Architecture et choix techniques

- **FastAPI / REST** : interface simple pour les clients et démonstration des commandes métier.
- **gRPC + Protocol Buffers** : lecture inter-services typée et compacte.
- **Kafka** : diffusion asynchrone des événements métier, sans appel direct vers chaque contexte consommateur.
- **Docker Compose** : lancement local du service et du broker Kafka.
- **DDD** : modèle centré sur les agrégats `Player` et `Team`, avec orchestration des cas d’utilisation dans le bounded context.

Flux d’affectation : client → REST → contrôle des règles Joueurs/Équipes → mise à jour → événement Kafka → consommateurs externes. Une lecture inter-service peut appeler le serveur gRPC.

## 9. Lancement et limites du prototype

Exécuter `docker compose up --build`, puis ouvrir `http://localhost:8000/` pour l’interface de démonstration ou `http://localhost:8000/docs` pour Swagger. Le tableau de bord affiche les effectifs, les équipes, les affectations et le journal des événements métier. Les données du prototype sont conservées en mémoire et disparaissent au redémarrage; une version de production ajouterait une base de données, des migrations, une authentification et une stratégie de reprise/idempotence Kafka.
