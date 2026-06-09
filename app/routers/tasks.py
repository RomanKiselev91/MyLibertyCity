from fastapi import APIRouter
from sqlalchemy import select, delete
from app.database import SessionDep
from app.models.tasks import CountryModel
from app.schemas.schema import SCountry, SCityadd
import json
from pathlib import Path

router = APIRouter(
    prefix="/country",
    tags=["Методы"]
)

@router.post("", response_model=SCountry)
async def create_task(task: SCityadd,session: SessionDep):
    new_task = CountryModel(**task.model_dump())
    session.add(new_task)
    await session.commit()
    await session.refresh(new_task)
    return new_task

@router.get("/")
async def all_country(session: SessionDep):
    query = select(CountryModel)
    result = await session.execute(query)
    return result.scalars().all()

@router.delete("/{city_id}")
async def delete_pos(city_id: int, session: SessionDep):
    del_pos = delete(CountryModel).where(CountryModel.id == city_id)
    await session.execute(del_pos)
    await session.commit()
    return {"message": "Запись удалена", "id": city_id}

@router.get("/{country}")
async def get_city(country: str, session: SessionDep):
    query = select(CountryModel).where(CountryModel.country == country)  # Фильтр
    result = await session.execute(query)
    task = result.scalar_one_or_none()
    return {task.city}


@router.post("/fill-from-json")
async def fill_database_from_json(session: SessionDep):
    json_path = Path("data/countries.json")

    with open(json_path, "r", encoding="utf-8") as file:
        countries_data = json.load(file)

    added_count = 0
    skipped_count = 0

    for item in countries_data:
        existing = await session.execute(
            select(CountryModel).where(CountryModel.country == item["country"])
        )

        if existing.scalar_one_or_none():
            skipped_count += 1
            continue
        new_task = CountryModel(
            country=item["country"],
            city=item["capital"]
        )
        session.add(new_task)
        added_count += 1

    await session.commit()

    return {
        "status": "success",
        "message": f"База данных заполнена",
        "added": added_count,
        "skipped": skipped_count,
        "total_in_file": len(countries_data)
    }