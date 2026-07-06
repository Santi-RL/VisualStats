"""
Helpers de alertas para la telemetría del overlay.
"""

from __future__ import annotations

import html
import os
import time
from dataclasses import dataclass

try:
    import winsound
except ImportError:  # pragma: no cover - entorno no Windows
    winsound = None


ALERT_LEVEL_NAMES = ("level1", "level2")
ALERT_LEVEL_LABELS = {
    "level1": "Nivel 1",
    "level2": "Nivel 2",
}
ALERT_LEVEL_SEVERITY = {
    "level1": 1,
    "level2": 2,
}
COMPARISON_LABELS = {
    "gte": "Mayor o igual que",
    "lte": "Menor o igual que",
}
SOUND_MODE_LABELS = {
    "none": "Sin sonido",
    "beep": "Beep del sistema",
    "wav": "WAV",
}

ALERT_METRICS = (
    {
        "key": "gpu_temp",
        "title": "GPU temperatura",
        "unit_suffix": " °C",
        "comparison": "gte",
        "level1_threshold": 85.0,
        "level2_threshold": 90.0,
        "minimum": 0.0,
        "maximum": 150.0,
        "step": 1.0,
        "decimals": 0,
    },
    {
        "key": "gpu_usage",
        "title": "GPU uso",
        "unit_suffix": " %",
        "comparison": "gte",
        "level1_threshold": 90.0,
        "level2_threshold": 98.0,
        "minimum": 0.0,
        "maximum": 100.0,
        "step": 1.0,
        "decimals": 0,
    },
    {
        "key": "cpu_temp",
        "title": "CPU temperatura",
        "unit_suffix": " °C",
        "comparison": "gte",
        "level1_threshold": 80.0,
        "level2_threshold": 90.0,
        "minimum": 0.0,
        "maximum": 150.0,
        "step": 1.0,
        "decimals": 0,
    },
    {
        "key": "cpu_usage",
        "title": "CPU uso",
        "unit_suffix": " %",
        "comparison": "gte",
        "level1_threshold": 85.0,
        "level2_threshold": 95.0,
        "minimum": 0.0,
        "maximum": 100.0,
        "step": 1.0,
        "decimals": 0,
    },
    {
        "key": "ram",
        "title": "RAM",
        "unit_suffix": " %",
        "comparison": "gte",
        "level1_threshold": 80.0,
        "level2_threshold": 90.0,
        "minimum": 0.0,
        "maximum": 100.0,
        "step": 0.5,
        "decimals": 1,
    },
    {
        "key": "fps",
        "title": "FPS",
        "unit_suffix": " FPS",
        "comparison": "lte",
        "level1_threshold": 30.0,
        "level2_threshold": 15.0,
        "minimum": 0.0,
        "maximum": 1000.0,
        "step": 1.0,
        "decimals": 0,
    },
)

ALERT_METRIC_SPECS = {
    item["key"]: item for item in ALERT_METRICS
}

DEFAULT_LEVEL_COLORS = {
    "level1": "#FFFF00",
    "level2": "#FF0000",
}


def _default_level(spec: dict, level_name: str) -> dict:
    threshold_key = f"{level_name}_threshold"
    return {
        "enabled": False,
        "comparison": spec["comparison"],
        "threshold": float(spec[threshold_key]),
        "color": DEFAULT_LEVEL_COLORS[level_name],
        "blink": level_name == "level2",
        "sound_mode": "beep" if level_name == "level2" else "none",
        "wav_path": "",
    }


def build_default_alerts_config() -> dict:
    return {
        spec["key"]: {
            level_name: _default_level(spec, level_name)
            for level_name in ALERT_LEVEL_NAMES
        }
        for spec in ALERT_METRICS
    }


