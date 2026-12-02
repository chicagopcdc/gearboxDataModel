from pydantic import BaseModel
from typing import Sequence

class EligibilityCriteriaResponse(BaseModel):
    id: int
    fieldId: int
    fieldValueId: int 
    fieldValue: str
    operator: str 
    discrete: bool

class EligibilityCriteriaResponseResults(BaseModel):
    results: Sequence[EligibilityCriteriaResponse]    
