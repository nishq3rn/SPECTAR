"""
PROJECT SPECTAR - Recorded Telemetry Replay Adapter
Replays historical engine datasets with speed control, pause/resume, and strict provenance tagging.
"""

from typing import List, Dict, Any, Optional, Iterator, Callable
import time
import pandas as pd
from pathlib import Path

from telemetry.ingestion.message_parser import TelemetryMessage


class RecordedReplayAdapter:
    """
    Manages controlled replay of audited historical telemetry datasets.
    Maintains playback speed, position tracking, and strict 'recorded' provenance.
    """

    def __init__(
        self,
        source_data: Optional[pd.DataFrame] = None,
        source_path: Optional[str] = None,
        engine_id: str = "AE330_HIST_001",
        speed_multiplier: float = 1.0,
    ):
        self.engine_id = engine_id
        self.speed_multiplier = max(0.1, min(100.0, float(speed_multiplier)))
        self.source_path = source_path
        self.df: pd.DataFrame = pd.DataFrame()
        self.current_index: int = 0
        self.is_playing: bool = False
        self.is_paused: bool = False
        self._on_message_callback: Optional[Callable[[TelemetryMessage], None]] = None

        if source_data is not None:
            self.df = source_data.copy().reset_index(drop=True)
        elif source_path:
            self.load_dataset(source_path)

    def load_dataset(self, path: str) -> bool:
        """Loads CSV or Parquet dataset for replay."""
        file_path = Path(path)
        if not file_path.exists():
            return False

        if file_path.suffix.lower() == ".parquet":
            self.df = pd.read_parquet(file_path).reset_index(drop=True)
        else:
            self.df = pd.read_csv(file_path).reset_index(drop=True)

        self.source_path = str(file_path)
        self.current_index = 0
        self.is_playing = False
        self.is_paused = False
        return True

    @property
    def total_records(self) -> int:
        return len(self.df)

    @property
    def status(self) -> str:
        if self.is_playing and not self.is_paused:
            return "playing"
        elif self.is_paused:
            return "paused"
        elif self.current_index >= len(self.df) and len(self.df) > 0:
            return "completed"
        return "stopped"

    def play(self) -> bool:
        if self.df.empty:
            return False
        if self.current_index >= len(self.df):
            self.current_index = 0
        self.is_playing = True
        self.is_paused = False
        return True

    def pause(self) -> None:
        if self.is_playing:
            self.is_paused = True

    def resume(self) -> None:
        if self.is_playing and self.is_paused:
            self.is_paused = False

    def stop(self) -> None:
        self.is_playing = False
        self.is_paused = False
        self.current_index = 0

    def seek(self, target_index: int) -> bool:
        """Seek to a specific record row index."""
        if 0 <= target_index < len(self.df):
            self.current_index = target_index
            return True
        return False

    def set_speed(self, multiplier: float) -> None:
        """Update playback speed multiplier (0.1x to 100.0x)."""
        self.speed_multiplier = max(0.1, min(100.0, float(multiplier)))

    def set_message_callback(self, callback: Callable[[TelemetryMessage], None]) -> None:
        self._on_message_callback = callback

    def step(self) -> Optional[TelemetryMessage]:
        """
        Retrieves the next record as a TelemetryMessage and advances position by 1.
        Returns None if dataset is empty or end of replay reached.
        """
        if self.df.empty or self.current_index >= len(self.df):
            self.is_playing = False
            return None

        row = self.df.iloc[self.current_index].to_dict()
        idx = self.current_index
        self.current_index += 1

        # Extract timestamp or default to synthetic sequence time
        ts = float(row.get("timestamp_s", row.get("timestamp", idx * 0.1)))

        # Clean payload (remove timestamp from channels if present)
        payload = {k: v for k, v in row.items() if k not in ["timestamp_s", "timestamp", "engine_id", "source_mode"]}

        msg = TelemetryMessage(
            message_id=f"REC_{self.engine_id}_{idx:06d}",
            source_id="HISTORICAL_REPLAY",
            source_mode="recorded",
            timestamp=ts,
            payload=payload,
            engine_id=str(row.get("engine_id", self.engine_id)),
            sequence_number=idx,
            provenance_metadata={
                "dataset_source": self.source_path or "in_memory_dataframe",
                "original_index": idx,
                "is_recorded": True,
                "speed_multiplier": self.speed_multiplier,
            },
        )

        if self._on_message_callback:
            self._on_message_callback(msg)

        return msg

    def get_progress_info(self) -> Dict[str, Any]:
        """Returns current playback progress."""
        progress_pct = (self.current_index / len(self.df) * 100.0) if len(self.df) > 0 else 0.0
        return {
            "status": self.status,
            "current_index": self.current_index,
            "total_records": len(self.df),
            "progress_percent": round(progress_pct, 2),
            "speed_multiplier": self.speed_multiplier,
            "source_path": self.source_path,
            "engine_id": self.engine_id,
        }
