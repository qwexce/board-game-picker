import random
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, model_validator
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Подбор настольной игры для компании",
    description="REST API сервис для поиска подходящей настольной игры и управления каталогом.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GameCreate(BaseModel):
    title: str = Field(..., min_length=1, examples=["Каркассон"])
    genre: str = Field(..., min_length=1, examples=["стратегия"])
    min_players: int = Field(..., ge=1, examples=[2])
    max_players: int = Field(..., ge=1, examples=[5])
    duration_minutes: int = Field(..., ge=5, examples=[45])
    difficulty: str = Field(..., min_length=1, examples=["средняя"])

    @model_validator(mode="after")
    def check_players_range(self):
        if self.min_players > self.max_players:
            raise ValueError("min_players не может быть больше max_players")
        return self


class Game(GameCreate):
    id: int


INITIAL_GAMES = [
    Game(id=1, title="Кодовые имена", genre="вечериночная", min_players=4, max_players=8, duration_minutes=20, difficulty="лёгкая"),
    Game(id=2, title="Каркассон", genre="стратегия", min_players=2, max_players=5, duration_minutes=45, difficulty="средняя"),
    Game(id=3, title="Пандемия", genre="кооперативная", min_players=2, max_players=4, duration_minutes=60, difficulty="средняя"),
    Game(id=4, title="Бункер", genre="вечериночная", min_players=4, max_players=16, duration_minutes=40, difficulty="лёгкая"),
]

games_db: dict[int, Game] = {game.id: game.model_copy() for game in INITIAL_GAMES}


def reset_db():
    games_db.clear()
    for game in INITIAL_GAMES:
        games_db[game.id] = game.model_copy()


def filter_games(
    players: Optional[int],
    genre: Optional[str],
    max_duration: Optional[int],
    difficulty: Optional[str],
) -> List[Game]:
    result = list(games_db.values())
    if players is not None:
        result = [g for g in result if g.min_players <= players <= g.max_players]
    if genre is not None:
        result = [g for g in result if g.genre.lower() == genre.lower()]
    if max_duration is not None:
        result = [g for g in result if g.duration_minutes <= max_duration]
    if difficulty is not None:
        result = [g for g in result if g.difficulty.lower() == difficulty.lower()]
    return result


@app.get("/health", tags=["Системные"])
def health_check():
    return {"status": "ok"}


@app.get("/games", response_model=List[Game], tags=["Каталог игр"])
def get_all_games():
    return list(games_db.values())


@app.get("/games/recommend", response_model=List[Game], tags=["Подбор"])
def recommend_games(
    players: Optional[int] = Query(None, ge=1, description="Количество игроков"),
    genre: Optional[str] = Query(None, description="Жанр игры"),
    max_duration: Optional[int] = Query(None, ge=5, description="Максимальное время партии (мин)"),
    difficulty: Optional[str] = Query(None, description="Сложность игры"),
):
    return filter_games(players, genre, max_duration, difficulty)


@app.get("/games/random", response_model=Game, tags=["Подбор"])
def random_game(
    players: Optional[int] = Query(None, ge=1),
    genre: Optional[str] = Query(None),
    max_duration: Optional[int] = Query(None, ge=5),
    difficulty: Optional[str] = Query(None),
):
    suitable = filter_games(players, genre, max_duration, difficulty)
    if not suitable:
        raise HTTPException(status_code=404, detail="Подходящих игр не найдено")
    return random.choice(suitable)


@app.get("/games/{game_id}", response_model=Game, tags=["Каталог игр"])
def get_game(game_id: int):
    if game_id not in games_db:
        raise HTTPException(status_code=404, detail="Игра не найдена")
    return games_db[game_id]


@app.post("/games", response_model=Game, status_code=status.HTTP_201_CREATED, tags=["Каталог игр"])
def create_game(game_data: GameCreate):
    new_id = max(games_db.keys(), default=0) + 1
    new_game = Game(id=new_id, **game_data.model_dump())
    games_db[new_id] = new_game
    return new_game


@app.delete("/games/{game_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Каталог игр"])
def delete_game(game_id: int):
    if game_id not in games_db:
        raise HTTPException(status_code=404, detail="Игра не найдена")
    del games_db[game_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
