"""Compiler for the nonnegative scalar fragment in rule.py.
No source evaluation or host calls in the generated program."""
import ast
from pathlib import Path

def compile_rule(path="rule.py"):
    defs={f.name:f for f in ast.parse(Path(path).read_text(encoding="utf-8-sig")).body
          if isinstance(f,ast.FunctionDef)}
    regs={}; code=[]; labels={}; calls=[]
    def reg(key):
        if key not in regs: regs[key]=len(regs)
        return regs[key]
    def emit(op,d=0,u=0,v=0):
        code.append([op,d,u,v])
        return len(code)-1
    def mark(i):
        code[i][1]=len(code)
    def lit(n):
        assert isinstance(n,int) and 0<=n<2**32
        d=temp()
        emit(2,d,n)
        return d
    def move(x):
        d=temp()
        emit(1,d,x)
        return d
    def binary(op,a,b):
        d=temp()
        if op in ('Add','Sub','BitAnd','BitOr','BitXor'):
            emit({'Add':3,'Sub':4,'BitAnd':5,'BitOr':6,'BitXor':7}[op],d,a,b)
        elif op in ('Lt','Gt','LtE','GtE','Eq','NotEq'):
            bad=op in ('LtE','GtE','NotEq')
            emit(2,d,int(not bad))
            if op in ('Eq','NotEq'):
                j=emit(9,0,binary('BitXor',a,b))
            else:
                if op in ('Gt','LtE'): a,b=b,a
                j=emit(12,0,a,b)
            emit(2,d,int(bad))
            mark(j)
        elif op in ('LShift','RShift','Mult'):
            u=move(a); v=move(b); one=lit(1)
            emit(2,d,0)
            start=len(code)
            j=emit(9,0,v)
            if op=='Mult':
                skip=emit(9,0,binary('BitAnd',v,one))
                emit(3,d,d,u)
                mark(skip)
                emit(3,u,u,u)
                emit(8,v,v)
            else:
                if op=='LShift': emit(3,u,u,u)
                else: emit(8,u,u)
                emit(4,v,v,one)
            emit(13,start)
            mark(j)
            if op!='Mult': emit(1,d,u)
        elif op in ('FloorDiv','Mod'):
            u=move(a); v=move(b); bit=lit(1)
            emit(2,d,0)
            top=len(code)
            stop=emit(12,0,u,v)
            emit(3,v,v,v); emit(3,bit,bit,bit)
            emit(13,top)
            mark(stop)
            top=len(code)
            end=emit(9,0,bit)
            skip=emit(12,0,u,v)
            emit(4,u,u,v); emit(3,d,d,bit)
            mark(skip)
            emit(8,bit,bit); emit(8,v,v)
            emit(13,top)
            mark(end)
            if op=='Mod': emit(1,d,u)
        else: raise ValueError(op)
        return d
    def exp(x):
        if isinstance(x,ast.Name): return reg((fn,x.id))
        if isinstance(x,ast.Constant): return lit(x.value)
        if isinstance(x,ast.BinOp): return binary(type(x.op).__name__,exp(x.left),exp(x.right))
        if isinstance(x,ast.Compare):
            assert len(x.ops)==1
            return binary(type(x.ops[0]).__name__,exp(x.left),exp(x.comparators[0]))
        if isinstance(x,ast.Call):
            target=x.func.id
            aa=[exp(y) for y in x.args]
            assert not x.keywords and len(aa)==len(defs[target].args.args)
            for k,y in zip(defs[target].args.args,aa):
                emit(1,reg((target,k.arg)),y)
            calls.append((emit(10),target,fn))
            return move(reg((target,None)))
        raise ValueError(ast.dump(x))
    def block(seq):
        nonlocal current
        for node in seq:
            current=0
            if isinstance(node,ast.Assign):
                assert len(node.targets)==1
                target=node.targets[0]
                if isinstance(target,ast.Tuple):
                    values=[move(exp(x)) for x in node.value.elts]
                    assert len(target.elts)==len(values)
                    for a,x in zip(target.elts,values): emit(1,reg((fn,a.id)),x)
                else: emit(1,reg((fn,target.id)),exp(node.value))
            elif isinstance(node,ast.If):
                j=emit(9,0,exp(node.test))
                block(node.body)
                end=emit(13)
                mark(j)
                block(node.orelse)
                mark(end)
            elif isinstance(node,ast.While):
                assert not node.orelse
                start=len(code)
                j=emit(9,0,exp(node.test))
                block(node.body)
                emit(13,start)
                mark(j)
            elif isinstance(node,ast.Return):
                emit(1,reg((fn,None)),exp(node.value))
                emit(0 if fn=='entry' else 11)
            else: raise ValueError(ast.dump(node))
    def temp():
        nonlocal current
        current+=1
        return reg((fn,current))
    for arg in defs['entry'].args.args: reg(('entry',arg.arg))
    assert reg(('entry',None))==5
    current=0
    for fn in ['entry']+[name for name in defs if name!='entry']:
        labels[fn]=len(code)
        block(defs[fn].body)
        assert isinstance(defs[fn].body[-1],ast.Return)
    edges={k:set() for k in defs}
    for i,k,j in calls:
        code[i][1]=labels[k]
        edges[j].add(k)
    depths={}
    def depth(k,stack):
        assert k not in stack
        if k not in depths:
            depths[k]=1+max((depth(j,stack|{k}) for j in edges[k]),default=0)
        return depths[k]
    h=max(depth(k,set()) for k in edges)
    raw=b''.join(v.to_bytes(4,'little') for row in code for v in row)
    return int.from_bytes(raw,'little'),code,regs,labels,h
