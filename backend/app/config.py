from pathlib import Path

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.gnani.stt_contract import (
    ALLOWED_V25_BOOST_SCORES,
    DEFAULT_STT_MODEL,
    build_stt_form_data,
    validate_stt_language,
    validate_stt_model,
)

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
    stt_model: str = DEFAULT_STT_MODEL
    stt_language: str = "hi-IN"
    stt_dual_pass: bool = False
    stt_boost_score: float | None = 1.0
    stt_v25_boost_score: float = 1.0
    stt_topic: str = ""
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
    plausibility_min_rate_inr: int = Field(default=100, ge=1)
    plausibility_max_rate_inr: int = Field(default=3000, ge=1)
    plausibility_min_days: float = Field(default=0.5, ge=0.5)
    plausibility_max_days: float = Field(default=31.0, ge=0.5)
    plausibility_max_payment_inr: int = Field(default=100000, ge=1)
    duplicate_window_seconds: int = Field(default=600, ge=1)

    @field_validator(
        "plausibility_min_rate_inr",
        "plausibility_max_rate_inr",
        "plausibility_max_payment_inr",
        "duplicate_window_seconds",
        mode="before",
    )
    @classmethod
    def validate_integer_gate_bound(cls, value):
        if type(value) is int:
            return value
        if isinstance(value, str):
            stripped = value.strip()
            digits = stripped[1:] if stripped.startswith(("+", "-")) else stripped
            if digits and digits.isascii() and digits.isdigit():
                return int(stripped)
        raise ValueError("Gate integer bounds require integers or decimal integer strings")

    @field_validator("plausibility_min_days", "plausibility_max_days", mode="before")
    @classmethod
    def validate_day_gate_bound(cls, value):
        if isinstance(value, bool):
            raise ValueError("Gate duration bounds cannot be booleans")
        return value

    def gate_policy(self):
        from app.ledger.gates import GatePolicy

        return GatePolicy(
            min_rate_inr=self.plausibility_min_rate_inr,
            max_rate_inr=self.plausibility_max_rate_inr,
            min_days=self.plausibility_min_days,
            max_days=self.plausibility_max_days,
            max_payment_inr=self.plausibility_max_payment_inr,
            duplicate_window_seconds=self.duplicate_window_seconds,
        )

    def effective_v25_boost_score(self) -> float:
        if "stt_boost_score" in self.model_fields_set and self.stt_boost_score is not None:
            return self.stt_boost_score
        if "stt_boost_score" in self.model_fields_set and self.stt_boost_score is None:
            raise ValueError("Unsupported STT_BOOST_SCORE")
        return self.stt_v25_boost_score

    def model_copy_for_stt(self, model: str, *, topic: str | None = None) -> "Settings":
        """Copy settings for a model, preserving explicit configuration."""
        copy = self.model_copy(deep=True)
        copy.stt_model = validate_stt_model(model)
        if topic is not None:
            copy.stt_topic = topic
        copy.validate_config()
        return copy

    @model_validator(mode="after")
    def validate_config(self):
        if self.tts_model != "timbre-v3.0" or self.tts_voice not in V3_VOICES:
            raise ValueError("Hisaab requires a Timbre v3.0 voice from the verified catalog")
        if self.tts_container not in {"wav", "mp3"}:
            raise ValueError("TTS_CONTAINER must be wav or mp3")
        self.stt_model = validate_stt_model(self.stt_model)
        self.stt_language = validate_stt_language(self.stt_language)
        if (
            self.stt_v25_boost_score is None
            or isinstance(self.stt_v25_boost_score, bool)
            or self.stt_v25_boost_score not in ALLOWED_V25_BOOST_SCORES
        ):
            raise ValueError("Unsupported STT_V25_BOOST_SCORE")
        boost_explicit = "stt_boost_score" in self.model_fields_set and self.stt_boost_score is not None
        if self.stt_model == DEFAULT_STT_MODEL:
            v25_boost = self.effective_v25_boost_score()
            if v25_boost is None or isinstance(v25_boost, bool) or v25_boost not in ALLOWED_V25_BOOST_SCORES:
                raise ValueError("Unsupported STT_BOOST_SCORE")
        elif boost_explicit:
            raise ValueError("Prisma v3.0 ignores bias_score; do not set STT_BOOST_SCORE with prisma-v3.0")
        build_stt_form_data(
            model=self.stt_model,
            language_code=self.stt_language,
            mode="verbatim",
            boost_score=self.effective_v25_boost_score() if self.stt_model == DEFAULT_STT_MODEL else None,
            boost_score_explicit=boost_explicit,
            topic=self.stt_topic,
        )
        if not self.gnani_mock and not self.gnani_api_key:
            raise ValueError("GNANI_API_KEY is required in live mode")
        if self.stt_dual_pass:
            raise ValueError("STT_DUAL_PASS requires cross-pass gating, which is not implemented yet")
        if self.llm_provider != "none":
            raise ValueError("LLM fallback is not implemented; use LLM_PROVIDER=none")
        self.gate_policy()
        return self
