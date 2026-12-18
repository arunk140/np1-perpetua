import importlib.machinery, importlib.util, sys
import os; p=os.path.join(os.path.dirname(os.path.abspath(__file__)), "glyphd")
loader=importlib.machinery.SourceFileLoader("glyphd", p)
spec=importlib.util.spec_from_loader("glyphd", loader); g=importlib.util.module_from_spec(spec); loader.exec_module(g)
G=g.Glyph.__new__(g.Glyph)
G.__dict__.update(written={}, flash_until=0.0, unseen=False, screen_on=True, charging=False, percent=0, ringing=False, torch=False, ticking=None)
def lit(t=100.0):
    out,anim=G.frame(t); return {k:v for k,v in out.items() if v}, anim
assert lit()==({},False)
G.charging=True
for pct,n in [(1,1),(12.5,1),(13,2),(50,4),(70,6),(99,8),(100,8)]:
    G.percent=pct; on,_=lit(); bars=sorted(on, key=g.BAR.index)
    assert bars==g.BAR[8-n:], (pct,bars); assert set(on.values())=={g.DIM}
print("charging fill ok (bottom up, 70% -> bars 3-8)")
G.unseen=True; G.screen_on=False
assert lit(300.1)[0].get("dot")==g.BLINK and lit(301.0)[0].get("dot") is None and lit(301.0)[1]
G.screen_on=True; assert "dot" not in lit(300.1)[0]
print("blink only with screen off ok")
G.ringing=True; seen={tuple(k for k in lit(t)[0] if k.startswith("ring")) for t in [0,0.25,0.5,0.75]}
assert seen=={("ring-1",),("ring-2",),("ring-3",),("ring-4",)}, seen
print("call chase ok")
G.flash_until=1e9; on,_=lit(); assert all(on[z]==g.FLASH for z in g.RINGS+["dot"])
G.torch=True; on,anim=lit(); assert len(on)==16 and set(on.values())=={4095} and not anim
print("flash and torch ok; levels", g.DIM, g.BLINK, g.FLASH, g.CALL, g.TORCH)
