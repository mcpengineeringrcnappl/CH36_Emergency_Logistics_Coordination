"""Chapter 36 domain computation; owned by this backend."""
import hashlib
import ipaddress
import json
import re
import statistics
import time
from collections import deque
from datetime import datetime, timezone
from urllib.parse import urlsplit
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jsonschema import Draft202012Validator

def result(summary, facts, allowed=True, patch=None):
    return {'allowed': bool(allowed), 'summary': summary, 'facts': facts, 'proposed_patch': patch or {}}

def evaluate(record, parameters):
    data = record['data']
    available = [item for item in data['resources'] if item['available']]
    permitted = bool(available) and parameters.get('commander_confirmed', False)
    return result('Synthetic resource handoff staged for human command authority; no dispatch executed.', {'incident': data['incident'], 'available_resources': available, 'dependencies': data['dependencies'], 'handoff_state': 'review_required', 'escalation_after_seconds': 120, 'actual_dispatch': False}, permitted, {'handoff': 'reviewed'})
