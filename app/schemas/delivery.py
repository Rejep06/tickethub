from pydantic import BaseModel, EmailStr


class SendTicketEmailRequest(BaseModel):
    email: EmailStr
