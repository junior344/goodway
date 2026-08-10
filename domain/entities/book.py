from dataclasses import dataclass

@dataclass
class Book:
    id: int
    name_fr: str
    name_en: str
    testament: str
    order_index: int
