# Athlétisme — Joueurs et équipes

Prototype pédagogique d’un bounded context DDD exposant une API REST, un serveur gRPC de consultation et publiant les événements métier dans Kafka.

## Lancer

```bash
docker compose up --build
```

Interface de test : `http://localhost:8000/`  
API REST : `http://localhost:8000/docs`  
Kafka depuis l’hôte : `localhost:9094` (dans Docker : `kafka:9092`)  
gRPC : `localhost:50051`

Les données sont conservées en mémoire pour garder le prototype léger : elles sont réinitialisées au redémarrage.

Exemple :

```bash
curl -X POST http://localhost:8000/players -H "Content-Type: application/json" -d '{"name":"Amine","position":"Attaquant","team_id":null}'
curl -X POST http://localhost:8000/teams -H "Content-Type: application/json" -d '{"name":"Étoile Sportive","sport":"Football"}'
```

L’interface permet aussi de créer et consulter les joueurs et équipes, de modifier les affectations, et de suivre les événements métier publiés.

## Architecture

- `domain` : agrégats Joueur et Équipe, règles métier et événements de domaine.
- `application` : cas d’utilisation et orchestration.
- `infrastructure` : dépôt mémoire, publication Kafka et transport gRPC.
- `api` : adaptateur HTTP REST.

Kafka diffuse `player.created`, `player.assigned_to_team` et `team.created` sur le topic `sports.players-teams`. Le service gRPC fournit une lecture inter-services synchrone; les autres contextes peuvent écouter Kafka sans dépendance directe.

Contrat protobuf : `proto/players_teams.proto`.
