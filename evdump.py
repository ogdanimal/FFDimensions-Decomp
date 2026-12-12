"""evdump (B20): list field-event scripts of a map from the extracted pack (orig/obb, git-ignored). Reads game data only.
  evdump.py SCN [MAP...]            dump those maps (no MAP: nothing, see --find)
  evdump.py --find TEXT SCN...      print each decoded line containing TEXT
Operands: see docs/decomp/TRIGGERS.md section 0.
"""
import struct,sys,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','orig','obb')+os.sep
def be(b,o,n): return int.from_bytes(b[o:o+n],'big')
def load_scn(s):
    h=open(D+'mpkh%d.dat'%s,'rb').read()
    sz1,sz2,sz3,ng=h[4],h[5],h[6],h[7]
    p=8; maps={}
    for g in range(ng):
        n=be(h,p,sz1); p+=sz1; off=0
        fn=D+'mpk%d_%d.dat'%(s,g)
        data=open(fn,'rb').read() if os.path.exists(fn) else b''
        for i in range(n):
            mid=be(h,p,sz2); p+=sz2; size=be(h,p,sz3); p+=sz3
            maps[mid]=data[off:off+size]; off+=size
    return maps
def parse_events(blob):
    info=be(blob,0,4); p=info+4
    cnt=blob[p]; p+=1
    evs=[]
    for i in range(cnt):
        hd=blob[p:p+0x3f]; n=be(blob,p+0x3f,2); q=p+0x41; lines=[]
        for j in range(n):
            l=blob[q]; lines.append(blob[q+1:q+1+l]); q+=1+l
        evs.append((hd,lines)); p=q
    return info,evs
NAMES={0:'MESSAGE',1:'SENTENCE',2:'MAP_NAME',3:'VARIABLE',4:'FLAG',6:'TIMER',7:'MONEY_ADD',8:'ITEM_ADD',9:'EQUIP',0xb:'JOB_CHANGE',0xd:'ABILITY',0xe:'MAGIC',0x6d:'JOB_CONTROL',0x10:'HP',0x11:'MP',0x12:'COND',0x13:'RECOVER',0x14:'ENTRY_SET',0x16:'PARTY_EDIT',0x17:'PARTY_SET',0x18:'MEMBER_ENTRY',0x2a:'FADE',0x32:'WAIT',0x35:'BGM',0x36:'SE',0x3b:'YES_NO',0x3c:'DIVERGE',0x3d:'IF',0x3f:'GOTO',0x40:'GOTO_RND',0x41:'MAP_CHANGE',0x4f:'SHOP',0x50:'ENCOUNT',0x51:'SAVE',0x57:'EXIT',0x64:'MAP_FLAGS',0x66:'CALL',0x6b:'VAR_LIST',0x6c:'NAME_INPUT',0x6f:'PARTY_MERGE',0x70:'MENU_FLAGS',0x73:'JP',0x7b:'PARTY_MEM_PARAM',0x7c:'MEMBER_LEVEL',0x55:'GAME_CLEAR',0x5e:'TELEPORT',0x56:'COMMENT',0x65:'IF_END',0x6a:'LABEL',0x0b:'JOB_CHANGE',0x79:'NAME_CHANGE',0xaa:'WORLD_MAP',0x54:'QUIT',0x1f:'CH_SPEED',0x20:'CH_POS',0x21:'CH_VIS'}
RT={0:'op',1:'flag',2:'bool',3:'var',4:'chara',5:'party',6:'event',7:'item',8:'battle',9:'k',10:'k',0xb:'etc',0xe:'mappos',0xf:'rand',0x10:'pos',0x11:'map',0x12:'enc'}
def W(l,o): return be(l,o,2)
def L(l,o): return be(l,o,4)
def words(l,m,o,n):
    r=[]
    for i in range(n):
        v=W(l,o+2*i)
        r.append(('r%d'%v) if (m>>i)&1 else str(v))
    return r
def ref(t,a,b,c):
    if t==1: return 'flag%d[%d]'%(b,c)
    if t==3: return 'var%d[%d]'%(b,c)
    if t in(9,10): return str(c)
    if t==2: return 'bool(%d)'%(c!=0)
    return '%s(%d,%d,%d)'%(RT.get(t,t),a,b,c)
