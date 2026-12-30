import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

import grpc
from aiokafka import AIOKafkaProducer
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from concurrent import futures

import players_teams_pb2 as pb
import players_teams_pb2_grpc as rpc


# Domaine : agrégats Joueur et Équipe, avec invariants d'appartenance.
@dataclass
class Player:
    id: str
    name: str
    position: str
    team_id: str | None = None


@dataclass
class Team:
    id: str
    name: str
    sport: str
    player_ids: list[str] = field(default_factory=list)


players: dict[str, Player] = {}
teams: dict[str, Team] = {}
producer: AIOKafkaProducer | None = None
events: list[dict] = []


async def publish(event_type: str, data: dict):
    import json
    event = {"event": event_type, **data, "occurred_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
    events.insert(0, event)
    del events[100:]
    if producer:
        await producer.send_and_wait("sports.players-teams", json.dumps(event).encode())


class PlayerInput(BaseModel):
    name: str
    position: str


class TeamInput(BaseModel):
    name: str
    sport: str


class TeamAssignment(BaseModel):
    team_id: str | None = None


class QueryService(rpc.PlayersTeamsQueryServicer):
    def GetPlayer(self, request, context):
        item = players.get(request.id)
        if not item:
            context.abort(grpc.StatusCode.NOT_FOUND, "Joueur introuvable")
        return pb.PlayerReply(id=item.id, name=item.name, position=item.position, team_id=item.team_id or "")

    def GetTeam(self, request, context):
        item = teams.get(request.id)
        if not item:
            context.abort(grpc.StatusCode.NOT_FOUND, "Équipe introuvable")
        return pb.TeamReply(id=item.id, name=item.name, sport=item.sport, player_ids=item.player_ids)


grpc_server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
rpc.add_PlayersTeamsQueryServicer_to_server(QueryService(), grpc_server)
grpc_server.add_insecure_port("[::]:50051")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global producer
    grpc_server.start()
    try:
        producer = AIOKafkaProducer(bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"))
        for _ in range(20):
            try:
                await producer.start()
                break
            except Exception:
                await asyncio.sleep(1)
        yield
    finally:
        if producer and producer._closed is False:
            await producer.stop()
        grpc_server.stop(0)


app = FastAPI(title="Joueurs et équipes", version="1.0.0", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse("static/dashboard.html")


@app.get("/events")
def list_events():
    return events


@app.get("/players/all")
def list_players():
    return list(players.values())


@app.get("/teams/all")
def list_teams():
    return list(teams.values())


@app.post("/players", status_code=201)
async def create_player(body: PlayerInput):
    item = Player(str(uuid.uuid4()), body.name, body.position)
    players[item.id] = item
    await publish("player.created", {"player_id": item.id, "name": item.name, "position": item.position})
    return item


@app.get("/players/{player_id}")
def get_player(player_id: str):
    if player_id not in players:
        raise HTTPException(404, "Joueur introuvable")
    return players[player_id]


@app.post("/teams", status_code=201)
async def create_team(body: TeamInput):
    item = Team(str(uuid.uuid4()), body.name, body.sport)
    teams[item.id] = item
    await publish("team.created", {"team_id": item.id, "name": item.name, "sport": item.sport})
    return item


@app.get("/teams/{team_id}")
def get_team(team_id: str):
    if team_id not in teams:
        raise HTTPException(404, "Équipe introuvable")
    return teams[team_id]


@app.put("/players/{player_id}/team")
async def assign_player(player_id: str, body: TeamAssignment):
    player = players.get(player_id)
    team = teams.get(body.team_id) if body.team_id else None
    if not player or (body.team_id and not team):
        raise HTTPException(404, "Joueur ou équipe introuvable")
    if player.team_id and player.team_id in teams:
        teams[player.team_id].player_ids.remove(player_id)
    player.team_id = team.id if team else None
    if team and player_id not in team.player_ids:
        team.player_ids.append(player_id)
    await publish("player.assigned_to_team", {"player_id": player.id, "team_id": player.team_id})
    return {"player_id": player.id, "team_id": player.team_id}
