import math
g=9.81; h=3.7
def run(n_above,n_below,f):
    # f = column resistance as fraction of moving weight (0 = no columns)
    M=n_above; v=0.0; t=0.0
    a=g*(1-f)
    for i in range(n_below):
        # fall one storey
        if a<=0 and v==0: return None
        disc=v*v+2*a*h
        if disc<0: return None
        v2=math.sqrt(disc)
        t+= (v2-v)/a if a!=0 else h/v
        v=v2
        # inelastic pick-up of next floor
        v=v*M/(M+1); M+=1
    return t
for name,above,below in [("WTC1",12,98),("WTC2",30,80)]:
    ff=math.sqrt(2*below*h/g)
    print(name,"free fall",round(ff,1))
    for f in [0,0.2,0.4,0.6]:
        r=run(above,below,f)
        print("  f=",f, None if r is None else round(r,1))
