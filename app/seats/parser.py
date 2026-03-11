from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.core.enums import SeatMapMode


def normalize_seat_code(sector: str | None, row_label: str | None, seat_number: str | None) -> str:
    parts = [part for part in [sector, row_label, seat_number] if part not in (None, "")]
    if not parts:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Невозможно сформировать код места")
    return "-".join(str(part) for part in parts)


def parse_seat_map(mode: SeatMapMode, payload: dict[str, Any]) -> list[dict[str, Any]]:
    seats: list[dict[str, Any]] = []

    if mode == SeatMapMode.GEOMETRY:
        sectors = payload.get("sectors", [])
        if not isinstance(sectors, list):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректный JSON схемы")
        for sector in sectors:
            sector_name = str(sector.get("name", "")).strip() or None
            rows = sector.get("rows", [])
            if not isinstance(rows, list):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректные ряды в схеме")
            for row in rows:
                row_label = str(row.get("row"))
                seat_count = int(row.get("seats", 0))
                category_id = row.get("ticket_category_id")
                for index in range(1, seat_count + 1):
                    seat_number = str(index)
                    seat_code = normalize_seat_code(sector_name, row_label, seat_number)
                    seats.append(
                        {
                            "sector_name": sector_name,
                            "row_label": row_label,
                            "seat_number": seat_number,
                            "seat_label": f"{sector_name or ''} ряд {row_label} место {seat_number}".strip(),
                            "seat_code": seat_code,
                            "ticket_category_id": category_id,
                        }
                    )
        return seats

    if mode == SeatMapMode.SIMPLE_LIST:
        raw_seats = payload.get("seats", [])
        if not isinstance(raw_seats, list):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректный список мест")
        for item in raw_seats:
            sector_name = item.get("sector_name")
            row_label = str(item.get("row_label")) if item.get("row_label") is not None else None
            seat_number = str(item.get("seat_number")) if item.get("seat_number") is not None else None
            seat_label = item.get("seat_label")
            seat_code = item.get("seat_code") or normalize_seat_code(sector_name, row_label, seat_number)
            seats.append(
                {
                    "sector_name": sector_name,
                    "row_label": row_label,
                    "seat_number": seat_number,
                    "seat_label": seat_label or seat_code,
                    "seat_code": seat_code,
                    "ticket_category_id": item.get("ticket_category_id"),
                }
            )
        return seats

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Неподдерживаемый режим схемы")
