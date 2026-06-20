from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from openai import AsyncOpenAI
from app.database import SessionDep
from app.models.tasks import CountryModel, CityModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import os
import json

router = APIRouter(prefix="/ai", tags=["ИИ Агент"])

# Инициализация клиента
client = AsyncOpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)


class ChatRequest(BaseModel):
    message: str


AI_TOOLS = [
    # 1. Инструмент добавления (он у вас уже есть)
    {
        "type": "function",
        "function": {
            "name": "add_cities_to_db",
            "description": "Добавляет новые города к существующей стране в базе данных.",
            "parameters": {
                "type": "object",
                "properties": {
                    "country_name": {"type": "string", "description": "Название страны"},
                    "cities": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["country_name", "cities"]
            }
        }
    },
    # 2. НОВЫЙ ИНСТРУМЕНТ: Чтение городов страны
    {
        "type": "function",
        "function": {
            "name": "get_cities_from_db",
            "description": "Получает список всех существующих городов для конкретной страны.",
            "parameters": {
                "type": "object",
                "properties": {
                    "country_name": {"type": "string", "description": "Название страны, например: Россия, США"}
                },
                "required": ["country_name"]
            }
        }
    }
]


async def add_cities_to_db(country_name: str, cities: list[str], session: SessionDep):
    country_mapping = {"russia": "Россия", "usa": "США", "france": "Франция", "china": "Китай"}
    name_lower = country_name.lower().strip()
    if name_lower in country_mapping:
        country_name = country_mapping[name_lower]
    country = await session.execute(
        select(CountryModel).where(CountryModel.name == country_name).options(selectinload(CountryModel.cities))
    )
    db_country = country.scalar_one_or_none()
    if not db_country:
        return f"Ошибка: Страна '{country_name}' не найдена в базе данных."

    added = []
    existing_city_names = {c.name for c in db_country.cities}
    for name in cities:
        if name not in existing_city_names:
            db_country.cities.append(CityModel(name=name))
            added.append(name)

    await session.commit()
    return f"Успешно добавлено городов в страну {country_name}: {', '.join(added)}."


async def get_cities_from_db(country_name: str, session: SessionDep):
    country_mapping = {
        "russia": "Россия",
        "usa": "США",
        "united states": "США",
        "france": "Франция",
        "china": "Китай"
    }


    name_lower = country_name.lower().strip()
    if name_lower in country_mapping:
        country_name = country_mapping[name_lower]

    country = await session.execute(
        select(CountryModel).where(CountryModel.name == country_name).options(selectinload(CountryModel.cities))
    )
    db_country = country.scalar_one_or_none()
    if not db_country:
        return f"Страна '{country_name}' не найдена в базе данных."

    if not db_country.cities:
        return f"В стране {country_name} пока нет добавленных городов."

    cities_list = ", ".join([c.name for c in db_country.cities])
    return f"Города в стране {country_name}: {cities_list}."


@router.post("/chat")
async def chat_with_agent(request: ChatRequest, session: SessionDep):
    try:
        response = await client.chat.completions.create(
            model="qwen2.5:1.5b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты — технический ИИ-агент бэкенда для проекта MyCityProject. ОБЯЗАТЕЛЬНО ОТВЕЧАЙ ТОЛЬКО НА РУССКОМ ЯЗЫКЕ. "
                        "Если пользователь просит показать города, получить список городов или как-то упоминает просмотр городов, ты ОБЯЗАН "
                        "вызвать инструмент 'get_cities_from_db'. Не задавай вопросов, просто вызывай функцию."
                    )
                },
                {"role": "user", "content": request.message}
            ],
            tools=AI_TOOLS,
            tool_choice="auto"
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        # ВОТ ЭТОТ ЦИКЛ: мы проверяем, какую команду выбрал ИИ
        if tool_calls:
            for tool_call in tool_calls:

                # 1. Проверка на добавление городов (уже была у вас)
                if tool_call.function.name == "add_cities_to_db":
                    function_args = json.loads(tool_call.function.arguments)
                    result_text = await add_cities_to_db(
                        country_name=function_args.get("country_name"),
                        cities=function_args.get("cities"),
                        session=session
                    )
                    return {"response": f"🤖 [Агент задействовал инструмент добавления]: {result_text}"}

                # 2. НОВАЯ ПРОВЕРКА: Если ИИ вызвал чтение городов из базы данных
                if tool_call.function.name == "get_cities_from_db":
                    function_args = json.loads(tool_call.function.arguments)
                    result_text = await get_cities_from_db(
                        country_name=function_args.get("country_name"),
                        session=session
                    )
                    return {"response": f"🤖 [Агент прочитал БД]: {result_text}"}

        # Если ИИ не выбрал инструмент, а просто ответил текстом
        return {"response": response_message.content if response_message.content else "ИИ не смог сгенерировать ответ."}

    except Exception as e:
        return {"response": f"❌ Ошибка: {str(e)}"}
