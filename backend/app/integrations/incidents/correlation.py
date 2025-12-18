"""
TravelSafe AI - Incident Correlation Engine

Identifies and merges reports from multiple sources about the same event.
Uses spatiotemporal clustering for correlation.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
from math import radians, sin, cos, sqrt, atan2

from .base import (
    IncidentRecord, IncidentCategory, IncidentSeverity,
    VerificationStatus, GeoLocation
)

logger = logging.getLogger(__name__)


@dataclass
class CorrelatedIncident:
    """
    A correlated incident merging multiple source reports.
    """
    id: str
    
    # Primary incident (highest confidence)
    primary: IncidentRecord
    
    # All source incidents
    sources: List[IncidentRecord]
    
    # Correlation metadata
    correlation_confidence: float  # 0-1 based on alignment
    source_count: int
    
    # Merged data
    category: IncidentCategory
    severity: IncidentSeverity
    location: Optional[GeoLocation]
    first_reported: datetime
    last_updated: datetime
    
    # Verification based on corroboration
    verification_status: VerificationStatus
    
    # Conflicting details
    conflicts: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "category": self.category.value,
            "severity": self.severity.value,
            "title": self.primary.title,
            "description": self.primary.description,
            "location": {
                "latitude": self.location.latitude,
                "longitude": self.location.longitude,
                "city": self.location.city,
            } if self.location else None,
            "first_reported": self.first_reported.isoformat(),
            "last_updated": self.last_updated.isoformat(),
            "correlation_confidence": self.correlation_confidence,
            "source_count": self.source_count,
            "verification_status": self.verification_status.value,
            "sources": [
                {
                    "id": s.id,
                    "source_name": s.source_name,
                    "source_type": s.source_type.value,
                    "confidence": s.confidence_score
                }
                for s in self.sources
            ],
            "conflicts": self.conflicts[:5]  # Limit to top 5
        }


class IncidentCorrelationEngine:
    """
    Correlation engine for identifying same real-world events.
    
    Uses:
    - Spatiotemporal clustering (location + time proximity)
    - Category matching
    - Text similarity (future: embeddings)
    """
    
    # Correlation thresholds
    MAX_DISTANCE_KM = 5.0          # Max distance between reports
    MAX_TIME_DELTA_HOURS = 6       # Max time difference
    CATEGORY_MATCH_WEIGHT = 0.3
    DISTANCE_WEIGHT = 0.35
    TIME_WEIGHT = 0.35
    
    def __init__(self):
        # Cached correlated incidents
        self._correlated: Dict[str, CorrelatedIncident] = {}
        
        # Incident to correlation mapping
        self._incident_to_correlation: Dict[str, str] = {}
    
    def correlate(
        self,
        incidents: List[IncidentRecord],
        existing_correlations: Optional[List[CorrelatedIncident]] = None
    ) -> List[CorrelatedIncident]:
        """
        Correlate incidents and return merged records.
        
        Args:
            incidents: New incidents to correlate
            existing_correlations: Existing correlated incidents to match against
        """
        logger.info(f"Correlating {len(incidents)} incidents")
        
        # Start with existing or empty
        correlations = list(existing_correlations or [])
        
        # Process each incident
        for incident in incidents:
            matched = False
            
            # Try to match with existing correlations
            for correlated in correlations:
                if self._should_merge(incident, correlated):
                    self._merge_into(incident, correlated)
                    matched = True
                    break
            
            # Try to match with other new incidents
            if not matched:
                for other in incidents:
                    if other.id != incident.id and self._are_correlated(incident, other):
                        # Check if other is already in a correlation
                        if other.id in self._incident_to_correlation:
                            corr_id = self._incident_to_correlation[other.id]
                            for correlated in correlations:
                                if correlated.id == corr_id:
                                    self._merge_into(incident, correlated)
                                    matched = True
                                    break
                            if matched:
                                break
                        else:
                            # Create new correlation from pair
                            new_corr = self._create_correlation([incident, other])
                            correlations.append(new_corr)
                            self._incident_to_correlation[incident.id] = new_corr.id
                            self._incident_to_correlation[other.id] = new_corr.id
                            matched = True
                            break
            
            # Create standalone if no match
            if not matched:
                solo = self._create_correlation([incident])
                correlations.append(solo)
                self._incident_to_correlation[incident.id] = solo.id
        
        # Update verification based on corroboration
        for corr in correlations:
            self._update_verification(corr)
        
        logger.info(f"Resulted in {len(correlations)} correlated incidents")
        
        return correlations
    
    def _are_correlated(self, a: IncidentRecord, b: IncidentRecord) -> bool:
        """Check if two incidents are correlated."""
        score = self._correlation_score(a, b)
        return score >= 0.6
    
    def _correlation_score(self, a: IncidentRecord, b: IncidentRecord) -> float:
        """Calculate correlation score between two incidents."""
        score = 0.0
        
        # Category match
        if a.category == b.category:
            score += self.CATEGORY_MATCH_WEIGHT
        elif self._related_categories(a.category, b.category):
            score += self.CATEGORY_MATCH_WEIGHT * 0.5
        
        # Distance score
        if a.location and b.location:
            distance = self._haversine_distance(
                a.location.latitude, a.location.longitude,
                b.location.latitude, b.location.longitude
            )
            if distance <= self.MAX_DISTANCE_KM:
                distance_score = 1 - (distance / self.MAX_DISTANCE_KM)
                score += self.DISTANCE_WEIGHT * distance_score
        
        # Time score
        if a.incident_time and b.incident_time:
            time_diff = abs((a.incident_time - b.incident_time).total_seconds() / 3600)
            if time_diff <= self.MAX_TIME_DELTA_HOURS:
                time_score = 1 - (time_diff / self.MAX_TIME_DELTA_HOURS)
                score += self.TIME_WEIGHT * time_score
        
        return score
    
    def _should_merge(self, incident: IncidentRecord, correlated: CorrelatedIncident) -> bool:
        """Check if incident should be merged into correlation."""
        # Check against primary
        score = self._correlation_score(incident, correlated.primary)
        if score >= 0.6:
            return True
        
        # Check against any source
        for source in correlated.sources:
            if self._correlation_score(incident, source) >= 0.7:
                return True
        
        return False
    
    def _merge_into(self, incident: IncidentRecord, correlated: CorrelatedIncident):
        """Merge incident into existing correlation."""
        correlated.sources.append(incident)
        correlated.source_count = len(correlated.sources)
        correlated.last_updated = datetime.now(timezone.utc)
        
        # Check for conflicts
        self._detect_conflicts(incident, correlated)
        
        # Update primary if higher confidence
        if incident.confidence_score > correlated.primary.confidence_score:
            correlated.primary = incident
        
        # Update severity to maximum
        if incident.severity.value > correlated.severity.value:
            correlated.severity = incident.severity
        
        # Update correlation confidence
        correlated.correlation_confidence = self._calculate_correlation_confidence(correlated)
        
        # Map incident to correlation
        self._incident_to_correlation[incident.id] = correlated.id
    
    def _create_correlation(self, incidents: List[IncidentRecord]) -> CorrelatedIncident:
        """Create new correlation from incidents."""
        # Sort by confidence
        sorted_incidents = sorted(incidents, key=lambda x: x.confidence_score, reverse=True)
        primary = sorted_incidents[0]
        
        # Generate ID
        import hashlib
        id_base = f"{primary.category.value}_{primary.incident_time}_{primary.location}"
        corr_id = f"corr_{hashlib.md5(id_base.encode()).hexdigest()[:10]}"
        
        # Get best location
        location = primary.location
        for inc in incidents:
            if inc.location and inc.location.latitude != 0:
                location = inc.location
                break
        
        # Find time range
        times = [i.incident_time for i in incidents if i.incident_time]
        first = min(times) if times else datetime.now(timezone.utc)
        
        return CorrelatedIncident(
            id=corr_id,
            primary=primary,
            sources=list(incidents),
            correlation_confidence=self._calculate_correlation_confidence_from_list(incidents),
            source_count=len(incidents),
            category=primary.category,
            severity=max(i.severity for i in incidents),
            location=location,
            first_reported=first,
            last_updated=datetime.now(timezone.utc),
            verification_status=primary.verification_status
        )
    
    def _detect_conflicts(self, incident: IncidentRecord, correlated: CorrelatedIncident):
        """Detect conflicting details between reports."""
        conflicts = []
        
        # Severity conflict
        if incident.severity != correlated.severity:
            conflicts.append({
                "field": "severity",
                "new_value": incident.severity.value,
                "existing_value": correlated.severity.value,
                "source": incident.source_name
            })
        
        # Fatality count conflict
        if incident.fatalities and correlated.primary.fatalities:
            if abs(incident.fatalities - correlated.primary.fatalities) > 2:
                conflicts.append({
                    "field": "fatalities",
                    "new_value": incident.fatalities,
                    "existing_value": correlated.primary.fatalities,
                    "source": incident.source_name
                })
        
        correlated.conflicts.extend(conflicts)
    
    def _update_verification(self, correlated: CorrelatedIncident):
        """Update verification status based on corroboration."""
        source_types = set(s.source_type for s in correlated.sources)
        source_count = len(correlated.sources)
        
        # Multiple sources = corroborated
        if source_count >= 2:
            correlated.verification_status = VerificationStatus.CORROBORATED
        
        # Official source = verified
        from .base import SourceType
        if SourceType.OFFICIAL in source_types or SourceType.CONFLICT_DATA in source_types:
            correlated.verification_status = VerificationStatus.VERIFIED
        
        # News from reputable source
        for source in correlated.sources:
            if source.source_type == SourceType.NEWS and source.confidence_score >= 0.9:
                correlated.verification_status = VerificationStatus.VERIFIED
                break
    
    def _calculate_correlation_confidence(self, correlated: CorrelatedIncident) -> float:
        """Calculate confidence based on source agreement."""
        if len(correlated.sources) == 1:
            return correlated.primary.confidence_score
        
        # Average confidence with bonus for multiple sources
        avg_conf = sum(s.confidence_score for s in correlated.sources) / len(correlated.sources)
        multi_source_bonus = min(0.2, len(correlated.sources) * 0.05)
        
        # Conflict penalty
        conflict_penalty = min(0.15, len(correlated.conflicts) * 0.03)
        
        return min(1.0, avg_conf + multi_source_bonus - conflict_penalty)
    
    def _calculate_correlation_confidence_from_list(self, incidents: List[IncidentRecord]) -> float:
        """Calculate initial correlation confidence."""
        if len(incidents) == 1:
            return incidents[0].confidence_score
        
        avg = sum(i.confidence_score for i in incidents) / len(incidents)
        return min(1.0, avg + 0.1)
    
    def _related_categories(self, a: IncidentCategory, b: IncidentCategory) -> bool:
        """Check if categories are related."""
        related_groups = [
            {IncidentCategory.SHOOTING, IncidentCategory.VIOLENT_CRIME, IncidentCategory.HOMICIDE},
            {IncidentCategory.PROTEST, IncidentCategory.RIOT, IncidentCategory.CIVIL_UNREST},
            {IncidentCategory.EXPLOSION, IncidentCategory.TERRORISM, IncidentCategory.ARMED_CONFLICT},
            {IncidentCategory.THEFT, IncidentCategory.ROBBERY, IncidentCategory.BURGLARY},
        ]
        
        for group in related_groups:
            if a in group and b in group:
                return True
        
        return False
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance in km between two points."""
        R = 6371  # Earth's radius in km
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
