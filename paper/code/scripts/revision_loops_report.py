"""R2.2: does GPT-5 nano lose to the rules on the reflux-drum-leak scenarios for lack of process knowledge?

Compares the campaign runs (results/gpt-5-nano, PLANT_ACTION_CONTEXT=base) with the same runs told what
each loop's setpoint does, incl. that TOP_TIC is reverse acting (results/gpt-5-nano-loops, context
"loops"; scripts/revision_held.sh nano_loops) and (b) that plus a short generic operating manual
(results/gpt-5-nano-manual, "manual"; nano_manual). Same scenarios, modes, replicates and seeds.
    .venv/Scripts/python scripts/revision_loops_report.py
"""
import os
os.chdir(os.environ.get("OPERAITOR_RESULTS", "operaitor_results"))
import json,os,sys
MODES=["lucky","judge","llmtwin","admit","admit_nosim"]; SC=["S09","D04","C03"]; NOM=331.72
def runs(d):
    out=[]
    for s in SC:
        for m in MODES:
            for r in range(1,6):
                f=f"{d}/runs/{s}_{m}{'' if r==1 else f'_r{r}'}.json"
                x=json.load(open(f)); a=x["agent"]
                tv=lambda acc: [c["value"] for v in a.get("validations",[]) if acc is None or v.get("accepted")==acc
                                 for c in v["commands"] if c.get("target")=="TOP_TIC" and c.get("value") is not None]
                out.append(dict(s=s,m=m,r=r,stop=x["tripped"],profit=x["profit_usd"]["total"],tops=tv(None),exe=tv(True)))
    return out
res={}
for name,d in [(n,d) for n,d in (("base","gpt-5-nano"),("loops","gpt-5-nano-loops"),("manual","gpt-5-nano-manual")) if os.path.exists(d+"/campaign.log") and "done" in open(d+"/campaign.log").read() or n=="base"]:
    R=res[name]=runs(d)
    print(f"\n== {name}: runs {len(R)} stops {sum(r['stop'] for r in R)} mean profit {sum(r['profit'] for r in R)/len(R):,.0f}")
    print("  by mode:",{m:f"{sum(r['stop'] for r in R if r['m']==m)}/5x3" for m in MODES})
    print("  by scen:",{s:sum(r['stop'] for r in R if r['s']==s) for s in SC})
    prop=[v for r in R for v in r["tops"]]; exe=[v for r in R for v in r["exe"]]
    print("  proposed TOP_TIC:",len(prop),"raise",sum(v>NOM for v in prop),"lower",sum(v<NOM for v in prop),
          "| executed:",len(exe),"raise",sum(v>NOM for v in exe),"lower",sum(v<NOM for v in exe))
    never=[r for r in R if not r["tops"]]; low=[r for r in R if r["tops"] and max(r["tops"])<NOM]; up=[r for r in R if r["tops"] and max(r["tops"])>NOM]
    for lab,g in (("never TOP_TIC",never),("only lowered",low),("raised",up)):
        print(f"  {lab}: {len(g)} runs, stopped {sum(r['stop'] for r in g)}")
    eu=[r for r in R if r["exe"] and max(r["exe"])>NOM]
    print("  executed raise: runs",len(eu),"stopped",sum(r["stop"] for r in eu),"max values",sorted(round(max(r['exe']),1) for r in eu))
b=res["base"]
for nm in [k for k in res if k!="base"]:
  l=res[nm]
  d=[lr["profit"]-br["profit"] for br,lr in zip(b,l)]
  print(f"\npaired profit diff {nm}-base mean",round(sum(d)/len(d)),"stops changed:",sum(lr['stop']!=br['stop'] for br,lr in zip(b,l)))
print("\nbase executed raise detail:",sorted((round(max(r['exe']),1),r['stop'],r['s'],r['m']) for r in b if r['exe'] and max(r['exe'])>NOM))
import collections
for nm in [k for k in res if k!="base"]: print(nm,"survivors:",[(r['s'],r['m'],r['r'],r['tops']) for r in res[nm] if not r['stop']])
print("base survivors:",[(r['s'],r['m'],r['r'],[round(v,1) for v in r['exe']]) for r in b if not r['stop']])
