# Source shared by the rank-zero table printer and the compiled branch.
# All arithmetic on legal calls is on nonnegative integers.
def cut(x,i,b):
    return (x >> (i*b)) & ((1 << b)-1)

def put(x,i,b,t):
    return x-(cut(x,i,b) << (i*b))+(t << (i*b))

def cycle(e,pc,r,hi,j,last,w):
    # pc here denotes the whole control, with bit zero the carry
    s=pc >> 1
    c=pc%2
    ip=s%(1<<32)
    ins=e >> (128*ip)
    op=cut(ins,0,32)
    d=cut(ins,1,32)
    a=cut(ins,2,32)
    b=cut(ins,3,32)
    x=cut(r,a,1)
    y=cut(r,b,1)
    bit=0
    if op==1:
        bit=x
    if op==2:
        if j<32:
            bit=cut(a,j,1)
    if op==3:
        bit=(x+y+c)%2
        c=(x+y+c)//2
    if (op==4)|(op==12):
        bit=(2+x-y-c)%2
        c=(x<(y+c))
    if op==5:
        bit=x&y
    if op==6:
        bit=x|y
    if op==7:
        bit=x^y
    if op==8:
        bit=cut(hi,a,1)
    if op==9:
        c=c|x
    if (op>0)&(op<9):
        r=put(r,d,1,bit)
    if last:
        nxt=s+(op!=0)
        if (op==13)|((op==9)&(c==0))|((op==12)&c):
            nxt=s-ip+d
        if op==10:
            nxt=((s+1)<<32)+d
        if op==11:
            nxt=s>>32
        s=nxt
        c=0
    return r+(((s<<1)+c)<<w)


def cf(c,i):
    w=0
    while c%2==0:
        c=c>>1
        w=w+1
    return cut(c>>1,i,w)

def lg(c,n):
    return cf(c,3)*n*n*n*n

def small(c,n):
    return cf(c,2)*n*n*n*n

def plen(z):
    return 1024*z*z

def size(z):
    return plen(z)+124*z+16

def portcount(c):
    return 50+2*cf(c,0)

def pieces(c):
    return 65+63*(1<<(2*portcount(c)))

def pitch(j,z,l):
    t=l
    if (j==5)|(j==7):
        t=z
    return 1<<t

