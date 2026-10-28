from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

V3_VOICES = frozenset(
    (
        "Avinash Shivani Lakshmi Kalpana Shubham Prakash Devansh Yashraj Chetana Vasudha Riyaa Tarika Harshad"
    ).split()
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    gnani_mock: bool = True
    gnani_api_key: str = Field(default="", repr=False)
    gnani_base_url: str = "https://api.vachana.ai"
    stt_language: str = "hi-IN"
    stt_dual_pass: bool = False
    stt_boost_score: float = 1.0
    tts_model: str = "timbre-v3.0"
    tts_voice: str = "Shivani"
    tts_language: str = "hi-IN"
    tts_container: str = "wav"
    confirm_by_voice: bool = True
    credit_call_budget: int = Field(default=0, ge=0)
    profile_daily_limit: int = Field(default=60, ge=1)
    utterance_retry_limit: int = Field(default=2, ge=0, le=10)
    profile_daily_retry_limit: int = Field(default=20, ge=0, le=1000)
    data_dir: Path = Path("data")
    db_url: str = "sqlite:///./data/hisaab.db"
    allowed_origins: str = "http://localhost:5173"
    demo_access_code: str = Field(default="", repr=False)
    audio_retention_days: int = Field(default=30, ge=1)
    llm_provider: str = "none"
    mock_manifest: Path = Path("backend/tests/fixtures/stt.json")

    @model_validator(mode="after")
    def validate_config(self):
        if self.tts_model != "timbre-v3.0" or self.tts_voice not in V3_VOICES:
            raise ValueError("Hisaab requires a Timbre v3.0 voice from the verified catalog")
        if self.tts_container not in {"wav", "mp3"}:
            raise ValueError("TTS_CONTAINER must be wav or mp3")
        if self.stt_boost_score not in {0, 0.5, 1, 1.5, 2}:
            raise ValueError("Unsupported STT_BOOST_SCORE")
        if not self.gnani_mock and not self.gnani_api_key:
            raise ValueError("GNANI_API_KEY is required in live mode")
        if self.stt_dual_pass:
            raise ValueError("STT_DUAL_PASS requires cross-pass gating, which is not implemented yet")
        if self.llm_provider != "none":
            raise ValueError("LLM fallback is not implemented; use LLM_PROVIDER=none")
        return self
