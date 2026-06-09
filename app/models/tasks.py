from sqlalchemy.orm import Mapped, mapped_column
from app.database import Model

class CountryModel(Model):
    __tablename__ = "country"

    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    city: Mapped[str]
    country: Mapped[str]