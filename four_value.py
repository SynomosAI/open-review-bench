def judge(identity,scope,revoked,fresh):
    if revoked: return "REFUSE"
    if not identity or not scope: return "NOT EVALUABLE"
    if not fresh: return "STALE"
    return "ALLOW"
