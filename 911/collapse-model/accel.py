import math
g=9.81;h=3.7
def pos_at(n_above,f,T):
    M=n_above;v=0;t=0;d=0;a=g*(1-f)
    while True:
        v2=math.sqrt(v*v+2*a*h); dt=(v2-v)/a
        if t+dt>=T:
            tau=T-t; return d+v*tau+0.5*a*tau*tau
        t+=dt; d+=h; v=v2*M/(M+1); M+=1
for f in [0,0.1,0.2,0.3]:
    T=4.0; d=pos_at(12,f,T); print(f, round(2*d/T**2/g,2),'g avg over first',T,'s')