OPS=['=','+=','-=','*=','/=','%=','&=','|=','^=']
CMP=['==','!=','>','<','>=','<=','&','|','!=']
def dis(l):
    op=l[0]; n=NAMES.get(op,'op%02x'%op); s=n+' '
    try:
        if op==3:
            m=l[2]; w=[W(l,3),W(l,5),W(l,7),W(l,9),W(l,0xb)]
            s+='var%d[%d] %s %s  [mask%x]'%(w[0],w[1],OPS[w[2]] if w[2]<9 else w[2],ref(l[1],w[3],w[4],L(l,0xd)),m)
        elif op==4:
            w=words(l,l[1],2,3); s+='flag%s[%s] <- %s'%(w[0],w[1],{'0':'clear','1':'set','2':'toggle'}.get(w[2],w[2]))
        elif op==0x3d:
            lt=ref(l[3],W(l,4),W(l,6),L(l,8)); rt=ref(l[0xd],W(l,0xe),W(l,0x10),L(l,0x12)); o=W(l,0x16)
            s+='%s %s %s else goto %d [mask%x]'%(lt,CMP[o] if o<9 else o,rt,W(l,0x18),l[1])
        elif op==0x6b:
            s+='type%d '%l[1]+' '.join('[%d]=%d'%(W(l,3+6*i),L(l,5+6*i)) for i in range(l[2]))
        elif op==0x41:
            s+='map,layer,x,y,dir='+','.join(words(l,l[1],2,5))
        elif op==0x4f:
            n=l[9]; s+='type=%d w2=%d w6=%d b8=%d items=%s'%(l[1],W(l,2),W(l,6),l[8],[W(l,10+2*i) for i in range(n)])
        elif op==0x50:
            s+='formation='+(('r' if l[1] else '')+str(W(l,2)))+' '+' '.join(('r' if l[3*i+1] else '')+str(W(l,3*i+2)) for i in range(1,7))
        elif op==0x3f: s+='goto %d'%W(l,1)
        elif op==0x66:
            w=words(l,l[2],3,2); s+='call ev %s line %s'%tuple(w)
        elif op==0x08: s+=l.hex()
        else: s+=l[1:].hex()
    except Exception as e: s+=l.hex()+' ERR %s'%e
    return s
def appear(hd):
    out=[]
    # slot sizes: type byte + 4,4,8,2,2,5
    offs=[9,14,19,28,31,34]; kinds=['flag','flag','var','item','member','timer']
    for o,k in zip(offs,kinds):
        if hd[o]==0: continue
        b=hd[o+1:]
        if k=='flag': out.append('flag%d[%d]==%d'%(b[0],be(b,1,2),b[3]!=0))
        elif k=='var': out.append('var%d[%d] op%d %d'%(b[0],be(b,1,2),b[7],int.from_bytes(b[3:7],'big',signed=True)))
        elif k=='item': out.append('item %d'%be(b,0,2))
        elif k=='member': out.append('member %d'%be(b,0,2))
        else: out.append('timer %d mode %d'%(be(b,0,4),b[4]))
    return out
BOOT=['call','select','active_hit','passive_hit','auto','parallel','range_in_trig','range_in_always','range_in_sel']
def dump(blob,only=None):
    info,evs=parse_events(blob)
    for hd,lines in evs:
        eid=be(hd,0,2)
        if only is not None and eid not in only: continue
        print('EV %d at(%d,%d) size(%d,%d) type=%d boot=%s appear=%s'%(eid,hd[2],hd[3],hd[4],hd[5],hd[7],BOOT[hd[8]] if hd[8]<9 else hd[8],appear(hd)))
        for i,l in enumerate(lines): print('  %3d %s'%(i,dis(l)))

if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='--find':
        for s in [int(x) for x in sys.argv[3:]]:
            for mid,blob in sorted(load_scn(s).items()):
                for hd,lines in parse_events(blob)[1]:
                    for i,l in enumerate(lines):
                        t=dis(l)
                        if sys.argv[2] in t: print('scn%d map%d ev%d line%d: %s'%(s,mid,be(hd,0,2),i,t))
    else:
        s=int(sys.argv[1]); m=load_scn(s)
        for mid in [int(x) for x in sys.argv[2:]]:
            print('=== scn %d map %d'%(s,mid)); dump(m[mid])
