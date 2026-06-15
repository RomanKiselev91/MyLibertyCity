from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey
from typing import List
from app.database import Model


class CountryModel(Model):
    __tablename__ = "country"

    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    name: Mapped[str] = mapped_column(unique=True)

    cities: Mapped[List["CityModel"]] = relationship(
        back_populates="country",
        cascade="all, delete-orphan",
        init=False
    )


class CityModel(Model):
    __tablename__ = "city"

    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    name: Mapped[str]
    country_id: Mapped[int] = mapped_column(ForeignKey("country.id"), init=False)
    country: Mapped["CountryModel"] = relationship(back_populates="cities", init=False)