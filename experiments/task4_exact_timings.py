"""Eight requested timing cells, increasing size; stop an instance on timeout."""
from src.loader import load_all
from experiments.run import cell,ground,OUT
from experiments.feasibility import save


def main():
    OUT.mkdir(parents=True,exist_ok=True); rows=[]
    for inst in [load_all()[0],load_all()[5]]:
        timeout=False
        for B in (4,6):
            for mult in (1,4096):
                q,info,key=cell(inst,B,'slack',mult)
                row=ground(q,info,key,1200,'earlier timeout on this instance' if timeout else None)
                rows.append(row); timeout=timeout or row['status']=='timelimit'; save(OUT/'exact_timings.json',rows)

if __name__=='__main__': main()