def delta(i,j):
    # Displacement of old input from new site, biased by 2^20.
    a=1<<20
    if (i>0)&(i<=48):
        if (i-1)//2==j:
            a=a+1-2*((i-1)%2)
    if (i==49)&(j==0):
        a=a+2
    if i>=50:
        if j==9:
            a=a+1-2*(i%2)
        if j==10:
            a=a+(1+(i-50)//2)-2*(i%2)*(1+(i-50)//2)
    return a

def offset(y,i,z,l):
    j=0
    q=0
    while j<24:
        b=pitch(j,z,l)
        x=(cut(y,j,z)+b+delta(i,j)-(1<<20))%b
        q=q+(x<<(j*z))
        j=j+1
    return q

def invert(i):
    r=i
    if (i>0)&(i<=48):
        r=1+((i-1)^1)
    if i>=50:
        r=i^1
    return r

def enc(k,t,y,act,d,z):
    return 2+d+(act<<plen(z))+((k-1+2*(t-1+(y<<(100*z))))<<(plen(z)+13))

def cmd(x,z):
    a=0
    if x>=2:
        a=((x-2)>>plen(z))%8192
        l=a%64
        r=a//64
        if a!=4096:
            if (a>=4096)|(l>=22)|(r>=22)|((l==1)&(r!=0))|((r==1)&(l!=0)):
                a=0
    return a

def slot(inp,i,z):
    return cut(inp,i,size(z)+15)

def old(inp,i,k,t,y,z,l):
    v=slot(inp,i,z)%(1<<size(z))
    if v<2:
        return 0
    h=(v-2)>>(plen(z)+13)
    if h!=k-1+2*(t-1+(offset(y,i,z,l)<<(100*z))):
        return 0
    return 1+(v-2)%(1<<plen(z))

def respond(inp,i,k,t,y,z,l):
    d=old(inp,i,k,t,y,z,l)
    v=slot(inp,i,z)
    r=v>>size(z)
    a=cmd(v%(1<<size(z)),z)
    if (d==a+1)&(r>0)&(r<=16384)&(a>0):
        return 1+r
    return 0

def mid(z,l):
    j=0
    y=0
    while j<24:
        y=y+((pitch(j,z,l)//2)<<(j*z))
        j=j+1
    return y

def owned(a,z,l,S):
    b=1<<l
    return put(mid(z,l),11,z,b//2+(a+1)*(b//(4*S+10)))

def mem(a,g,id,z,l,S):
    y=owned(a,z,l,S)
    h=(g<<(6*z))+id
    j=0
    while j<24:
        if (j<11)|(j>14):
            y=put(y,j,z,cut(y,j,z)+h%(1<<(l//2)))
            h=h>>(l//2)
        j=j+1
    return y

def bench(a,z,l,S):
    return put(owned(a,z,l,S),14,z,3*(1<<l)//4)

def face(i,z,l):
    b=1<<l
    B=1<<z
    if i<b*b*b*b:
        y=0
        j=0
        while j<4:
            y=put(y,j,z,i%b)
            i=i//b
            j=j+1
        return y
    i=i-b*b*b*b
    j=4+2*(i//(b*B-1))
    i=1+i%(b*B-1)
    return ((i%b)<<(j*z))+((i//b)<<((j+1)*z))

def onface(y,z):
    m=(1<<(2*z))-1
    return (y<(1<<(4*z)))|((y&(m<<(4*z)))==y)|((y&(m<<(6*z)))==y)

def ray(y,a,r,z):
    return put(put(y,9,z,r),10,z,(a+1)*r)

def treepos(i,m,h,zw):
    x=0
    j=0
    while j<h:
        x=x+((i%m)<<(zw*j))
        i=i//m
        j=j+1
    return x

def tile(c,n,u,x,t):
    # Gate id 1..10. Table addresses are gate, s, x.
    h=n*n*n*n
    zw=cf(c,2)
    zu=cf(c,3)
    tab=cf(c,14)
    while h>0:
        h=h-1
        i=(((u-1)<<zu)+cut(t,h,zu))<<zw
        u=cut(tab,i+cut(x,h,zw),4)
    return u

def draw(c,n,a,y,z,l):
    if a==4096:
        if y<(1<<(4*z)):
            return a
        return 0
    r=0
    j=0
    while j<2:
        g=cut(a,j,6)
        x=cut(y,4+2*j,z)
        t=cut(y,5+2*j,z)
        if (g>0)&(y==((x+(t<<z))<<((4+2*j)*z))):
            v=1
            if g>=2:
                want=(g%2)&(t+1==(1<<z))
                i=0
                while i<n*n*n*n:
                    if cut(x,i,cf(c,2))>=cf(c,6):
                        want=0
                    i=i+1
                v=2*tile(c,n,g//2,x,t)+want
            r=r+(v<<(6*j))
        j=j+1
    return r

def trials(c,n,g):
    if g==3:
        return cf(c,9)*lg(c,n)
    return n*n*n*n*n*n*n*n*n*n*n*n

def center(c,n,a,g,i,z,l):
    m=trials(c,n,g)
    y=put(owned(a,z,l,cf(c,0)),14,z,(1<<l)//4+g)
    return put(y,8,z,(1<<l)//2+cf(c,8)*((4*m*m+1)*(i+1)+(i+1)*(i+1)))

def trial(c,n,a,g,i,h,z,l):
    y=center(c,n,a,g,i,z,l)
    if h==0:
        return y
    j=4+2*((h-1)//288)
    u=(h-1)%288
    u=u+(u>=144)
    y=put(y,j,z,cut(y,j,z)+u%17-8)
    return put(y,j+1,z,cut(y,j+1,z)+u//17-8)

def quant(c,n):
    # 2-stack binary machine. Words are MSB-first binary fractional digits.
    # action 0 silent, 1/2 append 0/1, 3 commit. Default upper bound 1/2.
    if n<cf(c,10)+cf(c,11):
        return 3*(1<<n)//4
    q=(1<<n)//2
    t=0
    st=0
    left=0
    right=0
    v=0
    h=0
    while t<n:
        op=cut(cf(c,13),2*st+right%2,cf(c,15))
        st=op>>4
        right=right-right%2+op%2
        if (op//2)%2:
            left=2*left+right%2
            right=right//2
        else:
            right=2*right+left%2
            left=left//2
        act=(op//4)%4
        if (act==1)|(act==2):
            v=v*2+act-1
            h=h+1
        if act==3:
            q=v<<(n-h)
            v=0
            h=0
        t=t+1
    return q+((1<<n)+n-1)//n

def score(c,n,g,r):
    # Shifted by 4*n*2^n, r is a pair of seven-bit vectors, biased by one.
    x=(r-1)%128
    y=(r-1)//128
    bits=127-(x^y)
    if g==3:
        return ((bits>>5)==1)
    u=1<<n
    w=n*u
    q=n*quant(c,n)+(3-2*(g==2))*u
    a=bits%2
    b=(bits>>1)%2
    d=(bits>>2)%2
    f=(bits>>3)%2
    h=(bits>>4)%2
    if g==2:
        f,h=h,f
    return 4*w+4*((w-q)*b+q*d)*f+4*w*a*h-4*((w-q)*b+q*d)*h-4*w*a*f

def enough(c,n,g,r):
    N=trials(c,n,g)
    if g==3:
        return 4*r>=3*N
    w=n*(1<<n)
    return r*n*cf(c,12)>=(4*w*N)*(n*cf(c,12)+1)


def pack(c,n,v):
    z=lg(c,n)
    p=plen(z)
    d=(size(lg(c,n+1))+63)//64
    t=0
    y=0
    while t<pieces(c):
        if t<64:
            a=cut(v,t,d)
        else:
            j=64
            a=0
            while j>0:
                j=j-1
                a=a*(t-63)+cut(v,j,d)
        y=y+((2*a)<<(t*p))
        t=t+1
    if v==1:
        y=0
        t=0
        while t<pieces(c):
            y=y+(1<<(t*p))
            t=t+1
    return y

def unpack(c,n,r):
    p=plen(lg(c,n))
    d=(size(lg(c,n+1))+63)//64
    j=0
    v=0
    while j<64:
        v=v+((cut(r,j,p)//2)<<(j*d))
        j=j+1
    if r%2:
        v=1
    if (v==0)|(v>=(1<<size(lg(c,n+1)))):
        return 0
    if pack(c,n,v)!=r:
        return 0
    return v

def validmask(c,task):
    S=cf(c,0)
    F=portcount(c)
    if task%2==0:
        F=1
    i=0
    any=0
    while i<F:
        d=cut(task//2,i,S+1)
        if d:
            any=1
            j=0
            s=0
            while j<S:
                s=s+cut(d,j,1)
                j=j+1
            if (s!=cf(c,1))|((task%2==0)&(d>=(1<<S))):
                return 0
        i=i+1
    return any

def loadwords(c,n,task,x):
    S=cf(c,0)
    F=portcount(c)
    z=lg(c,n+1)
    if task%2==0:
        F=1
    p=plen(lg(c,n))
    N=pieces(c)
    i=0
    inp=0
    while i<F:
        d=cut(task//2,i,S+1)
        if d:
            length=(N+(d>>S))*p
            j=0
            first=1
            ref=0
            while j<S:
                if cut(d,j,1):
                    a=(x>>((i*S+j)*(N+1)*p))&((1<<length)-1)
                    if (first==0)&(ref!=a):
                        return 0
                    ref=a
                    first=0
                j=j+1
            v=unpack(c,n,ref&((1<<(N*p))-1))
            r=ref>>(N*p)
            if (v==0)|(r>16384)|((d>>S)&(r==0)):
                return 0
            inp=inp+((v+(r<<size(z)))<<(i*(size(z)+15)))
        i=i+1
    return inp

def entry(e,c,n,task,x):
    # 0 is direct table evaluation. Positive tasks run inside rooms.
    if task==0:
        return step(e,c,n,x)
    a=loadwords(c,n,task,x)
    if a==0:
        return 0
    if task%2==0:
        return 1+2*cmd(a,lg(c,n+1))
    v=step(e,c,n+1,a)
    if v==0:
        return 0
    return 1+2*pack(c,n,v)

def job(z,a,op,par,off,x,y,r,dst):
    u=x+(y<<(24*z))+(r<<(48*z))+(dst<<(72*z))
    u=par+((off+(u<<32))<<plen(z))
    return a+((op+(u<<8))<<20)

def unary(z,a,op,par,x,dst):
    return job(z,a,op,par,0,x,x,x,dst)

def vmjob(c,n,z,l,bulk,i):
    p=plen(z)
    S=cf(c,0)
    N=pieces(c)
    F=1
    Q=1
    if bulk:
        F=portcount(c)
        Q=N
    T=1<<n
    rows=1<<(n*n)
    columns=(rows+1)*T
    span=columns+1+Q*(p+1)
    masks=1<<((S+1)*F)
    a=i//(span*masks)
    if a>=S:
        return 0
    task=2*((i//span)%masks)+bulk
    if validmask(c,task)==0:
        return 0
    i=i%span
    g=10+bulk*3
    colbase=(task//2)*columns
    if i<T:
        # Source for arbitrary padding bits is the first selected chunk.
        f=0
        while cut(task//2,f,S+1)==0:
            f=f+1
        j=0
        while cut(cut(task//2,f,S+1),j,1)==0:
            j=j+1
        b=(f*S+j)*(N+1)
        use=0
        if i<F*S*(N+1)*p:
            k=i//p
            d=cut(task//2,k//((N+1)*S),S+1)
            if cut(d,(k//(N+1))%S,1)&((k%(N+1))<(N+(d>>S))):
                use=1
                b=k
        x=mem(a,2+2*bulk,b,z,l,S)
        return unary(z,a,7,2*(i+T*task)+use,x,mem(a,g,colbase+i,z,l,S))
    if i<columns:
        j=i%T
        x=mem(a,g,colbase+i-1,z,l,S)
        y=mem(a,g,colbase+i-T,z,l,S)
        r=mem(a,g,colbase+i-T+(j+1<T),z,l,S)
        return job(z,a,8,j,0,x,y,r,mem(a,g,colbase+i,z,l,S))
    key=(task//2)*(1+Q*p)
    accept=mem(a,g+1,key,z,l,S)
    tail=colbase+columns-T
    if i==columns:
        return unary(z,a,9,0,mem(a,g,tail,z,l,S),accept)
    i=i-columns-1
    k=i//(p+1)
    h=i%(p+1)
    x=mem(a,g+1,key+k*p+h,z,l,S)
    if h==p:
        dst=mem(a,g+2,k,z,l,S)
        return job(z,a,2,0,0,dst,x,x,dst)
    if h==0:
        x=accept
    y=mem(a,g,tail+(k+1)*p-h,z,l,S)
    return job(z,a,10,0,0,x,y,y,mem(a,g+1,key+1+k*p+h,z,l,S))

def calculate(e,c,n,z,l,op,par,x,y,r):
    # Zero = absent. Other arguments carry one plus the actual datum.
    p=plen(z)
    if op==2:
        if x:
            return x
        return y
    if op==4:
        return (x>0)|((y>0)&(r>0))
    if x==0:
        return 0
    if op==1:
        return x
    if op==3:
        return y>0
    if op==5:
        return 1+par
    if op==6:
        if x>8192:
            return 0
        if cmd(2+((x-1)<<p),z)!=x-1:
            return 0
        v=draw(c,n,x-1,par,z,l)
        if v:
            return 1+v
    if op==7:
        j=(par//2)%(1<<n)
        a=0
        if j<p:
            a=cut(e,j,1)+2*cut(c,j,1)+4*cut(n,j,1)+8*cut(par>>(n+1),j,1)
        if par%2:
            a=a+16*cut(x-1,j%p,1)
        return 1+a
    if (op==8)&(y>0)&(r>0):
        w=p//2
        t=par+1==(1<<n)
        prev=(x-1)>>w
        lo=(y-1)%(1<<w)
        hi=((r-1)%(1<<w))*(1-t)
        return 1+cycle(e,prev,lo,hi,par,t,w)
    if op==9:
        return cut(x-1,5,1)
    if (op==10)&(y>0):
        return 1+2*(x-1)+cut(y-1,5,1)
    if op==11:
        if x>=2:
            return cut(x-2,par//2,1)==par%2
    if op==12:
        a=(x-1)%8192
        b=(x-1)//8192
        g=cut(a,par//7,6)
        if (a<4096)&(g>1)&(g%2):
            if (y==0)&(r==0):
                return 0
            b=b+((r>0)<<par)
        return 1+a+b*8192
    if op==13:
        a=(x-1)%8192
        if (a==1)&(y>0):
            return 2
        if (a==64)&(r>0):
            return 2
        if (a<4096)&(((a%64)>1)&(a%2)|((a//64)>1)&((a//64)%2)):
            return 2+(x-1)//8192
    if (op==14)&(y>=2)&(y<=16385)&(r>0):
        return 1+(x-1)+score(c,n,par,y-1)
    if op==15:
        return enough(c,n,par,x-1)
    if (op==16)&(y>0):
        return x
    if (op==17)&(y>0):
        return 1
    return 0


def leaf(a,j,x,t,D,z,l,S):
    return ray((x+(t<<z))<<((4+2*j)*z),a,D,z)

def readjob(c,n,z,l,i):
    b=1<<l
    B=1<<z
    S=cf(c,0)
    D=cf(c,4)
    m=cf(c,6)
    s=cf(c,7)
    Q=cf(c,5)+1
    h=n*n*n*n
    L=28*b
    G=b*B*Q
    span=m*s
    R=h*L*span
    count=L+R+2*G+15
    a=i//count
    if a>=S:
        return 0
    i=i%count
    auth=mem(a,12,0,z,l,S)
    null=mem(a,90,0,z,l,S)
    if i<L:
        pos=treepos(i%b,m,h,cf(c,2))
        cap=1
        j=0
        while j<h:
            cap=cap*m
            j=j+1
        if i%b>=cap:
            return 0
        x=leaf(a,i//(14*b),pos,B-1,D,z,l,S)
        return unary(z,a,11,i//b,x,mem(a,20,i,z,l,S))
    i=i-L
    if i<R:
        k=i//(L*span)
        v=(i//span)%L
        cap=1
        j=0
        while j<(h-k-1):
            cap=cap*m
            j=j+1
        if v%b>=cap:
            return 0
        t=(i%span)//s
        u=i%s
        dest=mem(a,21,i,z,l,S)
        x=null
        y=auth
        if t:
            x=mem(a,21,i-s,z,l,S)
        if u:
            y=null
            if t:
                y=mem(a,21,i-s-1,z,l,S)
        w=(v//b)*b+(v%b)*m+t
        r=mem(a,20,w,z,l,S)
        if k:
            r=mem(a,21,((k-1)*L+w+1)*span-1,z,l,S)
        return job(z,a,4,0,0,x,y,r,dest)
    i=i-R
    if i<2*G:
        k=(i%G)//Q
        x=null
        y=auth
        if i%Q:
            x=auth
            if k:
                x=mem(a,22,i-Q-1,z,l,S)
        if k:
            y=mem(a,22,i-Q,z,l,S)
        r=leaf(a,i//G,k%b,k//b,D,z,l,S)
        return job(z,a,4,0,0,x,y,r,mem(a,22,i,z,l,S))
    i=i-2*G
    x=auth
    if i:
        x=mem(a,23,i-1,z,l,S)
    if i<14:
        w=((h-1)*L+2*i*b+1)*span-1
        y=mem(a,21,w,z,l,S)
        r=mem(a,21,w+b*span,z,l,S)
        return job(z,a,12,i,0,x,y,r,mem(a,23,i,z,l,S))
    y=mem(a,22,G-1,z,l,S)
    r=mem(a,22,2*G-1,z,l,S)
    return job(z,a,13,0,0,x,y,r,mem(a,3,0,z,l,S))

def testjob(c,n,z,l,g,phase,i):
    S=cf(c,0)
    N=trials(c,n,g)
    count=577*N
    if phase:
        count=count+2
    a=i//count
    if (a>=S)|((g>0)&(a!=0)):
        return 0
    i=i%count
    trigger=0
    if g==0:
        trigger=mem(a,15,0,z,l,S)
    if phase==0:
        h=i%577
        act=195
        if h>0:
            act=1
            if h>288:
                act=64
        return unary(z,a,5,act,trigger,trial(c,n,a,g,i//577,h,z,l))
    if i==0:
        return unary(z,a,5,0,trigger,mem(a,30+g,0,z,l,S))
    if i==count-1:
        return unary(z,a,15,g,mem(a,30+g,N,z,l,S),mem(a,40,g,z,l,S))
    i=i-1
    j=i//577
    h=i%577
    x=trigger
    if h:
        x=mem(a,34+g,i-1,z,l,S)
    if h<576:
        y=trial(c,n,a,g,j,h+1,z,l)
        return job(z,a,3,0,0,x,y,y,mem(a,34+g,i,z,l,S))
    y=center(c,n,a,g,j,z,l)
    r=mem(a,30+g,j,z,l,S)
    return job(z,a,14,g,0,r,y,x,mem(a,30+g,j+1,z,l,S))

def reportpos(i,z,l,S):
    y=put(owned(0,z,l,S),14,z,(1<<l)//4+4)
    j=0
    while j<4:
        y=put(y,j,z,(1<<l)//4+i%(1<<(l-2)))
        i=i>>(l-2)
        j=j+1
    return y

def indexed(c,n,z,l,k,stage,i):
    S=cf(c,0)
    N=pieces(c)
    b=1<<l
    B=1<<z
    if (stage==24)&(i<S*N):
        a=i//N
        dst=mem(a,5,i%N,z,l,S)
        if k==1:
            x=mem(a,15,i%N,z,l,S)
            y=mem(a,40,0,z,l,S)
            return job(z,a,16,0,0,x,y,y,dst)
        x=mem(0,40,1,z,l,S)
        y=mem(0,40,3,z,l,S)
        return job(z,0,17,0,0,x,y,y,dst)
    if k==2:
        if (stage>=12)&(stage<=22):
            if (stage%4==0)|(stage%4==2):
                return testjob(c,n,z,l,stage//4-2,(stage%4)//2,i)
        if (stage==23)&(i<(1<<(4*(l-2)))):
            return unary(z,0,5,4096,mem(0,40,2,z,l,S),reportpos(i,z,l,S))
        return 0
    if (stage==1)&(i<N*S*S):
        a=i//(S*N)
        x=mem((i//N)%S,5,i%N,z,l,S)
        dst=mem(a,2,((i//N)%S)*(N+1)+i%N,z,l,S)
        return unary(z,a,1,0,x,dst)
    if stage==2:
        return vmjob(c,n,z,l,0,i)
    if stage==3:
        count=b*b*b*b+2*(b*B-1)
        a=i//count
        if a<S:
            y=face(i%count,z,l)
            return unary(z,a,6,y,mem(a,12,0,z,l,S),ray(y,a,cf(c,4),z))
    if stage==5:
        return readjob(c,n,z,l,i)
    if (stage==6)&(i<S*portcount(c)*S*(N+1)):
        a=i//(portcount(c)*S*(N+1))
        q=(i//(S*(N+1)))%portcount(c)
        h=(i//(N+1))%S
        x=mem(h,5,i%(N+1),z,l,S)
        if i%(N+1)==N:
            x=mem(h,3,0,z,l,S)
        dst=mem(a,4,i%(portcount(c)*S*(N+1)),z,l,S)
        return job(z,a,1,0,q,x,x,x,dst)
    if stage==7:
        return vmjob(c,n,z,l,1,i)
    if (stage==8)|(stage==10):
        return testjob(c,n,z,l,0,(stage-8)//2,i)
    return 0


def route(x,q,dst,y,z,l,time):
    # The block of dst is the reference block. Coordinates have a 2^20 block bias.
    d=12
    e=13
    g=(1<<l)//8
    base=1<<20
    h=0
    while h<29:
        j=d
        if (h>0)&(h<25):
            j=h-1
        if (h==25)|(h==27):
            j=e
        if (h==0)|((j!=d)&(j!=e))|(h>=25):
            b=pitch(j,z,l)
            start=delta(q,j)*b+cut(x,j,z)
            end=base*b+cut(dst,j,z)
            if h==0:
                end=delta(q,j)*b+g
            if (h==25)|(h==26):
                end=base*b+g
            if h==26:
                start=delta(q,j)*b+g
            if (h==27)|(h==28):
                start=base*b+g
            length=0
            if start>=end:
                length=start-end
            else:
                length=end-start
            if time<=length:
                port=1+2*j
                if end>start:
                    u=start+time
                    port=port+1
                else:
                    u=start-time
                if y==put(x,j,z,u%b):
                    return port+1
                return 0
            time=time-length
            x=put(x,j,z,end%b)
        h=h+1
    return 0

def serial(e,c,n,k,t,y,z,l,desc,clock,inp):
    # 0 not serviced, 1 forced silence, 2+d required wire with data d.
    a=desc%(1<<20)
    op=(desc>>20)%256
    par=(desc>>28)%(1<<plen(z))
    v=desc>>(28+plen(z))
    off=v%(1<<32)
    v=v>>32
    h=1<<(2*z)
    site=bench(a,z,l,cf(c,0))
    if clock<3*h:
        j=clock//h
        port=route(cut(v,j,24*z),off,site+j,y,z,l,clock%h+1)
    else:
        if clock==3*h:
            if site==y:
                x=old(inp,0,k,t-1,y,z,l)
                u=old(inp,1,k,t-1,y,z,l)
                r=old(inp,49,k,t-1,y,z,l)
                return 1+calculate(e,c,n,z,l,op,par,x,u,r)
            return 0
        port=route(site,0,cut(v,3,24*z),y,z,l,clock-3*h)
    if port:
        return 1+old(inp,port-1,k,t-1,y,z,l)
    return 0

def terminal(c,y,z,l):
    a=0
    S=cf(c,0)
    while a<S:
        origin=mem(a,5,0,z,l,S)
        id=0
        j=24
        while j:
            j=j-1
            if (j<11)|(j>14):
                id=(id<<(l//2))+((cut(y,j,z)+(1<<(l//2))-cut(origin,j,z))%(1<<(l//2)))
        if (id<pieces(c))&(mem(a,5,id,z,l,S)==y):
            return 1
        a=a+1
    return 0

def fire(k,t,y,z,x):
    if (x>1)&(x<=4097):
        return enc(k,t,y,x-1,x-1,z)
    return 0

def ballot(c,k,t,y,z,l,inp):
    S=cf(c,0)
    a=0
    while a<S:
        x=old(inp,50+2*a,k,t-1,y,z,l)
        if (x>1)&(x<=4097):
            j=0
            h=0
            while j<S:
                if old(inp,50+2*j,k,t-1,y,z,l)==x:
                    h=h+1
                j=j+1
            if h>=cf(c,1):
                return fire(k,t,y,z,x)
        a=a+1
    return 0

def wire(k,t,y,z,x):
    if (x>0)&(x<=(1<<plen(z))):
        return enc(k,t,y,0,x-1,z)
    return 0

# Entry points for the second session kind. The packet payload has room
# for four fields of z*z bits and the role. All operations are on
# nonnegative words in the fragment accepted by compiler_vm.
def horizon(c,n):
    i=cf(c,10)
    l=0
    while i<n:
        l=l+small(c,i)
        i=i+1
    return 1<<(100000*l)

def encode_meter(z,u,t,q,s):
    a=z*z
    if (u>576)|(t>=(1<<a))|(q>=(1<<a))|(s>=(1<<(2*a))):
        return 0
    op=0
    if t%32==0:
        op=195
        if (u>0)&(u<=288):
            op=1
        if u>288:
            op=64
    d=u+(t<<10)+(q<<(10+a))+(s<<(10+2*a))
    return enc(2,1,0,op,d,z)

def read_meter(z,v):
    if v<2:
        return 0
    a=z*z
    d=(v-2)%(1<<plen(z))
    u=d%1024
    t=(d>>10)%(1<<a)
    q=(d>>(10+a))%(1<<a)
    s=d>>(10+2*a)
    if encode_meter(z,u,t,q,s)!=v:
        return 0
    return 1+d

def mscore(w,q,r):
    x=(r-1)%128
    y=(r-1)//128
    bits=127-(x^y)
    a=bits%2
    b=(bits>>1)%2
    d=(bits>>2)%2
    f=(bits>>3)%2
    h=(bits>>4)%2
    return w+((w-q)*b+q*d)*f+w*a*h-((w-q)*b+q*d)*h-w*a*f

def child_port(v):
    # Parent removes a horizontal step before a vertical one.
    # Return parent role, port of this child at that parent, and depth.
    arm=(v-1)//288
    k=(v-1)%288
    k=k+(k>=144)
    x=k%17
    y=k//17
    dx=x+8-2*x*(x<8)-16*(x>=8)
    dy=y+8-2*y*(y<8)-16*(y>=8)
    port=9+4*arm
    if x==8:
        port=port+2+(y<8)
        k=k+34*(y<8)-17
    else:
        port=port+(x<8)
        k=k+2*(x<8)-1
    p=0
    if k!=144:
        p=1+288*arm+k-(k>144)
    return p+(port<<10)+((dx+dy)<<16)

def meter(c,n,z,inp):
    a=z*z
    w=1<<a
    b=1<<size(z)
    selfword=slot(inp,0,z)
    h=read_meter(z,selfword%b)
    if h==0:
        return 0
    d=h-1
    u=d%1024
    t=(d>>10)%w
    q=(d>>(10+a))%w
    s=d>>(10+2*a)
    if t>=horizon(c,n):
        return 0
    if t%32==0:
        r=selfword//b
        if (r==0)|(r>16384):
            return 0
        if u==0:
            s=s+mscore(w,q,r)
        else:
            if r!=1:
                return 0
    # At step 1 collect depth-16 leaves. At step 16 collect depth 1.
    if (t%32>=1)&(t%32<=16):
        v=1
        while v<=576:
            info=child_port(v)
            if (info%1024==u)&((info>>16)+t%32==17):
                i=(info>>10)%64
                expected=encode_meter(z,v,t,q,0)
                if slot(inp,i,z)%b!=expected:
                    return 0
            v=v+1
    return encode_meter(z,u,t+1,q,s)


def step(e,c,n,inp):
    z=lg(c,n)
    l=small(c,n)
    b=1<<l
    H=1<<(100*z)
    stage=1<<(10*z)
    i=0
    while i<portcount(c):
        v=slot(inp,i,z)%(1<<size(z))
        if v:
            # First actual word determines a proposed clock.
            if v==1:
                return 0
            h=(v-2)>>(plen(z)+13)
            k=1+h%2
            if k==2:
                if i==0:
                    return meter(c,n,z,inp)
                return 0
            t=2+((h//2)%H)
            pos=h>>(100*z+1)
            y=offset(pos,invert(i),z,l)
            if i==49:
                y=offset(offset(pos,2,z,l),2,z,l)
            if pos!=offset(y,i,z,l):
                return 0
            if t>H:
                if (i==0)&terminal(c,y,z,l):
                    d=(v-2)%(1<<plen(z))
                    if ((k==2)&(d==1))|((k==1)&(d%2==0)):
                        return enc(1,1,y,0,d,z)
                return 0
            if t==H:
                if terminal(c,y,z,l):
                    x=old(inp,0,k,t-1,y,z,l)
                    if (k==2)&(x==1):
                        return enc(2,t,y,0,1,z)
                    if (k==1)&(x%2==1):
                        return wire(k,t,y,z,x)
                return 0
            tau=4*stage
            D=cf(c,4)
            if (k==1)&(t+D>tau)&(t<=tau+D):
                if (t==tau)&onface(y,z):
                    return ballot(c,k,t,y,z,l,inp)
                j=cut(y,9,z)
                u=cut(y,10,z)
                if (j>0)&((t+j==tau)|(t==tau+j))&onface(put(put(y,9,z,0),10,z,0),z):
                    if (u%j==0)&(u>=j)&(u<=j*cf(c,0)):
                        q=50+2*(u//j-1)+(t>tau)
                        if t==tau+1:
                            return wire(k,t,y,z,respond(inp,q,k,t-1,y,z,l))
                        return wire(k,t,y,z,old(inp,q,k,t-1,y,z,l))
            d=cut(y,12,z)
            a=cut(y,13,z)
            f=cut(y,14,z)
            if (d==b//2)&(a==b//2):
                g=0
                while g<=4:
                    date=(9+4*g)*stage
                    if (f==b//4+g)&(k==1+(g>0)):
                        if t==date:
                            return fire(k,t,y,z,old(inp,0,k,t-1,y,z,l))
                        if t==date+1:
                            return wire(k,t,y,z,respond(inp,0,k,t-1,y,z,l))
                    g=g+1
            age=(t-1)//stage
            if (age>=1)&(age<=24):
                span=5<<(2*z)
                j=(t-1)%stage
                desc=indexed(c,n,z,l,k,age,j//span)
                if desc:
                    r=serial(e,c,n,k,t,y,z,l,desc,j%span,inp)
                    if r:
                        return wire(k,t,y,z,r-1)
            if ((d==0)&(a==0))|((d==b//2)&(a==b//2)):
                return wire(k,t,y,z,old(inp,0,k,t-1,y,z,l))
            return 0
        i=i+1
    return 0


