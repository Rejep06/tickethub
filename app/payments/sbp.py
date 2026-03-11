from app.core.config import get_settings


def build_sbp_instructions(order_no: str, total_amount: str) -> str:
    settings = get_settings()
    return (
        f"Оплатите заказ №{order_no}\n"
        f"Получатель: {settings.sbp_recipient_name}\n"
        f"Банк: {settings.sbp_bank}\n"
        f"Телефон/номер: {settings.sbp_phone}\n"
        f"Сумма: {total_amount} RUB\n"
        f"Назначение: {settings.sbp_note} №{order_no}\n"
        "После оплаты отправьте скриншот или PDF чека."
    )
