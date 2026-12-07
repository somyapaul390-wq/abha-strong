# Triage Logic

ABHA Strong ranks approved patients using a simple, transparent, deterministic formula.

## Formula

```
triage_score = (severity * 100) + age_modifier

age_modifier = 100  if age < 12 or age > 65
             = 0    otherwise
```

## Inputs

| Field | Values | Meaning |
|---|---|---|
| `severity` | 1 | Routine |
| | 2 | Severe |
| | 3 | Critical |
| `age` | integer | Patients under 12 (pediatric) or over 65 (geriatric) are treated as higher risk and receive +100 |

Score range: **100** (adult, routine) to **400** (critical pediatric or geriatric).

## Queue Ordering

```sql
SELECT * FROM queue
WHERE status = 'approved'
ORDER BY triage_score DESC, id ASC;
```

1. **Highest `triage_score` first.**
2. **Ties are broken by `id` ascending** (first approved, first served), which keeps the queue fair.

## Worked Examples

| Patient | Age | Severity | Calculation | Score |
|---|---|---|---|---|
| Critical child | 6 | 3 | 300 + 100 | **400** |
| Severe elder | 71 | 2 | 200 + 100 | **300** |
| Critical adult | 34 | 3 | 300 + 0 | **300** |
| Routine child | 8 | 1 | 100 + 100 | **200** |
| Routine adult | 34 | 1 | 100 + 0 | **100** |

Note that the "Severe elder" and "Critical adult" tie at 300, so the one approved earlier is served first.

## Design Rationale

- **Severity dominates:** each severity level is worth 100 points, the same as the age modifier.
- **Vulnerable groups get a boost:** children and the elderly are prioritized within the same clinical severity.
- **Explainable:** every position in the queue can be reproduced by hand, with no black-box model.
- **Human-verified inputs:** scores are computed only after a Physician Assistant approves the extracted data.