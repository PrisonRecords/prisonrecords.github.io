"""Route obscured arrows on a sparse visibility graph. No Qt dependency."""
from functools import lru_cache
from heapq import heappush, heappop
from math import hypot


def _clip(box, a, b):
    x, y, w, h = box
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 1 / max(2*abs(dx)/w, 2*abs(dy)/h)
    return a[0] + t*dx, a[1] + t*dy


class _Space:
    """Horizontal strips reduce intersection tests on short segments."""
    def __init__(self, items, margin):
        self.strips = {}
        self.corners = []
        self.boxes = []
        for i, (_, (x, y, w, h)) in enumerate(items):
            l, t, r, b = x-margin, y-margin, x+w+margin, y+h+margin
            self.corners.append(((l,t), (l,b), (r,t), (r,b)))
            box = (l,t,r,b,i)
            self.boxes.append(box)
            for k in range(int(t//256), int(b//256)+1):
                self.strips.setdefault(k, []).append(box)

    def hit(self, a, z, skip1=-1, skip2=-1):
        """Return the first blocking rectangle. Travel along its rim is allowed."""
        x, y = a
        dx, dy = z[0]-x, z[1]-y
        lx,hx = (x,z[0]) if dx>=0 else (z[0],x)
        ly,hy = (y,z[1]) if dy>=0 else (z[1],y)
        s, e = int(ly//256), int(hy//256)
        if e-s > 3:
            boxes = self.boxes
        elif e == s:
            boxes = self.strips.get(s, ())
        else:
            boxes = [q for k in range(s,e+1) for q in self.strips.get(k, ())]
        first, result = 1., None
        for l,t,r,b,i in boxes:
            if r<=lx or l>=hx or t>=hy or b<=ly or i==skip1 or i==skip2:
                continue
            enter, leave = 0.,first
            if dx:
                near,far = (l,r) if dx>0 else (r,l)
                enter = max(enter,(near-x)/dx)
                leave = min(leave,(far-x)/dx)
            if dy:
                near,far = (t,b) if dy>0 else (b,t)
                enter = max(enter,(near-y)/dy)
                leave = min(leave,(far-y)/dy)
            if enter < leave:
                first,result = enter,i
        return result

    def route(self,a,b,src,dst):
        # Discover only corners of obstacles actually encountered on the
        # way to the goal or a candidate corner. Penalize unnecessary bends.
        dist = {a:0.}
        prev = {}
        queue = [(0.,0.,a)]
        while queue:
            _,cost,p = heappop(queue)
            if cost != dist[p]:
                continue
            skip = src if p==a else -1
            hit = self.hit(p,b,skip,dst)
            if hit is None:
                path = [b,p]
                while p!=a:
                    p=prev[p]
                    path.append(p)
                path.reverse()
                # Cut away bends whenever a longer segment remains visible.
                smooth = [a]
                j = 0
                last = len(path)-1
                while j<last:
                    k = last
                    while k>j+1 and self.hit(path[j],path[k],src if j==0 else -1,
                                             dst if k==last else -1) is not None:
                        k-=1
                    smooth.append(path[k])
                    j=k
                return smooth
            stack = [hit]
            seen = {hit}
            while stack:
                obj = stack.pop()
                for q in self.corners[obj]:
                    step=cost+hypot(q[0]-p[0],q[1]-p[1])+20
                    if q in dist and step>=dist[q]:
                        continue
                    block = self.hit(p,q,skip)
                    if block is not None:
                        if block not in seen:
                            seen.add(block)
                            stack.append(block)
                        continue
                    dist[q]=step
                    prev[q]=p
                    heappush(queue,(step+1.10*hypot(q[0]-b[0],q[1]-b[1]),step,q))
        return None


@lru_cache(maxsize=3)
def _compute(items, edges):
    boxes = dict(items)
    idx = {k:i for i,(k,_) in enumerate(items)}
    centers = {k:(x+w/2,y+h/2) for k,(x,y,w,h) in items}
    exact = _Space(items,0)
    wide = _Space(items,8)
    near = None
    out = {}
    for eid,src,dst in edges:
        if src not in idx or dst not in idx or centers[src]==centers[dst]:
            continue
        a,b = centers[src],centers[dst]
        i,j = idx[src],idx[dst]
        if exact.hit(a,b,i,j) is None:
            continue
        path = wide.route(a,b,i,j)
        if path is None:
            if near is None:
                near = _Space(items,1)
            path = near.route(a,b,i,j) or exact.route(a,b,i,j)
        if path and len(path)>2 and a!=path[1] and b!=path[-2]:
            path[0]=_clip(boxes[src],a,path[1])
            path[-1]=_clip(boxes[dst],b,path[-2])
            out[eid]=tuple(path)
    return out


def routes(rects, edges):
    """Return bent paths only. Unreachable or overlapping endpoints may be omitted."""
    items = tuple((k,tuple(r)) for k,r in rects.items() if r[2]>0 and r[3]>0)
    return {k:list(v) for k,v in _compute(items,tuple(tuple(e) for e in edges)).items()}
