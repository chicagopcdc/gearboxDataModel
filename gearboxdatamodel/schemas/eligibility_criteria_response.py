from pydantic import BaseModel
from typing import Sequence

class EligibilityCriteriaResponse(BaseModel):
    id: int
    fieldId: int
    fieldValueId: int 

class EligibilityCriteriaResponseResults(BaseModel):
    results: Sequence[EligibilityCriteriaResponse]    
