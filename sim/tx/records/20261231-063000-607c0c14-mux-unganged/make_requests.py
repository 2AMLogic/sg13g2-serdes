import json,sys
src,out=sys.argv[1],sys.argv[2]
d=json.load(open(f'{src}/w6.request.json'))
L='libs.tech/ngspice/models/corner%s.lib'
sec=lambda k,s:{"lib":L%k,"section":s}
cap={'res_bcs':'cap_bcs','res_typ':'cap_typ','res_wcs':'cap_wcs'}
d['corners']['process']=[{"name":f"{m}.{h}.{r}","sections":[sec('MOSlv',f'mos_{m}'),sec('HBT',f'hbt_{h}'),sec('CAP',cap[f'res_{r}']),sec('RES',f'res_{r}')]}
  for m in ('tt','ss','ff','sf','fs') for h in ('typ','bcs','wcs') for r in ('typ','bcs','wcs')]
deck=open(f'{src}/w6.sp').read()
for name,clk in (('trap',None),('sine',('sin(0.6 0.2 5e9)','sin(0.6 -0.2 5e9)'))):
    t=deck
    if clk:
        for old,new in (('Vckp ckp 0 pulse(0.4 0.8 0 20p 20p 80p 2e-10)','Vckp ckp 0 '+clk[0]),('Vckn ckn 0 pulse(0.8 0.4 0 20p 20p 80p 2e-10)','Vckn ckn 0 '+clk[1])):
            assert old in t; t=t.replace(old,new)
    open(f'{out}/{name}/w6.sp','w').write(t)
    json.dump(d,open(f'{out}/{name}/w6.request.json','w'),indent=1)
