"""24 Batch 01 effects. Units: metres, Y up, character at origin facing +X, target at x=1.7.
Layer: L(name, kind, stage, start, duration, priority, **params). priority 0 = gameplay signal (never culled)."""
def L(n, k, s, t, d, p=1, **kw): return dict(n=n, k=k, s=s, t=round(t, 3), d=round(d, 3), p=p, **kw)
def P(n, s, t, d, count, p=1, **kw): return L(n, "particles", s, t, d, p, count=count, **kw)
def E(i, cls, key, th, element, anim, windup, hit, length, layers, sync):
    return dict(id=f"FF-VFX-{i:03d}", cls=cls, key=key, th=th, element=element, anim=anim, windup=windup,
                hit=hit, length=length, layers=layers, sync=sync)

TGT, HAND, FEET, TFEET = [1.7, 1.15, 0], [0.55, 1.2, 0.1], [0, 0.02, 0], [1.7, 0.02, 0]
def arc(c, r, a0, a1, tilt): return dict(type="arc", c=c, r=r, a0=a0, a1=a1, tilt=tilt)
def line(a, b, bend=0.0, waves=0): return dict(type="line", a=a, b=b, bend=bend, waves=waves)

EFFECTS = [
# ---------- Monk: compressed air, shock, dust ----------
E(1,"Monk","PressureFist","หมัดอัดอากาศ","Physical","punch",.32,.46,1.3,[
 P("Air intake","anticipation",.1,.36,50,2,at=HAND,shape="sphere",r=.7,implode=True,life=[.2,.34],size=[.05,.01],spr=1,stretch=.12,col="#cfd8e0",add=True),
 L("Pressure cone","ring","contact",.46,.22,0,at=[1.0,1.2,0],r0=.08,r1=.55,w=.05,face="x",col="#dfe8ef",drift=[1.4,0,0]),
 L("Second cone","ring","impact",.50,.26,1,at=[1.35,1.2,0],r0=.05,r1=.85,w=.03,face="x",col="#aebcc8",drift=[1.1,0,0]),
 L("Air refraction","distort","impact",.46,.3,2,at=TGT,r1=1.1,amt=.05),
 P("Back-blast dust","impact",.46,.8,40,1,at=FEET,shape="disc",r=.2,dir=[-1,.25,0],cone=.5,speed=[1.2,3],drag=3,life=[.4,.8],size=[.12,.5],spr=2,flip=4,col="#8a7d6c"),
 L("Body shake","shake","impact",.46,.2,1,amp=.035)],"contact=AN_Hit; cone axis = hand velocity"),
E(2,"Monk","QuakePalm","ฝ่ามือสะเทือนพิภพ","Earth","slam",.45,.62,1.8,[
 L("Fist gather","ring","anticipation",.1,.45,2,at=[.3,.05,0],r0=1.1,r1=.2,w=.03,face="y",col="#a89478"),
 L("Ground wave 1","ring","impact",.62,.45,0,at=[.6,.03,0],r0=.1,r1=2.2,w=.16,face="y",col="#c8b598"),
 L("Ground wave 2","ring","impact",.75,.55,2,at=[.6,.04,0],r0=.1,r1=1.7,w=.07,face="y",col="#8d7a60"),
 L("Crack decal","decal","decal",.62,1.18,1,at=[.7,0,0],size=1.5,spr=11,col="#0b0806",grow=.15),
 L("Heaved stones","shards","impact",.62,1.0,1,at=[.9,0,0],count=14,mesh="rock",speed=[1.5,3.6],up=.9,scale=[.6,1.4],col="#6e6256",g=-9.8),
 P("Low dust skirt","residual",.64,1.1,60,1,at=[.6,.05,0],shape="ring",r=.5,radial=True,speed=[1,2.6],drag=2.6,life=[.6,1.1],size=[.15,.6],spr=2,flip=4,col="#7d705f"),
 L("Quake","shake","impact",.62,.45,1,amp=.09)],"contact=ground touch notify; surface type selects dust/stone set"),
# ---------- Swordsman: crisp arc, metal sparks ----------
E(3,"Swordsman","KeenSlash","เส้นฟันคม","Physical","slash",.3,.44,1.3,[
 L("Edge glint","flash","anticipation",.2,.12,2,at=[-.2,1.75,.2],size=.35,spr=15,col="#e9f1ff"),
 L("Steel arc","trail","trail",.36,.3,0,path=arc([.25,1.15,0],1.25,2.2,-.9,.45),width=.22,col="#8da2bd",core="#ffffff",style="sharp"),
 L("Contact star","flash","contact",.44,.09,1,at=[1.45,1.15,.1],size=.55,spr=15,col="#fff2d8"),
 P("Directional sparks","impact",.44,.6,70,1,at=[1.45,1.15,.1],dir=[.5,-.4,-.75],cone=.35,speed=[2.5,7],g=-9.8,drag=1.2,life=[.18,.55],size=[.022,.008],spr=1,stretch=.05,col="#ffd9a0",col2="#c2561a",add=True,bounce=.35),
 L("Recovery shimmer","trail","recovery",.56,.35,2,path=arc([.25,1.15,0],1.25,-.6,-1.0,.45),width=.05,col="#5d6b80",core="#aab8cc",style="thin")],"trail start/end = AnimNotifyState on blade; sparks dir = blade velocity at contact"),
E(4,"Swordsman","ParryClash","ปัดสวนปะทะ","Physical","guard",.18,.3,1.0,[
 L("Guard glint","flash","anticipation",.1,.14,0,at=[.55,1.35,0],size=.3,spr=15,col="#bcd4ff"),
 L("Clash star","flash","contact",.3,.1,0,at=[.65,1.35,0],size=.95,spr=15,col="#ffffff"),
 P("Fan sparks","impact",.3,.55,90,1,at=[.65,1.35,0],shape="point",fan=True,speed=[3,6.5],g=-7,drag=2.5,life=[.15,.45],size=[.018,.006],spr=1,stretch=.06,col="#fff0c4",col2="#e06a20",add=True),
 P("Hot flecks","residual",.32,.65,14,2,at=[.65,1.35,0],dir=[0,1,0],cone=.9,speed=[.8,2],g=-9.8,life=[.4,.65],size=[.014,.012],spr=0,col="#ff9a3c",add=True,bounce=.3),
 L("Ring of force","ring","impact",.3,.18,1,at=[.65,1.35,0],r0=.05,r1=.7,w=.02,face="x",col="#e8eefc"),
 L("Recoil","shake","impact",.3,.14,1,amp=.04)],"fires only on successful parry GameplayCue"),
# ---------- Spellblade: energy through steel, glyphs ----------
E(5,"Spellblade","RuneEdge","คมรูน","Arcane","slash",.4,.56,1.5,[
 P("Charge along blade","anticipation",.08,.4,45,2,at=[-.15,1.55,.2],shape="line",to=[.25,2.1,.2],attract=[0,1.7,.2],life=[.2,.35],size=[.03,.008],spr=0,col="#6fa8ff",add=True),
 L("Flowing edge","trail","trail",.46,.42,0,path=arc([.25,1.2,0],1.3,2.3,-1.0,.7),width=.34,col="#2b55b8",core="#a9d0ff",style="flow"),
 L("Glyph sequence","glyphs","trail",.5,.7,1,path=arc([.25,1.2,0],1.42,1.8,-.7,.7),count=5,spr=[9,10],size=.24,col="#86bcff",stagger=.04),
 L("Arcane array","decal","contact",.56,.5,1,at=TGT,size=.7,spr=12,col="#5d93ee",add=True,face="x",spin=1.6),
 P("Rune fragments","impact",.56,.7,40,1,at=TGT,shape="sphere",r=.1,radial=True,speed=[.8,2.4],drag=3,life=[.3,.7],size=[.08,.02],spr=10,col="#9cc6ff",add=True,spin=6),
 L("Field bend","distort","impact",.56,.25,2,at=TGT,r1=.8,amt=.03)],"ChargeLevel on FF_RunicBlade ramps 0→1 during anticipation"),
E(6,"Spellblade","FrostCleave","ผ่าเยือกแข็ง","Ice","slash",.42,.58,2.2,[
 P("Frost inhale","anticipation",.1,.45,40,2,at=[0,1.6,.2],shape="sphere",r=.55,implode=True,life=[.25,.42],size=[.04,.015],spr=6,col="#cdeeff",add=True,spin=4),
 L("Cold edge","trail","trail",.5,.26,0,path=arc([.25,1.15,0],1.2,2.2,-1.0,.25),width=.2,col="#5aa7c9",core="#e8fbff",style="sharp"),
 L("Ground frost","decal","decal",.58,1.62,1,at=[1.6,0,0],size=1.3,spr=14,col="#9fd4ea",grow=.35),
 L("Crystal growth","shards","impact",.58,1.05,0,at=[1.7,0,0],count=11,mesh="ice",grow=True,scale=[.6,1.5],col="#a8dcf0",radius=.55,stagger=.025),
 L("Crystal shatter","shards","residual",1.63,.55,1,at=[1.7,.4,0],count=26,mesh="ice",speed=[1.5,3.5],up=.5,scale=[.15,.4],col="#c8ecfa",g=-9.8),
 P("Cold mist","residual",.7,1.4,30,2,at=[1.7,.1,0],shape="disc",r=.7,dir=[0,1,0],cone=1,speed=[.05,.25],life=[.8,1.3],size=[.25,.55],spr=2,flip=4,col="#a9c6d4",alpha=.45)],"shatter is timed from the same cue; no extra network event"),
# ---------- Katana: thin, fast, delayed ----------
E(7,"Katana","IaiAfterline","เส้นหลังชักดาบ","Physical","draw",.55,.62,1.6,[
 L("Stillness glint","flash","anticipation",.35,.16,2,at=[.1,1.0,.25],size=.3,spr=15,col="#dfe9ff"),
 L("Draw line","trail","trail",.6,.12,0,path=line([-.3,.9,.5],[2.6,1.45,-.4],.12),width=.035,col="#cfd9ea",core="#ffffff",style="thin"),
 L("Lingering cut","trail","residual",.95,.3,0,path=line([.9,1.6,.15],[2.5,.75,-.15]),width=.025,col="#aab6cc",core="#ffffff",style="thin"),
 L("Late contact","flash","contact",.97,.08,1,at=TGT,size=.6,spr=15,col="#ffffff"),
 P("Cut slivers","impact",.97,.45,30,1,at=TGT,dir=[.7,-.7,0],cone=.2,speed=[3,6],drag=4,life=[.15,.4],size=[.03,.004],spr=1,stretch=.08,col="#e8f0ff",add=True),
 L("Cold frame","impactframe","contact",.97,.05,2)],"damage applies at cue 'late contact', matching the visible line"),
E(8,"Katana","ReturnEcho","เงาฟันคืนฝัก","Physical","draw",.3,.4,1.7,[
 L("Cut one","trail","trail",.4,.14,0,path=line([.8,1.75,.3],[2.4,.7,-.3],.25),width=.03,col="#c4d0e6",core="#ffffff",style="thin"),
 L("Cut two","trail","trail",.55,.14,0,path=line([.8,.75,-.35],[2.4,1.65,.35],-.2),width=.03,col="#c4d0e6",core="#ffffff",style="thin"),
 L("Cut three","trail","trail",.70,.14,0,path=line([.75,1.2,.6],[2.6,1.2,-.6],.05),width=.03,col="#c4d0e6",core="#ffffff",style="thin"),
 L("Sheath click","flash","recovery",1.05,.12,1,at=[.05,.98,.28],size=.28,spr=15,col="#ffe9bf"),
 P("Falling petals of steel","residual",1.07,.6,24,2,at=TGT,shape="sphere",r=.6,dir=[0,-1,0],cone=.3,speed=[.1,.5],g=-.8,curl=.25,life=[.4,.6],size=[.045,.035],spr=6,col="#cbd3df",spin=5),
 L("Release","ring","impact",1.06,.2,1,at=TGT,r0=.6,r1=.05,w=.012,face="x",col="#ffffff")],"three cues share one event id with sub-index"),
# ---------- Greatsword: weight ----------
E(9,"Greatsword","SkullfallCrush","ฟาดทลาย","Physical","overhead",.7,.86,2.0,[
 P("Grit off blade","anticipation",.2,.5,24,2,at=[-.4,2.2,0],shape="line",to=[.3,2.45,0],dir=[0,-1,0],cone=.2,speed=[.1,.5],g=-6,life=[.3,.5],size=[.02,.015],spr=0,col="#8b7f70"),
 L("Heavy smear","trail","trail",.74,.3,0,path=arc([.15,1.25,0],1.45,1.9,-.85,1.5708),width=.55,col="#4a4038",core="#d9c3a0",style="heavy"),
 L("Impact bloom","flash","contact",.86,.1,1,at=[1.45,.1,0],size=1.0,spr=0,col="#ffc27a"),
 L("Split earth","decal","decal",.86,1.14,0,at=[1.55,0,0],size=1.8,spr=11,col="#0a0705",grow=.1),
 L("Slab debris","shards","impact",.86,1.0,1,at=[1.5,0,0],count=18,mesh="rock",speed=[2,4.5],up=1.1,scale=[.5,1.8],col="#5f564c",g=-9.8),
 P("Impact sparks","impact",.86,.5,60,1,at=[1.45,.08,0],dir=[.6,.6,0],cone=.8,speed=[2,6],g=-9.8,life=[.2,.5],size=[.025,.008],spr=1,stretch=.05,col="#ffbc62",col2="#8a2c08",add=True,bounce=.3),
 P("Dust wall","residual",.88,1.1,50,1,at=[1.5,.1,0],shape="disc",r=.4,radial=True,speed=[.8,2.2],drag=2.4,life=[.7,1.1],size=[.2,.8],spr=2,flip=4,col="#766a5b"),
 L("Weight shake","shake","impact",.86,.4,1,amp=.11),
 L("Hit stop frame","impactframe","contact",.86,.045,2)],"shake/dust scale with User.WeaponWeight and User.Severity"),
E(10,"Greatsword","SparkDrag","ลากคมประกายไฟ","Physical","drag",.25,.95,1.7,[
 L("Scrape line","trail","trail",.25,.75,1,path=line([-1.1,.03,.45],[1.35,.05,.25]),width=.06,col="#7a2d0c",core="#ffb45c",style="heavy"),
 P("Grinding shower","trail",.25,.75,160,1,at=[-1.1,.05,.45],shape="line",to=[1.35,.05,.25],ordered=True,dir=[-.7,.7,.15],cone=.45,speed=[1.2,4],g=-9.8,life=[.15,.45],size=[.016,.005],spr=1,stretch=.045,col="#ffd28a",col2="#b23c08",add=True,bounce=.4),
 L("Upswing","trail","trail",.93,.22,0,path=arc([.55,1.0,0],1.2,-1.4,1.2,1.5708),width=.4,col="#553a2a",core="#e8b47c",style="heavy"),
 L("Scorched gouge","decal","decal",.4,1.3,2,at=[.3,0,.35],size=1.2,spr=14,col="#140b06",stretchx=2.2),
 L("Launch burst","flash","contact",.95,.09,1,at=[1.5,.7,0],size=.7,spr=15,col="#ffd9a8")],"emitter follows weapon tip socket; disabled when tip leaves ground"),
# ---------- Rogue: smoke, shadow, afterimage ----------
E(11,"Rogue","SmokeStep","ก้าวควันเงา","Darkness","step",.15,.45,1.6,[
 P("Vanish smoke","anticipation",.12,.8,45,1,at=[0,.8,0],shape="sphere",r=.45,dir=[0,1,0],cone=1,speed=[.15,.7],curl=.2,life=[.5,.8],size=[.2,.55],spr=2,flip=4,col="#14131a",alpha=.85),
 L("Afterimages","ghost","trail",.18,.55,0,count=4,to=[2.45,0,-.15],col="#3d3a55"),
 L("Passing cut","trail","contact",.42,.16,0,path=line([1.0,1.5,.5],[2.35,.8,-.45],.2),width=.05,col="#4b456b",core="#c9c3ee",style="sharp"),
 L("Light bend","distort","impact",.42,.35,2,at=TGT,r1=.9,amt=-.045),
 P("Arrival wisps","residual",.45,.9,22,2,at=[2.45,.1,-.15],shape="disc",r=.35,dir=[0,1,0],cone=.4,speed=[.3,.9],curl=.3,life=[.4,.8],size=[.12,.35],spr=2,flip=4,col="#1b1924",alpha=.7)],"ghost uses pose snapshot (PoseableMesh) at notify times"),
E(12,"Rogue","UmbralCollapse","ยุบตัวเงามืด","Darkness","cast",.55,.8,1.8,[
 P("Light drained","anticipation",.1,.65,80,1,at=TGT,shape="sphere",r=1.2,implode=True,swirl=3,life=[.35,.6],size=[.035,.012],spr=1,stretch=.07,col="#8b7fb0",add=True),
 L("Void orb","orb","impact",.5,.62,0,at=TGT,r=.45,col="#030207",rim="#3b2159"),
 L("Lens pull","distort","impact",.5,.6,1,at=TGT,r1=1.2,amt=-.08),
 L("Collapse ring","ring","impact",.98,.2,0,at=TGT,r0=1.0,r1=.02,w=.05,face="view",col="#6b4a94"),
 P("Ash of shadow","residual",1.12,.68,45,2,at=TGT,shape="sphere",r=.2,radial=True,speed=[.3,1.2],g=-1.5,drag=2,curl=.15,life=[.35,.65],size=[.09,.02],spr=2,flip=4,col="#0c0a12",alpha=.9),
 L("Shadow stain","decal","decal",.55,1.25,2,at=TFEET,size=1.0,spr=14,col="#04030a",grow=.4)],"orb radius = gameplay hit radius * 0.9"),
# ---------- Mage: layered circles, gather, elemental ----------
E(13,"Mage","EmberLance","หอกเพลิง","Fire","cast",.75,.92,2.2,[
 L("Outer array","decal","anticipation",.08,.9,0,at=FEET,size=1.4,spr=12,col="#c9581e",add=True,spin=.7),
 L("Inner array","decal","anticipation",.28,.7,2,at=[.75,1.3,0],size=.55,spr=12,col="#ff8a35",add=True,face="x",spin=-2.4),
 P("Heat gather","anticipation",.2,.6,70,1,at=[.75,1.3,0],shape="sphere",r=.7,implode=True,swirl=2,life=[.25,.45],size=[.06,.02],spr=0,col="#ff8c2e",add=True),
 L("Lance flight","trail","trail",.8,.22,0,path=line([.75,1.3,0],[2.0,1.15,0],0,1.5),width=.22,col="#c23a08",core="#ffe2a0",style="flow"),
 P("Rolling flame","impact",.92,.7,90,0,at=TGT,shape="sphere",r=.15,radial=True,speed=[.6,2.6],g=2.2,drag=3.2,curl=.22,life=[.25,.65],size=[.2,.42],spr=2,flip=4,col="#e8761c",col2="#6a1002",add=True,alpha=.4),
 P("Embers","residual",.94,1.25,60,2,at=TGT,shape="sphere",r=.3,radial=True,speed=[.5,2],g=.8,drag=1.5,curl=.3,life=[.6,1.2],size=[.018,.006],spr=0,col="#ffa040",add=True),
 P("Smoke column","residual",1.05,1.15,24,2,at=[1.7,1.2,0],shape="sphere",r=.2,dir=[0,1,0],cone=.25,speed=[.4,1],curl=.15,life=[.7,1.1],size=[.25,.65],spr=2,flip=4,col="#26201d",alpha=.6),
 L("Heat shimmer","distort","residual",.95,.9,2,at=[1.7,1.5,0],r1=.9,amt=.02,waver=True),
 L("Char mark","decal","decal",.95,1.25,1,at=TFEET,size=1.0,spr=14,col="#0d0704")],"circle radius telegraphs cast; lance speed = projectile speed from gameplay"),
E(14,"Mage","ForkedVerdict","อัสนีแตกแขนง","Lightning","cast",.6,.7,1.6,[
 L("Sky array","decal","anticipation",.05,.7,0,at=[1.7,2.85,0],size=1.1,spr=12,col="#7f8fe0",add=True,spin=3),
 L("Target mark","decal","anticipation",.05,.65,0,at=TFEET,size=.9,spr=12,col="#aab6ff",add=True,spin=-1.5),
 L("Leader","bolt","anticipation",.55,.14,1,a=[1.7,2.85,0],b=[1.75,.05,0],branches=2,jit=.12,w=.012,col="#8d9cf0",hz=30),
 L("Main stroke","bolt","contact",.7,.14,0,a=[1.7,2.85,0],b=[1.7,.02,0],branches=6,jit=.22,w=.055,col="#dfe6ff",hz=24),
 L("Restrike","bolt","impact",.9,.09,1,a=[1.7,2.85,0],b=[1.62,.02,.1],branches=3,jit=.2,w=.03,col="#b9c6ff",hz=30),
 P("Ground arcs","impact",.7,.4,50,1,at=[1.7,.05,0],dir=[0,1,0],cone=1,speed=[2,5],g=-9.8,drag=2,life=[.1,.35],size=[.015,.004],spr=1,stretch=.07,col="#cfd8ff",add=True,bounce=.2),
 L("Burn glyph","decal","decal",.72,.88,2,at=TFEET,size=1.1,spr=11,col="#4a58b0",add=True),
 L("Thunder flash","flash","contact",.7,.08,1,at=[1.7,1.2,0],size=1.8,spr=0,col="#aebcff"),
 L("Thunder shake","shake","impact",.7,.3,1,amp=.07)],"two arrays give the dodge window; strike = cue time"),
# ---------- Healer: life threads, rite ----------
E(15,"Healer","VerdantThread","เส้นใยชีวิต","Nature","cast",.4,.6,2.2,[
 L("Seeking vines","threads","trail",.4,1.4,0,a=HAND,b=TGT,count=5,amp=.35,col="#3f7a3a",core="#cfe8a0"),
 P("Sap beads","trail",.6,1.2,40,1,at=HAND,shape="line",to=TGT,ordered=True,dir=[0,1,0],cone=.6,speed=[.05,.2],curl=.1,life=[.3,.5],size=[.035,.01],spr=0,col="#d8f09a",add=True),
 P("Leaves unfurl","contact",.85,1.2,26,2,at=TGT,shape="sphere",r=.45,swirl=1.8,dir=[0,1,0],cone=.5,speed=[.2,.6],life=[.7,1.1],size=[.02,.09],spr=8,col="#6f9a48",spin=2),
 L("Root bloom","decal","decal",.8,1.4,1,at=TFEET,size=1.1,spr=11,col="#4c8038",grow=.7),
 L("Mend pulse","ring","impact",1.2,.5,0,at=[1.7,1.0,0],r0=.7,r1=.15,w=.025,face="y",col="#c4e88a",drift=[0,.9,0])],"heal numbers come from server; VFX only mirrors the cue"),
E(16,"Healer","DawnRite","พิธีรุ่งอรุณ","Light","cast",.7,.9,2.6,[
 L("Rite circle","decal","anticipation",.1,2.4,0,at=FEET,size=2.6,spr=13,col="#e8cd88",add=True,spin=.25,grow=.5),
 L("Candle pillars","pillars","anticipation",.35,2.0,1,at=FEET,count=8,r=1.2,h=.9,col="#ffe7b0",stagger=.07),
 P("Rising motes","residual",.7,1.8,90,2,at=FEET,shape="disc",r=1.25,dir=[0,1,0],cone=.06,speed=[.25,.8],curl=.05,life=[.9,1.5],size=[.012,.028],spr=0,col="#ffefc4",add=True),
 L("Benediction wave","ring","impact",.9,.8,0,at=[0,.05,0],r0=.1,r1=1.35,w=.05,face="y",col="#ffeab5"),
 L("Halo","ring","impact",.9,1.4,1,at=[0,2.05,0],r0=.28,r1=.32,w=.018,face="y",col="#fff3cf")],"circle edge = area of effect; do not scale by quality"),
# ---------- Chef: fire, steam, spice ----------
E(17,"Chef","WokFlare","กระทะเพลิงเครื่องเทศ","Fire","toss",.35,.55,2.0,[
 P("Pan heat","anticipation",.05,.5,30,2,at=[.55,1.0,0],shape="disc",r=.22,dir=[0,1,0],cone=.2,speed=[.4,1],life=[.15,.35],size=[.1,.03],spr=2,flip=4,col="#ff9b35",add=True),
 P("Flare tongue","contact",.55,.55,60,0,at=[.6,1.05,0],shape="disc",r=.2,dir=[.35,1,0],cone=.2,speed=[1.8,3.6],drag=3,curl=.12,life=[.25,.55],size=[.28,.08],spr=2,flip=4,col="#e8821e",col2="#8a1c04",add=True,alpha=.45),
 P("Tossed morsels","trail",.55,.9,16,1,at=[.6,1.1,0],dir=[.1,1,0],cone=.2,speed=[2.6,3.6],g=-8,life=[.6,.85],size=[.045,.045],spr=6,col="#b56b2c",spin=9),
 P("Chili flakes","impact",.6,1.1,70,1,at=[.75,1.5,0],shape="sphere",r=.2,radial=True,speed=[.5,1.8],g=-2.5,drag=2.4,curl=.12,life=[.6,1.0],size=[.02,.015],spr=8,col="#c4341c",spin=8),
 P("Herb dust","residual",.68,1.2,45,2,at=[.85,1.6,0],shape="sphere",r=.35,radial=True,speed=[.1,.6],g=-.7,drag=1.5,curl=.25,life=[.7,1.2],size=[.016,.01],spr=0,col="#9db84a"),
 P("Oil smoke","recovery",1.0,.95,14,2,at=[.6,1.2,0],dir=[0,1,0],cone=.15,speed=[.3,.6],curl=.2,life=[.6,.9],size=[.15,.45],spr=2,flip=4,col="#5a5248",alpha=.4)],"food buff applies on serve cue, not on flare"),
E(18,"Chef","BrothBurst","น้ำซุปเดือดพล่าน","Water","toss",.3,.52,2.2,[
 P("Simmer bubbles","anticipation",.05,.45,20,2,at=[.55,.98,0],shape="disc",r=.2,dir=[0,1,0],cone=.1,speed=[.1,.35],life=[.12,.25],size=[.02,.05],spr=0,col="#f3dfb4",add=True),
 P("Broth sheet","trail",.52,.6,110,0,at=[.65,1.1,0],dir=[.8,.55,0],cone=.22,speed=[2,3.8],g=-9.8,life=[.3,.55],size=[.05,.03],spr=7,col="#d9b777",alpha=.85,stretch=.02),
 P("Splash crown","impact",.85,.5,50,1,at=[1.75,.1,0],shape="ring",r=.15,radial=True,dir=[0,1,0],cone=.4,speed=[1,2.2],g=-9.8,life=[.2,.45],size=[.035,.015],spr=7,col="#e3c78e"),
 P("Steam billow","residual",.85,1.35,34,1,at=[1.7,.15,0],shape="disc",r=.35,dir=[0,1,0],cone=.2,speed=[.5,1.1],drag=.8,curl=.18,life=[.7,1.2],size=[.2,.7],spr=2,flip=4,col="#d6d3cc",alpha=.4),
 L("Puddle","decal","decal",.85,1.35,2,at=TFEET,size=.9,spr=14,col="#5b4524",grow=.3)],"broth is mesh/sprite only; no fluid sim"),
# ---------- Archer: wind, string, arrow ----------
E(19,"Archer","GaleShot","ศรพายุ","Wind","bow",.6,.7,1.7,[
 P("Wind wraps arrow","anticipation",.1,.6,60,1,at=[.55,1.4,0],shape="ring",r=.45,face="x",swirl=9,implode=True,life=[.2,.35],size=[.025,.006],spr=1,stretch=.09,col="#d3e4dc",add=True),
 L("Arrow","arrow","trail",.7,.14,0,a=[.55,1.4,0],b=[2.6,1.2,0]),
 L("Spiral wake","helix","trail",.7,.55,1,a=[.55,1.4,0],b=[2.6,1.2,0],turns=4,r=.22,w=.03,col="#b9d6c8",strands=2),
 L("Burst rings","ring","impact",.82,.3,1,at=TGT,r0=.05,r1=.7,w=.03,face="x",col="#d9ece2"),
 P("Swept leaves","residual",.75,.9,30,2,at=[1.4,.1,0],shape="disc",r=.8,dir=[1,.5,0],cone=.3,speed=[1,3],g=-2,curl=.35,life=[.5,.9],size=[.07,.06],spr=8,col="#7a6b3c",spin=10)],"arrow time of flight from projectile actor, VFX attaches to it"),
E(20,"Archer","Splinterfall","สายธนูสะท้าน","Physical","bow",.55,.65,1.6,[
 L("String hum","string","anticipation",.3,.65,1,at=[.42,1.4,0],h=1.1,amp=.07,col="#f0e6d0"),
 L("Heavy arrow","arrow","trail",.65,.16,0,a=[.55,1.4,0],b=[1.75,1.15,0],stick=.8),
 L("Draft line","trail","trail",.65,.2,2,path=line([.55,1.4,0],[1.7,1.16,0]),width=.05,col="#8b8f94",core="#e8e8e8",style="thin"),
 P("Wood splinters","impact",.81,.7,36,1,at=TGT,dir=[-.7,.4,0],cone=.6,speed=[1,3.5],g=-9.8,life=[.35,.65],size=[.05,.04],spr=6,col="#9a7144",spin=12,bounce=.2),
 P("Fletching","residual",.81,.75,10,2,at=TGT,dir=[-.5,.7,0],cone=.8,speed=[.4,1.2],g=-1.5,drag=3,curl=.2,life=[.6,.75],size=[.07,.07],spr=8,col="#cfc6b4",spin=4),
 L("Puncture ring","ring","contact",.81,.14,0,at=TGT,r0=.03,r1=.35,w=.025,face="x",col="#ffe4c0")],"hum amplitude = draw strength"),
# ---------- Arcane Archer: energy arrow, glyph path ----------
E(21,"ArcaneArcher","SigilArrow","ศรอักขระ","Arcane","bow",.65,.75,2.0,[
 L("Waypoint sigils","glyphs","anticipation",.2,1.0,1,path=line([.7,1.4,0],[1.5,1.25,0]),count=3,spr=[12,12,12],size=.42,col="#9a7de0",stagger=.12,face="x"),
 P("String weave","anticipation",.15,.55,36,2,at=[.42,.85,0],shape="line",to=[.42,1.95,0],attract=[.55,1.4,0],life=[.2,.4],size=[.025,.008],spr=0,col="#b79cff",add=True),
 L("Energy bolt","trail","trail",.75,.2,0,path=line([.55,1.4,0],[2.2,1.15,0]),width=.13,col="#4d2f9c",core="#e4d6ff",style="sharp"),
 L("Path memory","helix","residual",.85,.8,2,a=[.55,1.4,0],b=[1.7,1.18,0],turns=1.5,r=.08,w=.012,col="#8b6ddb",strands=3),
 L("Seal stamp","decal","contact",.87,.75,0,at=TGT,size=.9,spr=12,col="#a88cf0",add=True,face="x",spin=-4),
 P("Seal burst","impact",1.3,.5,40,1,at=TGT,shape="ring",r=.4,face="x",radial=True,speed=[1,2],drag=3,life=[.2,.45],size=[.08,.02],spr=9,col="#cbb6ff",add=True)],"delayed detonation is a second cue from gameplay"),
E(22,"ArcaneArcher","TideArrow","ศรกระแสธาร","Water","bow",.6,.7,1.9,[
 P("Droplets condense","anticipation",.15,.55,45,2,at=[.55,1.4,0],shape="sphere",r=.55,implode=True,swirl=4,life=[.25,.45],size=[.02,.05],spr=7,col="#8fd0e0"),
 L("Water shaft","trail","trail",.7,.3,0,path=line([.55,1.4,0],[1.85,1.15,0],0,2),width=.16,col="#1f6c8a",core="#c8f0f8",style="flow"),
 P("Spray wake","trail",.7,.6,50,2,at=[.55,1.4,0],shape="line",to=[1.7,1.18,0],ordered=True,dir=[0,-.2,0],cone=1,speed=[.2,.9],g=-6,life=[.3,.55],size=[.03,.015],spr=7,col="#a5dbe8"),
 P("Burst sheet","impact",.84,.6,100,1,at=TGT,shape="ring",r=.08,face="x",radial=True,dir=[.4,0,0],cone=.2,speed=[1.5,3.4],g=-8,drag=1,life=[.25,.55],size=[.06,.02],spr=7,col="#9fd8e8",stretch=.025),
 L("Ripples","ring","residual",.95,.8,1,at=[1.7,.03,0],r0=.1,r1=1.0,w=.02,face="y",col="#8cc6d8"),
 L("Wet patch","decal","decal",.9,1.0,2,at=TFEET,size=1.1,spr=14,col="#0e2a33",grow=.25)],"sets a local wetness mask on the target material"),
# ---------- Tank: barrier, shockwave, stone ----------
E(23,"Tank","BulwarkDome","ปราการเกราะ","Light","guard",.3,.5,2.4,[
 L("Ground sigil ring","ring","anticipation",.1,.45,0,at=[0,.03,0],r0=1.8,r1=1.35,w=.04,face="y",col="#d8b26a"),
 L("Hex panels","dome","impact",.5,1.8,0,at=[0,0,0],r=1.35,col="#b8914f",stagger=.018,hits=[[1.1,1.1,.5]]),
 L("Blocked hit","flash","contact",1.1,.1,0,at=[1.2,1.1,.5],size=.7,spr=15,col="#ffe2a6"),
 P("Deflected shards","impact",1.1,.5,34,1,at=[1.3,1.1,.55],dir=[.8,.3,.4],cone=.6,speed=[1,3],g=-7,life=[.2,.45],size=[.03,.01],spr=6,col="#f2d495",add=True,spin=8),
 P("Settling grit","recovery",.5,1.2,40,2,at=[0,.05,0],shape="ring",r=1.35,dir=[0,1,0],cone=.2,speed=[.1,.5],g=-.5,life=[.6,1.1],size=[.1,.3],spr=2,flip=4,col="#7b6e5a",alpha=.55)],"block flash is driven by the damage-blocked cue at the hit location"),
E(24,"Tank","FaultLine","รอยแยกผืนดิน","Earth","slam",.55,.72,2.2,[
 L("Warning seam","trail","anticipation",.2,.55,0,path=line([.4,.04,0],[2.9,.04,0],0,3),width=.05,col="#8a5a26",core="#e0a860",style="thin"),
 L("Fissure","decals","decal",.72,1.45,0,at=[.8,0,0],step=[.55,0,0],count=4,size=.95,spr=11,col="#060403",stagger=.07),
 L("Rising teeth","shards","impact",.74,1.2,0,at=[.85,0,0],count=12,mesh="rock",grow=True,line=[2.2,0,0],scale=[1.4,3.0],col="#6b5f52",stagger=.035),
 P("Fissure dust","impact",.74,1.1,70,1,at=[.8,.05,0],shape="line",to=[2.9,.05,0],ordered=True,dir=[0,1,0],cone=.5,speed=[.6,1.8],drag=2,life=[.5,1.0],size=[.2,.65],spr=2,flip=4,col="#776a59"),
 P("Pebble spray","impact",.74,.8,50,2,at=[.8,.05,0],shape="line",to=[2.9,.05,0],ordered=True,dir=[0,1,0],cone=.6,speed=[1.5,3.5],g=-9.8,life=[.4,.7],size=[.035,.03],spr=6,col="#8c7e6c",spin=10,bounce=.25),
 L("Seam glow","flash","contact",.72,.12,2,at=[1.0,.15,0],size=.8,spr=0,col="#e08a3a"),
 L("Fault shake","shake","impact",.72,.6,1,amp=.08)],"teeth positions come from the same seed on every client"),
]
