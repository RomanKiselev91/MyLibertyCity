from fastapi import FastAPI
import uvicorn
from app.routers.tasks import router as tasks_router
from contextlib import asynccontextmanager
from app.database import engine, Model


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Model.metadata.create_all)
    print("База данных готова к работе")
    yield
    print("Выключение сервера")

app = FastAPI(lifespan=lifespan)
app.include_router(tasks_router)




if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8004, reload=True)