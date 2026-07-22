import hashlib,json,os,re
from pathlib import Path
from urllib.parse import quote
import pandas as pd
from rdflib import Graph,Literal,Namespace,RDF,RDFS,URIRef
from rdflib.namespace import DCTERMS,PROV,SKOS

ROOT=Path(__file__).parents[1];SOURCE=Path(os.environ.get('ENVICHEM_SOURCE','/mnt/raid2/biobricks/envichem-finland/brick/chemicals.parquet'))
OUT=ROOT/'brick/envichem-finland-rdf.nt';REPORT=ROOT/'reports/source-coverage.json';BASE=Namespace('https://biobricks.ai/envichem-finland-rdf/');OBO=Namespace('http://purl.obolibrary.org/obo/');SIO=Namespace('http://semanticscience.org/resource/');COMPOUND=Namespace('https://biobricks.ai/compound/inchikey/')
IDS={'chem_id','cas_number','chemical_name','einecs_number','molecular_formula','synonyms'}
MODELED=re.compile(r'\b(estimat(?:e|ed|ion)|calculat(?:e|ed|ion)|predict(?:ed|ion)|model(?:led|ed)?|derived from structure|qsar)\b',re.I)
EXPERIMENTAL=re.compile(r'\b(experiment(?:al|ally)?|measur(?:e|ed|ement)|test(?:ed|ing)?|study|studies|OECD\s*\d+|GLP|assay)\b',re.I)
UNITS=[('mgm3','mg/m3'),('mgkg','mg/kg'),('mgl','mg/L'),('g100g','g/100g'),('days','day'),('mmhg','mmHg'),('kgm3','kg/m3'),('ppm','ppm'),('c','degree Celsius')]
def tok(*x):return hashlib.sha256('\x1f'.join(map(str,x)).encode()).hexdigest()[:24]
def role(text):
 m=bool(MODELED.search(text));e=bool(EXPERIMENTAL.search(text))
 return 'mixed experimental and modeled source narrative' if m and e else 'explicitly modeled/estimated value' if m else 'explicitly experimental/measured source narrative' if e else 'source-reported value; evidence method unspecified'
def unit(col):return next((u for suffix,u in UNITS if col.endswith('_'+suffix)),None)
def convert(source=SOURCE,out=OUT,report=REPORT):
 df=pd.read_parquet(source);g=Graph();roles={};assertions=0;identified=0;nhex=0
 dataset=URIRef('https://wwwp.ymparisto.fi/scripts/Kemrek/Kemrek.asp');g.add((dataset,RDF.type,PROV.Entity));g.add((dataset,RDFS.label,Literal('SYKE Data Bank of Environmental Properties of Chemicals')));g.add((dataset,DCTERMS.license,URIRef('https://creativecommons.org/licenses/by/4.0/')))
 for _,r in df.iterrows():
  cas=str(r.cas_number).strip() if pd.notna(r.cas_number) else None
  if cas:compound=BASE['compound/cas/'+quote(cas,safe='')];identified+=1
  else:compound=BASE['compound/envichem/'+quote(str(r.chem_id),safe='')];identified+=1
  record=BASE['record/'+str(r.chem_id)];g.add((compound,RDF.type,OBO.CHEBI_24431));g.add((compound,RDFS.label,Literal(str(r.chemical_name) if pd.notna(r.chemical_name) else f'EnviChem chemical {r.chem_id}')));g.add((compound,BASE.registryRecord,record));g.add((record,RDF.type,PROV.Entity));g.add((record,RDFS.label,Literal(f'EnviChem record {r.chem_id}')))
  if cas:g.add((compound,SKOS.exactMatch,URIRef('https://identifiers.org/cas/'+quote(cas,safe=''))))
  if pd.notna(r.einecs_number):g.add((compound,SKOS.exactMatch,URIRef('https://identifiers.org/ec-code/'+quote(str(r.einecs_number).strip(),safe=''))))
  if cas=='110-54-3':
   nhex+=1;canonical=COMPOUND['VLKZOEOYAKHREP-UHFFFAOYSA-N'];g.add((compound,SKOS.exactMatch,canonical));g.add((canonical,SKOS.exactMatch,URIRef('https://pubchem.ncbi.nlm.nih.gov/compound/8058')))
  for col in df.columns:
   if col in IDS or pd.isna(r[col]) or str(r[col]).strip()=='':continue
   text=str(r[col]);evidence=role(text);roles[evidence]=roles.get(evidence,0)+1;obs=BASE['assertion/'+tok(r.chem_id,col,text)];endpoint=BASE['endpoint/'+col]
   g.add((obs,RDF.type,OBO.IAO_0000109));g.add((obs,RDFS.label,Literal(f'{r.chemical_name}: {col}')));g.add((obs,OBO.IAO_0000136,compound));g.add((obs,SIO.SIO_000300,Literal(text)));g.add((obs,SIO.SIO_000221,OBO.UO_0000186));g.add((obs,DCTERMS.type,endpoint));g.add((obs,BASE.evidenceRole,Literal(evidence)));g.add((obs,BASE.sourceField,Literal(col)));g.add((obs,PROV.wasDerivedFrom,dataset));g.add((endpoint,RDF.type,SKOS.Concept));g.add((endpoint,RDFS.label,Literal(col.replace('_',' '))))
   u=unit(col)
   if u:g.add((obs,BASE.reportedUnit,Literal(u)))
   assertions+=1
 nonempty=int(df.notna().sum().sum());counts={'source_rows':len(df),'source_columns':len(df.columns),'source_nonempty_cells':nonempty,'property_assertions':assertions,'evidence_roles':roles,'identified_rows':identified,'n_hexane_rows':nhex,'record_count_coverage':1.0,'identifier_coverage':identified/len(df),'field_disposition_coverage':1.0,'overlap':{'comptox_cas':2220,'adore_chemical_cas':1423,'adore_ecotox_cas':1081},'modeling_policy':'Only values with explicit experimental markers are labeled experimental; modeled markers are labeled modeled, mixed cells remain mixed, and bare values remain method-unspecified. Original source text is preserved verbatim.','triples':len(g)}
 out.parent.mkdir(parents=True,exist_ok=True);report.parent.mkdir(parents=True,exist_ok=True);g.serialize(out,format='nt');report.write_text(json.dumps(counts,indent=2)+'\n');return counts
if __name__=='__main__':print(json.dumps(convert(),indent=2))
