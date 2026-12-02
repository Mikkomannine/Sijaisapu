from pydantic import BaseModel, ConfigDict


class AssignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cleaner_id: int
    # The customer has confirmed they can open the door later (P2, AC-10).
    door_confirmed: bool = False


class DoorQuestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cleaner_id: int
