"""
District voting record representation.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class DistrictVotingRecord:
    """Represents voting history and characteristics of a district."""
    district: str
    incumbent: str
    expected_lean: float

    @property
    def state(self) -> str:
        """Extract state from district name."""
        return self.district.split("-")[0]

    @property
    def lean(self) -> float:
        """District partisan lean (positive = Republican). Alias for expected_lean."""
        return self.expected_lean
    
    @property
    def direction(self) -> str:
        """Get political direction of the district."""
        return "right" if self.lean > 0 else "left"
    
    def __str__(self) -> str:
        """String representation of the district."""
        return f"{self.district:5s} {self.incumbent:30s} {self.lean:6.2f}"
    
    @staticmethod
    def create_dummy(lean: float = 0.0, district_name: str = "TEST-00") -> "DistrictVotingRecord":
        """Create a dummy district voting record with specified lean.
        
        Args:
            lean: The expected lean of the district (positive = Republican, negative = Democratic)
            district_name: Name of the district (default: "TEST-00")
        
        Returns:
            A DistrictVotingRecord with the specified lean
        """
        return DistrictVotingRecord(
            district=district_name,
            incumbent="Test Incumbent",
            expected_lean=lean,
        )