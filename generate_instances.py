"""Dataset sintético reproducible: cuatro tamaños y tres zonas no-fly."""
import json,random,math
from pathlib import Path
from core.geometry import inside_poly

POLYS=[[[23,27],[39,27],[39,43],[23,43]],[[59,24],[76,24],[76,39],[59,39]],[[56,59],[73,59],[73,75],[56,75]]]
SENSITIVE=[{'center':[46,18],'radius':12,'severity':1.8},
           {'center':[18,62],'radius':14,'severity':1.5},
           {'center':[83,56],'radius':11,'severity':2.0}]

def generate():
    base=Path(__file__).parent/'instances';base.mkdir(exist_ok=True)
    for n in (10,15,20,25):
        rng=random.Random(20261120+n);points=[]
        while len(points)<n:
            p=[round(rng.uniform(7,93),3),round(rng.uniform(7,93),3)]
            if any(inside_poly(p,poly) for poly in POLYS):continue
            if min(math.dist(p,q) for q in [[50,50]]+points)<5:continue
            if any(min(math.dist(p,q) for q in poly)<1.0 for poly in POLYS):continue
            points.append(p)
        dataset={'name':f'urbano_N{n}','n':n,'units':'distancia u, riesgo ponderado u, energía u',
          'hub':[50,50],'destinations':points,
          'chargers':[[13,14],[88,14],[87,88],[13,88],[49,88]],
          'battery_capacity':130.0,'no_fly':POLYS,'sensitive_zones':SENSITIVE,
          'note':'Escenario sintético; los corredores rodean los polígonos sin tocarlos.'}
        with open(base/f'instancia_N{n}.json','w',encoding='utf-8') as fh:json.dump(dataset,fh,indent=2,ensure_ascii=False)
if __name__=='__main__':generate()
