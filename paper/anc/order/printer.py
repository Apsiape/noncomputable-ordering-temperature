"""Finite table specification. Big integers, ranges and streams have mathematical
(unbounded) semantics. The main command reports construction checks only."""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compiler_vm
import rule as r

def fields(xs):
    w=max(1,max(x.bit_length() for x in xs))
    body=sum(x<<(w*i) for i,x in enumerate(xs))
    return (2*body+1)<<w

def pair_gate(g,x,y):
    if g==6: return y,x
    if g==8: return 1-x*y,x
    raise ValueError(g)

def arm(g,left,here,right,emit):
    if g==1: return emit
    if g in (2,10): return here
    if g==4: return 1
    if g==5: return 1-here
    if g in (6,8): return pair_gate(g,here,right)[0]
    if g in (7,9): return pair_gate(g-1,left,here)[1]
    return 0

class Network:
    # Virtual wires 0..m-1 and m..2m-1 are the input indices.
    # Every other index is private scratch, never used before definition.
    def __init__(self,m,f,g):
        self.m=m
        self.end=2*m
        self.ops=[]
        self.f=f
        self.g=g
        if g==1:
            self.ops.append((1,0))
            for a in range(1,m): self.send(0,a)
            g=2
        start=len(self.ops)
        arrays=[]
        for b in range(2 if g in (6,8) else 1):
            inputs=list(range(b*m,(b+1)*m))
            for i in inputs: self.ops.append((2,i))
            received=[[] for _ in inputs]
            for i,x in enumerate(inputs):
                values=self.om(list(range(m)),i,x,f)
                for a in range(m):
                    received[a].append(values[a])
            arrays.append([self.vote([self.clone(x) for x in v]) for v in received])
        for a in range(m):
            self.send(arrays[0][a],a)
            if len(arrays)>1:
                self.send(arrays[1][a],m+a)
                self.ops.append((g,a,m+a))
            else:
                self.ops.append((g,a))
        self.cut=start
    def alloc(self):
        a=self.end
        self.end+=1
        return a
    def send(self,x,y):
        self.ops.extend([(4,y),(8,x,y),(5,x),(2,y)])
    def clone(self,x):
        y=self.alloc()
        self.send(x,y)
        return y
    def vote(self,values):
        # Descending adjacent sort via fresh OR and AND.
        v=values[:]
        for h in range(1,len(v)):
            for i in range(h,0,-1):
                a,b=v[i-1],v[i]
                c,d=self.clone(a),self.clone(b)
                self.ops.extend([(8,a,b),(5,a),(5,c),(5,d),(8,c,d)])
                v[i-1],v[i]=c,a
        return v[len(v)//2]
    def om(self,group,cmd,wire,depth):
        others=[a for a in group if a!=cmd]
        first={a:self.clone(wire) for a in others}
        result={cmd:wire}
        if depth==0:
            result.update(first)
        else:
            reports={a:self.om(others,a,first[a],depth-1) for a in others}
            for a in others:
                # No sort may modify an input to any other sort.
                result[a]=self.vote([self.clone(reports[j][a]) for j in others])
        return result
    def layers(self,W):
        # Each yield specifies exceptions to the all-COPY row.
        def loc(i):
            if i<self.m: return i
            if i<2*self.m: return W+(i-self.m)
            return i-self.m
        for ins in self.ops:
            g=ins[0]
            x=loc(ins[1])
            if len(ins)==2:
                yield {x:g}
            else:
                y=loc(ins[2])
                # Move y to x+1 without moving x. For y<x, exchange y with
                # x+1 by a transposition restoring every intermediate position.
                if y>x:
                    moves=range(y-1,x,-1)
                else:
                    moves=[*range(y,x+1),*range(x-1,y-1,-1)]
                for i in moves: yield {i:6,i+1:7}
                yield {x:g,x+1:g+1}
                for i in reversed(moves): yield {i:6,i+1:7}

def templates(m,f,zw,zu):
    W,U=1<<zw,1<<zu
    out=0
    for g in (1,2,3,4,5,6,8,10):
        plan=Network(m,f,g)
        assert plan.end+4<W
        width=2 if g in (6,8) else 1
        rows=iter(plan.layers(W))
        for t in range(U):
            row=next(rows,{})
            for h in range(width):
                for x in range(W):
                    v=row.get(x+h*W,2)
                    shift=4*((g+h-1)*W*U+t*W+x)
                    out|=v<<shift
        assert next(rows,None) is None
    return out

def design(a1=10**13+1):
    S=10000
    Cb=1000*(100*S+10)
    Cd=1000*Cb
    A=2000*Cd
    D=2000*(S+1)**2*A
    Jp=(1000*(S+1)**2*(A+1))**26
    J=1000*Jp
    f=2*J
    m=12*f+1
    # 2**h bounds the number of high-level instructions and wires.
    h=100*(f+10)*(m+1).bit_length()
    zw=1000*(h+100)
    zu=zw+h+10
    return [S,8000,zw,zu,D,Jp,m,7*f+1,2000*Cd,a1]

def config(n0,plateau,den,enumerator):
    pars=design()
    # Each item is (next state, written bit, direction right?, action)
    # at index 2*state+read, starting in state zero on a blank tape.
    width=4+len(enumerator).bit_length()
    code=sum((st*16+4*act+2*dr+bit)<<(width*i)
             for i,(st,bit,dr,act) in enumerate(enumerator))
    return fields(pars+[n0,plateau,den,code,templates(pars[6],(pars[6]-1)//12,*pars[2:4]),width])

def reply(a,bits):
    if a in (1,64): return 1
    ans=0
    want=False
    if a<4096:
        for i in range(2):
            g=(a>>(6*i))%64
            if g>=2 and g%2:
                want=True
                ans+=((bits>>(7*i))%128)<<(7*i)
    return 1+ans if want else 0

def select(e,c,n,observed):
    z=r.lg(c,n)
    w=r.size(z)+15
    # Enumerate 0 omit, 1 use word, 2 use word with return.
    for subset in range(1,3**len(observed)):
        val=0
        for i,(v,bits) in enumerate(observed):
            use=(subset//(3**i))%3
            if use and v:
                ans=reply(r.cmd(v,z),bits) if use==2 else 0
                val|=(v+(ans<<r.size(z)))<<(i*w)
        if val:
            v=r.entry(e,c,n,0,val)
            if v: return v
    return 0

def print_rule(c,write):
    # write receives a single table row. No list of rows is retained.
    e=compiler_vm.compile_rule()[0]
    n=r.cf(c,10)
    z=r.lg(c,n)
    w=r.size(z)
    F=r.portcount(c)
    write(('dimensions',w,F,tuple(tuple(r.delta(i,j)-(1<<20) for j in range(24)) for i in range(F))))
    for q in range(1<<((w+14)*F)):
        obs=[(r.cut(q>>(i*(w+14)),0,w),r.cut(q>>(i*(w+14)+w),0,14)) for i in range(F)]
        write(('control',q,select(e,c,n,obs)))
    for v in range(1<<w):
        a=r.cmd(v,z)
        write(('veto',v,int(a==4096)))
        for j in range(2):
            g=((a>>(6*j))%64)//2
            for x in range(16):
                write(('arm',v,j,x,arm(g,x&1,(x>>1)&1,(x>>2)&1,x>>3)))
        for b in range(1<<14): write(('return',v,b,reply(a,b)))

if __name__=='__main__':
    e,code,regs,labels,depth=compiler_vm.compile_rule()
    details=dict(instructions=len(code),registers=len(regs),call_depth=depth,
                 functions=len(labels),program_bits=e.bit_length(),test_templates={})
    for g in (1,2,3,4,5,6,8,10):
        a=Network(4,1,g)
        assert a.end+4<4096
        details['test_templates'][g]=[len(a.ops),a.end]
    Path('printer.run.json').write_text(json.dumps(details,indent=2)+'\n')
    print(details)
