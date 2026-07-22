from stages.convert import convert,role
from rdflib import Graph,URIRef
from rdflib.namespace import SKOS
def test_evidence_classifier_is_conservative():
 assert role('estimated from structure')=='explicitly modeled/estimated value'
 assert role('OECD 301 test measured')=='explicitly experimental/measured source narrative'
 assert role('4.2')=='source-reported value; evidence method unspecified'
 assert role('measured and estimated')=='mixed experimental and modeled source narrative'
def test_full_transform(tmp_path):
 c=convert(out=tmp_path/'x.nt',report=tmp_path/'r.json');assert c['source_rows']==2548 and c['property_assertions']==22858
 assert c['record_count_coverage']==c['identifier_coverage']==c['field_disposition_coverage']==1 and c['n_hexane_rows']==1
 g=Graph().parse(tmp_path/'x.nt',format='nt');hub=URIRef('https://biobricks.ai/compound/inchikey/VLKZOEOYAKHREP-UHFFFAOYSA-N');assert any(o==hub for o in g.objects(None,SKOS.exactMatch))
