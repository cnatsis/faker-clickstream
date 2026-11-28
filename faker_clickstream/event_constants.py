# Derived, read-only views of the Event catalog, kept for backward compatibility.
# Edit events in event_catalog.py, not here.
from faker_clickstream.event_catalog import CATALOG, as_dict

events = [e.name for e in CATALOG]

weighted_events = [as_dict(e) for e in CATALOG]

channel = [
    "Organic search",
    "Direct",
    "Social media",
    "Referral",
    "Other"
]
