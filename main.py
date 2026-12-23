"""Un comando: python main.py [--instance ruta.json] [--replicas 5] [--quick]."""
import argparse,csv,json,statistics,time,tracemalloc,math,platform,sys,os
from pathlib import Path
from core.model import Instance,validate_solution,pareto_filter
from core.metrics import scales_by_instance,norm_points,hv3d,diversity
from exact_bb.solver import solve as solve_bb
from geo_heuristic.solver import solve as solve_geo
from metaheuristic.solver import solve as solve_sa
from generate_instances import generate

ROOT=Path(__file__).resolve().parent

def solution_dict(s):
    return {'order':s.order,'route':s.route,'distance':round(s.distance,8),'risk':round(s.risk,8),
           'recharges':s.recharges,'energy_remaining':round(s.energy_remaining,8)}

def run(paths,reps=5,quick=False):
    (ROOT/'results'/'pareto').mkdir(parents=True,exist_ok=True)
    (ROOT/'figures').mkdir(parents=True,exist_ok=True)
    times=[];summary=[];all_instances={}
    techs=['Branch-and-Bound','Geométrico','Simulated annealing']
    for file in paths:
        prep_begin=time.perf_counter();inst=Instance.load(file);prep_time=time.perf_counter()-prep_begin
        print(f'Instancia N={inst.n}: preprocesamiento geometría {prep_time:.2f}s',flush=True)
        record={};combined=[]
        for tech in techs:
            runs=[]
            for i in range(reps):
                seed=20261120 +1000*inst.n + i*37
                limit=({10:1100,15:850,20:600,25:450}.get(inst.n,450))
                steps=600+36*inst.n
                if quick:limit=max(30,limit//10);steps=max(50,steps//10)
                tracemalloc.start()
                before=time.perf_counter()
                details={}
                if tech=='Branch-and-Bound':front,details=solve_bb(inst,seed=seed,node_limit=limit)
                elif tech=='Geométrico':front=solve_geo(inst,seed=seed,trials=25+inst.n)
                else:front=solve_sa(inst,seed=seed,steps=steps)
                elapsed=time.perf_counter()-before
                peak=tracemalloc.get_traced_memory()[1]/(1024*1024)
                tracemalloc.stop()
                for s in front:
                    if not validate_solution(inst,s):raise AssertionError(f'Ruta no factible: {tech} N={inst.n} {s}')
                runs.append((front,elapsed,peak,details))
                times.append({'n':inst.n,'algorithm':tech,'replica':i+1,'seconds':elapsed,
                              'peak_mib':peak,'front_size':len(front),'complete':details.get('complete',''),
                              'nodes':details.get('nodes','')})
                out=ROOT/'results'/'pareto'/f'N{inst.n}_{tech.replace("-","_").replace(" ","_")}_rep{i+1}.json'
                with open(out,'w',encoding='utf-8') as f:json.dump([solution_dict(s) for s in front],f,indent=2)
                print(f'  {tech:20} réplica {i+1}: {elapsed:.3f}s, {peak:.2f} MiB, Pareto {len(front)}',flush=True)
            record[tech]=runs
            combined.extend([s for front,_,_,_ in runs for s in front])
        lo,scale=scales_by_instance([[s] for s in combined])
        all_instances[inst.n]={'records':record,'lo':lo,'scale':scale,'prep_seconds':prep_time}
        for tech,runs in record.items():
            hvs=[hv3d(norm_points(front,lo,scale)) for front,_,_,_ in runs]
            divs=[diversity(norm_points(front,lo,scale)) for front,_,_,_ in runs]
            durations=[t for _,t,_,_ in runs];peaks=[p for _,_,p,_ in runs]
            summary.append({'n':inst.n,'algorithm':tech,'time_mean_s':statistics.mean(durations),
                 'time_sd_s':statistics.stdev(durations) if reps>1 else 0,
                 'peak_memory_mean_mib':statistics.mean(peaks),'peak_memory_max_mib':max(peaks),
                 'hv_mean':statistics.mean(hvs),'hv_sd':statistics.stdev(hvs) if reps>1 else 0,
                 'diversity_mean':statistics.mean(divs),'front_mean_size':statistics.mean(len(front) for front,_,_,_ in runs),
                 'bb_complete_runs':sum(1 for _,_,_,d in runs if d.get('complete',False)) if tech=='Branch-and-Bound' else '',
                 'preprocessing_s':prep_time})
    with open(ROOT/'results'/'replicas.csv','w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(times[0]));w.writeheader();w.writerows(times)
    with open(ROOT/'results'/'resumen.csv','w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    cfg={'python':sys.version.split()[0], 'system':platform.platform(),'processor':platform.processor(),
         'repetitions':reps,'quick':quick,'seeds':'20261120 + 1000*N + 37*i',
         'timing':'perf_counter; excludes common geometric preprocessing',
         'memory':'peak Python allocations tracemalloc; excludes prepared common graph',
         'hypervolume':'3D exact union; common normalization by instance; reference (1.10,1.10,1.10)',
         'diversity':'mean nearest-neighbor distance, 3D normalized objectives',
         'bb_limits':{'10':1100,'15':850,'20':600,'25':450}}
    (ROOT/'results'/'metadata.json').write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf-8')
    try: draw_plots(summary,all_instances)
    except ImportError:
        print('Falta matplotlib: instale requirements.txt para generar figuras.',flush=True)
    print('Finalizado. CSV y figuras en results/ y figures/.',flush=True)
    return summary

def draw_plots(rows,info):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    styles={'Branch-and-Bound':('o','#23485f'),'Geométrico':('s','#169e96'),'Simulated annealing':('^','#ef8d32')}
    chartdata=[('time_mean_s','Tiempo medio por tamaño','Tiempo medio (s)','01_tiempo_log.png',True),
               ('hv_mean','Hipervolumen dominado (3 objetivos)','Hipervolumen normalizado','02_hipervolumen.png',False),
               ('diversity_mean','Diversidad del frente de Pareto','Distancia media al vecino (normalizada)','03_diversidad.png',False)]
    for k,title,ylabel,filename,log in chartdata:
        fig,ax=plt.subplots(figsize=(7.5,3.25))
        for tech,(marker,color) in styles.items():
            subset=sorted((x for x in rows if x['algorithm']==tech),key=lambda x:x['n'])
            ax.plot([r['n'] for r in subset],[r[k] for r in subset],marker=marker,linewidth=2,color=color,label=tech)
        if log:ax.set_yscale('log')
        ax.set_title(title,fontsize=12);ax.set_xlabel('Número de destinos N');ax.set_ylabel(ylabel)
        ax.grid(alpha=.23);ax.legend(fontsize=8,loc='best');ax.set_xticks(sorted(info))
        fig.tight_layout();fig.savefig(ROOT/'figures'/filename,dpi=210);plt.close(fig)
    highest=max(info);dat=info[highest];fig,ax=plt.subplots(figsize=(7.5,4))
    for tech,(marker,color) in styles.items():
        front=pareto_filter([s for f,_,_,_ in dat['records'][tech] for s in f])
        if front:
            ax.scatter([s.distance for s in front],[s.risk for s in front],s=[26+4*s.recharges for s in front],
                       alpha=.75,marker=marker,c=color,label=tech,edgecolors='none')
    ax.set_xlabel('Distancia');ax.set_ylabel('Riesgo acumulado');ax.set_title(f'Frentes aproximados en N={highest}: tamaño = recargas')
    ax.grid(alpha=.2);ax.legend(fontsize=8);fig.tight_layout();fig.savefig(ROOT/'figures'/'04_pareto_N25.png',dpi=210);plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--instance',type=Path,help='Ruta de un JSON; sin opción ejecuta las cuatro instancias.')
    p.add_argument('--replicas',type=int,default=5)
    p.add_argument('--quick',action='store_true',help='Modo de comprobación, NO válido para informe de cinco réplicas.')
    args=p.parse_args()
    if args.replicas<1:raise ValueError('Número de réplicas inválido')
    if not args.instance:generate()
    paths=[args.instance] if args.instance else [ROOT/'instances'/f'instancia_N{n}.json' for n in (10,15,20,25)]
    run(paths,args.replicas,args.quick)
