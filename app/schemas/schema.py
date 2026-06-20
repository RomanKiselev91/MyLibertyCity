from pydantic import BaseModel, ConfigDict


class SCity(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    city: str
    country: str


class SCityadd(SCity):
    pass

class SCityAdd(BaseModel):
    name: str

class SCountry(SCity):
    id: int
class SCityaddList(BaseModel):
    cities: list[SCityAdd]

from pydantic import BaseModel, ConfigDict


class CityBase(BaseModel):
    name: str


class CityResponse(CityBase):
    id: int


class CountryBase(BaseModel):
    name: str


class CountryResponse(CountryBase):
    id: int
    cities: list[CityResponse] = []


class CountryCreate(CountryBase):
    pass


class CityCreate(BaseModel):
    cities: list[str]

class CityResponse(CityBase):
    id: int

model_config = ConfigDict(from_attributes=True)