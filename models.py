from dataclasses import dataclass, field

@dataclass
class RoundResult:
    round_num: int
    output_a: str
    output_b: str
    parallax: str

@dataclass
class AnalysisResult:
    event: str
    logic_a: str
    logic_b: str
    rounds: list[RoundResult] = field(default_factory=list)
    converged_at: int | None = None
    context: str = ""

    @property
    def final_parallax(self) -> str:
        return self.rounds[-1].parallax
