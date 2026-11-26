from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import Iterable
from .kalman import KalmanCV
from .data import Detection
from scipy.optimize import linear_sum_assignment


@dataclass(frozen=True)
class TrackView:
    """Состояние трека для счётчика, записи CSV и визуализации.

    bbox — (x, y, width, height), center — (cx, cy), координаты в пикселях.
    source — "measurement" или "prediction"; confirmed — подтверждён ли трек.
    missed — число последовательных пропусков; recovered — вернулось ли
    измерение после пропуска именно в текущем кадре.
    """

    track_id: int
    bbox: tuple[float, float, float, float]
    center: tuple[float, float]
    source: str
    confirmed: bool
    missed: int
    recovered: bool = False

class _Track:
    """Внутренний класс для хранения состояния трека."""
    def __init__(self, track_id: int, center: Iterable[float], process_var: float, measurement_var: float, bbox: tuple):
        self.track_id = track_id
        self.kalman = KalmanCV(center, process_var, measurement_var)
        self.hits = 1
        self.missed = 0
        self.confirmed = False
        self.time_since_update = 0
        self.bbox = bbox
        self.recovered = False

class MultiObjectTracker:
    """Сопровождать объекты по центрам обнаружений.

    Параметры
    ----------
    min_hits : int
        Число успешных наблюдений для подтверждения трека, включая первое.
    max_missed : int
        Допустимое число последовательных кадров без измерения.
        Удаляйте трек, когда missed становится больше max_missed.
    max_distance : float
        Максимальное расстояние между прогнозом и измерением в пикселях.
    process_var, measurement_var : float
        Параметры фильтра Калмана.
    """

    def __init__(
        self,
        min_hits: int = 3,
        max_missed: int = 15,
        max_distance: float = 80.0,
        process_var: float = 25.0,
        measurement_var: float = 36.0,
    ) -> None:
        self.min_hits = min_hits
        self.max_missed = max_missed
        self.max_distance = max_distance
        self.process_var = process_var
        self.measurement_var = measurement_var
        self.tracks: list[_Track] = []
        self.next_id = 1

    def step(self, detections: Iterable[Detection], dt: float = 1.0) -> list[TrackView]:
        """Обработать один кадр и вернуть все активные треки, включая прогнозы.

        detections — обнаружения текущего кадра; пустой список означает пропуск.
        dt — число кадров с прошлого шага. Каждое измерение сопоставляется
        не более чем одному треку. ID удалённых треков не используйте повторно.
        """
        detections = list(detections)
        for track in self.tracks:
            track.kalman.predict(dt)
            track.time_since_update += 1
            track.recovered = False
        n_tracks = len(self.tracks)
        n_dets = len(detections)
        
        matched_tracks = []
        matched_dets = []
        if n_tracks > 0 and n_dets > 0:
            cost_matrix = np.zeros((n_tracks, n_dets))
            for i, track in enumerate(self.tracks):
                for j, det in enumerate(detections):
                    dist = np.linalg.norm(track.kalman.center - np.array(det.center))
                    cost_matrix[i, j] = dist
            
            row_ind, col_ind = linear_sum_assignment(cost_matrix)
            
            for r, c in zip(row_ind, col_ind):
                if cost_matrix[r, c] <= self.max_distance:
                    matched_tracks.append(r)
                    matched_dets.append(c)
                    
        unmatched_tracks = set(range(n_tracks)) - set(matched_tracks)
        unmatched_dets = set(range(n_dets)) - set(matched_dets)
        for t_idx, d_idx in zip(matched_tracks, matched_dets):
            track = self.tracks[t_idx]
            det = detections[d_idx]
            if track.missed > 0:
                track.recovered = True
            track.kalman.update(det.center)
            track.hits += 1
            track.time_since_update = 0
            track.missed = 0
            track.bbox = (float(det.x), float(det.y), float(det.width), float(det.height))
            if track.hits >= self.min_hits:
                track.confirmed = True
        for t_idx in unmatched_tracks:
            track = self.tracks[t_idx]
            track.missed += 1
            cx, cy = track.kalman.center
            w, h = track.bbox[2], track.bbox[3]
            track.bbox = (float(cx - w / 2.0), float(cy - h / 2.0), float(w), float(h))

        for d_idx in unmatched_dets:
            det = detections[d_idx]
            bbox = (float(det.x), float(det.y), float(det.width), float(det.height))
            new_track = _Track(self.next_id, det.center, self.process_var, self.measurement_var, bbox)
            self.tracks.append(new_track)
            self.next_id += 1
        self.tracks = [t for t in self.tracks if t.missed <= self.max_missed]

        views = []
        for track in self.tracks:
            cx, cy = track.kalman.center
            source = "measurement" if track.time_since_update == 0 else "prediction"
            views.append(TrackView(
                track_id=track.track_id,
                bbox=track.bbox,
                center=(float(cx), float(cy)),
                source=source,
                confirmed=track.confirmed,
                missed=track.missed,
                recovered=track.recovered
            ))
        return views
