from fastapi import APIRouter, HTTPException
from sqlalchemy import select, delete
from app.database import SessionDep
from app.models.tasks import CountryModel, CityModel
from app.routers.ai import ChatRequest, client
from app.schemas.schema import (
    CountryResponse, CountryCreate,
    CityCreate, SCityadd, CityResponse
)
from sqlalchemy.orm import selectinload
import json
from pathlib import Path

router = APIRouter(
    prefix="/country",
    tags=["Методы"]
)


@router.post("", response_model=CountryResponse)
async def create_country(
        country: CountryCreate,
        cities: CityCreate,
        session: SessionDep
):
    existing = await session.execute(
        select(CountryModel).where(CountryModel.name == country.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Страна уже существует")

    db_country = CountryModel(name=country.name)

    for city_name in cities.cities:
        db_city = CityModel(name=city_name)
        db_country.cities.append(db_city)

    session.add(db_country)
    await session.commit()
    await session.refresh(db_country)
    return db_country


# Получить список городов конкретной страны по её имени
@router.get("/{country_name}/cities", response_model=list[CityResponse])
async def get_country_cities(country_name: str, session: SessionDep):
    # Асинхронно вытягиваем страну сразу вместе с её городами
    query = (
        select(CountryModel)
        .where(CountryModel.name == country_name)
        .options(selectinload(CountryModel.cities))
    )
    result = await session.execute(query)
    db_country = result.scalar_one_or_none()

    if not db_country:
        raise HTTPException(status_code=404, detail=f"Страна '{country_name}' не найдена")

    # Возвращаем список объектов городов, который автоматически упакуется в CityResponse
    return db_country.cities


@router.post("/{country_name}/cities")
async def add_cities_to_country(
        country_name: str,
        cities: CityCreate,
        session: SessionDep
):
    country = await session.execute(
        select(CountryModel)
        .where(CountryModel.name == country_name)
        .options(selectinload(CountryModel.cities))
    )
    db_country = country.scalar_one_or_none()

    if not db_country:
        raise HTTPException(404, f"Страна '{country_name}' не найдена")

    added_cities = []
    skipped_cities = []

    existing_city_names = {c.name for c in db_country.cities}

    for city_name in cities.cities:

        if city_name in existing_city_names:
            skipped_cities.append(city_name)
        else:
            db_city = CityModel(name=city_name)
            db_country.cities.append(db_city)
            added_cities.append(city_name)

    await session.commit()

    return {
        "status": "success",
        "country": country_name,
        "added": added_cities,
        "skipped": skipped_cities
    }


@router.get("/{country_name}/cities-only", response_model=list[str])
async def get_only_cities_names(country_name: str, session: SessionDep):
    query = (
        select(CountryModel)
        .where(CountryModel.name == country_name)
        .options(selectinload(CountryModel.cities))
    )
    result = await session.execute(query)
    country = result.scalar_one_or_none()

    if not country:
        raise HTTPException(404, "Страна не найдена")

    return [city.name for city in country.cities]


@router.get("", response_model=list[CountryResponse])
async def all_countries(session: SessionDep):
    query = select(CountryModel).options(selectinload(CountryModel.cities))
    result = await session.execute(query)
    countries = result.scalars().all()
    return countries


@router.get("/{country_name}", response_model=CountryResponse)
async def get_country(country_name: str, session: SessionDep):
    query = (
        select(CountryModel)
        .where(CountryModel.name == country_name)
        .options(selectinload(CountryModel.cities))
    )
    result = await session.execute(query)
    country = result.scalar_one_or_none()

    if not country:
        raise HTTPException(404, f"Страна '{country_name}' не найдена")

    return country


@router.delete("/{country_name}")
async def delete_country(country_name: str, session: SessionDep):
    country = await session.execute(
        select(CountryModel).where(CountryModel.name == country_name)
    )
    db_country = country.scalar_one_or_none()

    if not db_country:
        raise HTTPException(404, f"Страна '{country_name}' не найдена")

    await session.delete(db_country)
    await session.commit()
    return {"message": f"Страна '{country_name}' удалена", "id": db_country.id}


@router.delete("/{country_name}/cities/{city_name}")
async def delete_city(country_name: str, city_name: str, session: SessionDep):
    city = await session.execute(
        select(CityModel).join(CountryModel).where(
            CountryModel.name == country_name,
            CityModel.name == city_name
        )
    )
    db_city = city.scalar_one_or_none()

    if not db_city:
        raise HTTPException(404, f"Город '{city_name}' не найден в стране '{country_name}'")

    await session.delete(db_city)
    await session.commit()
    return {"message": f"Город '{city_name}' удален из страны '{country_name}'"}


@router.post("/fill-from-json")
async def fill_database_from_json(session: SessionDep):
    json_path = Path("app/data/countries.json")

    if not json_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Файл с данными не найден по пути: {json_path.absolute()}"
        )

    with open(json_path, "r", encoding="utf-8") as file:
        countries_data = json.load(file)

    added_countries = 0
    skipped_countries = 0
    added_cities = 0

    for item in countries_data:
        existing = await session.execute(
            select(CountryModel).where(CountryModel.name == item["country"])
        )

        if existing.scalar_one_or_none():
            skipped_countries += 1
            continue

        db_country = CountryModel(name=item["country"])
        db_city = CityModel(name=item["capital"])

        db_country.cities.append(db_city)
        session.add(db_country)

        added_countries += 1
        added_cities += 1

    await session.commit()

    return {
        "status": "success",
        "message": "База данных успешно заполнена",
        "added_countries": added_countries,
        "added_cities": added_cities,
        "skipped_countries": skipped_countries,
        "total_in_file": len(countries_data)
    }
