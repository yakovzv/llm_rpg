from pydantic import BaseModel


class DefectType(BaseModel):
    id: int
    type_name: str
    metric: str
    form: str
