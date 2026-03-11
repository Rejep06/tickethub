from aiogram.fsm.state import State, StatesGroup


class PaymentProofStates(StatesGroup):
    waiting_for_proof = State()
