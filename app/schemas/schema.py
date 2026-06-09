from pydantic import BaseModel, ConfigDict


class SCity(BaseModel):
    city: str
    country: str

class SCityadd(SCity):
    pass

class SCountry(SCity):
    id: int


model_config = ConfigDict(from_attributes=True)