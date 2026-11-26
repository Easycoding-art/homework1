from __future__ import annotations

from collections.abc import Iterable


class LineCounter:
    """Считать входы и выходы через конечный отрезок start → end.

    start, end — координаты концов в пикселях. entry_direction задаёт вход:
    "negative_to_positive" или "positive_to_negative" по знаку векторного
    произведения (end - start) и (center - start). Для горизонтальной линии
    слева направо первое значение соответствует движению сверху вниз.
    initial_occupancy — начальная заполненность. Создайте открытые счётчики
    entered и exited; начальное значение обоих равно нулю.
    """

    def __init__(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        entry_direction: str = "negative_to_positive",
        initial_occupancy: int = 0,
    ) -> None:
        self.start = tuple(float(c) for c in start)
        self.end = tuple(float(c) for c in end)
        self.entry_direction = entry_direction
        self.initial_occupancy = initial_occupancy
        self.entered = 0
        self.exited = 0
        self.history: dict[int, dict] = {}

    @property
    def current(self) -> int:
        """Вернуть баланс initial_occupancy + entered - exited без обрезания."""
        return self.initial_occupancy + self.entered - self.exited

    def _intersect(self, a, b, c, d) -> bool:
            """
            Проверяет пересечение линии и движения
            """
            def cross(o, p, q):
                return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
            
            d1 = cross(a, b, c)
            d2 = cross(a, b, d)
            d3 = cross(c, d, a)
            d4 = cross(c, d, b)
            
            if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and \
               ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
                return True
            return False
    
    def observe(self, track_id: int, center: Iterable[float], measured: bool = True) -> str | None:
        """Принять центр трека и вернуть "entered", "exited" либо None.

        measured=False означает прогноз: он не подтверждает пересечение.
        Считайте каждое направление не более одного раза для одного ID.
        Точка точно на линии не должна стирать последнее положение вне неё.
        """
        if not measured:
                    return None
                    
        center = tuple(float(c) for c in center)
        cross_val = (self.end[0] - self.start[0]) * (center[1] - self.start[1]) - \
                    (self.end[1] - self.start[1]) * (center[0] - self.start[0])
        if cross_val == 0.0:
            return None
        current_sign = 1 if cross_val > 0 else -1
        if track_id not in self.history:
            self.history[track_id] = {
                'prev_center': center,
                'sign': current_sign,
                'has_entered': False,
                'has_exited': False
            }
            return None    
        hist = self.history[track_id]
        prev_sign = hist['sign']
        prev_center = hist['prev_center']
        event = None
        if current_sign != prev_sign:
            if self._intersect(self.start, self.end, prev_center, center):
                if self.entry_direction == "negative_to_positive" and prev_sign == -1 and current_sign == 1:
                    event = "entered"
                elif self.entry_direction == "positive_to_negative" and prev_sign == 1 and current_sign == -1:
                    event = "entered"
                else:
                    event = "exited"

                if event == "entered" and hist['has_entered']:
                    event = None
                elif event == "exited" and hist['has_exited']:
                    event = None
                else:
                    if event == "entered":
                        self.entered += 1
                        hist['has_entered'] = True
                    elif event == "exited":
                        self.exited += 1
                        hist['has_exited'] = True
        hist['prev_center'] = center
        hist['sign'] = current_sign
        return event
