from dataclasses import dataclass, asdict


@dataclass
class TestResult:
    test_id: str
    name: str
    status: str
    duration_sec: float
    message: str
    screenshot: str
    started_at: str
    finished_at: str

    def to_dict(self) -> dict:
        return asdict(self)
