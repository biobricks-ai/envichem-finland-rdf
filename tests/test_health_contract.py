import json
from pathlib import Path
def test_contract():
 r=Path(__file__).parents[1];review=json.loads((r/'reports/source-review.json').read_text());assert review['license']=='CC BY 4.0';assert 'unspecified' in review['evidence_separation']['bare_values'];assert json.loads((r/'health/ontology-policy.json').read_text())['min_score']>=80