def _normalize_bool(value, fallback: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "si", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
    return fallback


def _normalize_comparison(value, fallback: str) -> str:
    return value if value in COMPARISON_LABELS else fallback


def _normalize_sound_mode(value, fallback: str) -> str:
    return value if value in SOUND_MODE_LABELS else fallback


def _normalize_threshold(value, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(fallback)


def _normalize_color(value, fallback: str) -> str:
    if isinstance(value, str):
        color = value.strip().upper()
        if len(color) == 7 and color.startswith("#"):
            hex_part = color[1:]
            if all(char in "0123456789ABCDEF" for char in hex_part):
                return color
    return fallback


def normalize_alerts_config(alerts_config) -> dict:
    normalized = build_default_alerts_config()
    if not isinstance(alerts_config, dict):
        return normalized

    for spec in ALERT_METRICS:
        metric_key = spec["key"]
        metric_source = alerts_config.get(metric_key)
        if not isinstance(metric_source, dict):
            continue

        for level_name in ALERT_LEVEL_NAMES:
            level_source = metric_source.get(level_name)
            if not isinstance(level_source, dict):
                continue

            target = normalized[metric_key][level_name]
            target["enabled"] = _normalize_bool(level_source.get("enabled"), target["enabled"])
            target["comparison"] = _normalize_comparison(level_source.get("comparison"), target["comparison"])
            target["threshold"] = _normalize_threshold(level_source.get("threshold"), target["threshold"])
            target["color"] = _normalize_color(level_source.get("color"), target["color"])
            target["blink"] = _normalize_bool(level_source.get("blink"), target["blink"])
            target["sound_mode"] = _normalize_sound_mode(level_source.get("sound_mode"), target["sound_mode"])
            target["wav_path"] = str(level_source.get("wav_path", target["wav_path"]) or "").strip()

    return normalized


def validate_alerts_config(alerts_config) -> tuple[dict, list[str]]:
    normalized = normalize_alerts_config(alerts_config)
    errors = []

    for spec in ALERT_METRICS:
        metric_key = spec["key"]
        metric_title = spec["title"]
        level1 = normalized[metric_key]["level1"]
        level2 = normalized[metric_key]["level2"]

        for level_name in ALERT_LEVEL_NAMES:
            level = normalized[metric_key][level_name]
            if not level["enabled"]:
                continue
            if level["sound_mode"] != "wav":
                continue

            wav_path = level["wav_path"].strip()
            if not wav_path:
                errors.append(f"{metric_title} {ALERT_LEVEL_LABELS[level_name]}: falta seleccionar un archivo WAV.")
                continue
            if os.path.splitext(wav_path)[1].lower() != ".wav":
                errors.append(f"{metric_title} {ALERT_LEVEL_LABELS[level_name]}: el archivo debe ser .wav.")
                continue
            if not os.path.isfile(wav_path):
                errors.append(f"{metric_title} {ALERT_LEVEL_LABELS[level_name]}: el archivo WAV no existe.")

        if not (level1["enabled"] and level2["enabled"]):
            continue
        if level1["comparison"] != level2["comparison"]:
            continue

        if level1["comparison"] == "gte" and level2["threshold"] <= level1["threshold"]:
            errors.append(f"{metric_title}: Nivel 2 debe ser mayor que Nivel 1.")
        if level1["comparison"] == "lte" and level2["threshold"] >= level1["threshold"]:
            errors.append(f"{metric_title}: Nivel 2 debe ser menor que Nivel 1.")

    return normalized, errors


@dataclass
class ActiveAlert:
    metric_key: str
    level_name: str
    severity: int
    color: str
    blink: bool
    sound_mode: str
    wav_path: str
    activation_order: int = 0


class TelemetryAlertController:
    def __init__(self, alerts_config=None, repeat_interval_seconds: float = 10.0):
        self._alerts_config = normalize_alerts_config(alerts_config)
        self._repeat_interval_seconds = repeat_interval_seconds
        self._active_alerts = {
            spec["key"]: None for spec in ALERT_METRICS
        }
        self._activation_counter = 0
        self._activation_orders = {}
        self._last_sound_ts = 0.0
        self._invalid_wav_reported = set()

    def set_alerts_config(self, alerts_config) -> None:
        self._alerts_config = normalize_alerts_config(alerts_config)

    def evaluate(self, stats: dict, now: float | None = None) -> None:
        current_ts = time.monotonic() if now is None else now
        next_active = {}
        entry_candidates = []

        for spec in ALERT_METRICS:
            metric_key = spec["key"]
            previous = self._active_alerts.get(metric_key)
            current = self._evaluate_metric(metric_key, stats.get(metric_key))
            previous_level = previous.level_name if previous else None
            current_level = current.level_name if current else None

            if previous and previous_level != current_level:
                self._activation_orders.pop((metric_key, previous_level), None)
                self._invalid_wav_reported.discard((metric_key, previous_level))

            if current:
                if previous_level != current_level:
                    self._activation_counter += 1
                    current.activation_order = self._activation_counter
                    self._activation_orders[(metric_key, current_level)] = current.activation_order
                    if current.sound_mode != "none":
                        entry_candidates.append(current)
                else:
                    current.activation_order = self._activation_orders.get((metric_key, current_level), 0)

            next_active[metric_key] = current

        self._active_alerts = next_active

        sound_candidate = self._select_highest_priority(entry_candidates)
        if sound_candidate is None:
            repeat_candidate = self._select_repeat_candidate()
            if repeat_candidate and current_ts - self._last_sound_ts >= self._repeat_interval_seconds:
                sound_candidate = repeat_candidate

        if sound_candidate is not None:
            self._play_sound(sound_candidate)
            self._last_sound_ts = current_ts

    def has_active_blinking_alerts(self) -> bool:
        return any(alert and alert.blink for alert in self._active_alerts.values())

    def render_segments(self, segments: list[tuple[str | None, str]], base_color: str, blink_visible: bool) -> str:
        html_parts = []
        for metric_key, text in segments:
            color = base_color
            if metric_key:
                alert = self._active_alerts.get(metric_key)
                if alert is not None:
                    color = alert.color if (not alert.blink or blink_visible) else base_color
            safe_text = html.escape(text).replace(" ", "&nbsp;")
            html_parts.append(f'<span style="color: {color};">{safe_text}</span>')
        return "".join(html_parts)

    def _evaluate_metric(self, metric_key: str, value) -> ActiveAlert | None:
        value = self._normalize_metric_value(metric_key, value)
        if value is None:
            return None
        matched = []
        levels = self._alerts_config.get(metric_key, {})
        for level_name in ALERT_LEVEL_NAMES:
            level = levels.get(level_name, {})
            if not level.get("enabled"):
                continue
            if self._matches(level["comparison"], value, level["threshold"]):
                matched.append((level_name, level))

        if not matched:
            return None

        level_name, level = matched[-1]
        return ActiveAlert(
            metric_key=metric_key,
            level_name=level_name,
            severity=ALERT_LEVEL_SEVERITY[level_name],
            color=level["color"],
            blink=level["blink"],
            sound_mode=level["sound_mode"],
            wav_path=level["wav_path"],
        )

    def _normalize_metric_value(self, metric_key: str, value) -> float | None:
        if value is None or isinstance(value, bool):
            return None
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            return None
        if metric_key == "fps" and numeric_value <= 0:
            return None
        return numeric_value

    def _matches(self, comparison: str, value: float, threshold: float) -> bool:
        if comparison == "lte":
            return value <= threshold
        return value >= threshold

    def _select_repeat_candidate(self) -> ActiveAlert | None:
        candidates = [
            alert for alert in self._active_alerts.values()
            if alert and alert.severity == ALERT_LEVEL_SEVERITY["level2"] and alert.sound_mode != "none"
        ]
        return self._select_highest_priority(candidates)

    def _select_highest_priority(self, candidates: list[ActiveAlert]) -> ActiveAlert | None:
        if not candidates:
            return None
        return max(candidates, key=lambda alert: (alert.severity, alert.activation_order))

    def _play_sound(self, alert: ActiveAlert) -> None:
        if alert.sound_mode == "wav":
            if self._play_wav(alert):
                return
            self._play_beep()
            return
        if alert.sound_mode == "beep":
            self._play_beep()

    def _play_beep(self) -> None:
        if winsound is None:  # pragma: no cover - entorno no Windows
            return
        try:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except RuntimeError as exc:
            print(f"[Alerts] No se pudo reproducir el beep: {exc}")

    def _play_wav(self, alert: ActiveAlert) -> bool:
        if winsound is None:  # pragma: no cover - entorno no Windows
            return False

        wav_path = (alert.wav_path or "").strip()
        activation_key = (alert.metric_key, alert.level_name)
        if (
            not wav_path
            or os.path.splitext(wav_path)[1].lower() != ".wav"
            or not os.path.isfile(wav_path)
        ):
            self._report_invalid_wav(alert, wav_path, "ruta inválida o archivo inexistente")
            return False

        try:
            winsound.PlaySound(
                wav_path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
            return True
        except RuntimeError as exc:
            self._report_invalid_wav(alert, wav_path, str(exc))
            self._invalid_wav_reported.add(activation_key)
            return False

    def _report_invalid_wav(self, alert: ActiveAlert, wav_path: str, reason: str) -> None:
        activation_key = (alert.metric_key, alert.level_name)
        if activation_key in self._invalid_wav_reported:
            return
        self._invalid_wav_reported.add(activation_key)
        metric_title = ALERT_METRIC_SPECS.get(alert.metric_key, {}).get("title", alert.metric_key)
        path_text = wav_path or "<sin ruta>"
        print(
            f"[Alerts] WAV inválido para {metric_title} {ALERT_LEVEL_LABELS[alert.level_name]} "
            f"({path_text}): {reason}. Se usa beep del sistema."
        )
