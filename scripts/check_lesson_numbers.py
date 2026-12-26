"""Independent arithmetic checks against the displayed lesson answers."""
import math
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "tmp" / "lesson-review" / "numerical-checks.json"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

checks = []
def check(topic, name, value, shown, tolerance):
    checks.append(dict(topic=topic, name=name, calculated=value, displayed=shown,
                       passed=abs(value-shown) <= tolerance))

sin = lambda d: math.sin(math.radians(d))
cos = lambda d: math.cos(math.radians(d))
tan = lambda d: math.tan(math.radians(d))
sqrt = math.sqrt
G = 9.81  # m/s², the value used in every lesson and exercise

for name, value, shown, tol in [
    ('km/h',72/3.6,20,.05),
    ('Fx',20*cos(35),16.4,.05), ('Fy',20*sin(35),11.5,.05),
    ('asymmetric mean',sum([12.40,12.41,12.41,12.43,12.45])/5,12.42,.005),
    ('maximum deviation',max(abs(x-12.42) for x in [12.40,12.41,12.41,12.43,12.45]),.03,.005),
    ('interval lower endpoint',12.42-.03,12.39,.005),
    ('interval upper endpoint',12.42+.03,12.45,.005),
    ('endpoint midpoint',(12.40+12.45)/2,12.425,.0005),
    ('endpoint semirange',(12.45-12.40)/2,.025,.0005),
    ('ruler relative uncertainty',.03/12.42,.0024,.00005),
    ('speed',1.2/2.36,.508,.0005),
    ('speed uncertainty',(1.2/2.36)*(.01/1.2+.04/2.36),.013,.0005),
    ('integral',3*2+2**2,10,1e-10), ('signed area',2*3-1*2,4,1e-10),
    ('polar angle',math.degrees(math.atan2(3,4)),36.9,.05),
    ('polar x',5*cos(36.9),4,.005), ('polar y',5*sin(36.9),3,.005),
    ('tool v0x',10*cos(30),8.66,.005), ('tool v0y',10*sin(30),5,.005),
    ('tool unit x',3/5,.6,1e-10), ('tool unit y',4/5,.8,1e-10),
    ('unit modulus',math.hypot(6,-8),10,1e-10),
    ('unit x',6/10,.6,1e-10), ('unit y',-8/10,-.8,1e-10),
    ('unit check',.6**2+.8**2,1,1e-10),
    ('sum by components wrong unit modulus',math.hypot(6/-2,-8/-2),5,1e-10),
    ('vector sum x',4-1,3,0), ('vector sum y',3+2,5,0),
    ('dot product',4*-1+3*2,2,0),
    ('cross x',1*2-(-1)*3,5,0), ('cross y',-(2*2-(-1)*1),-5,0),
    ('cross z',2*3-1*1,5,0), ('cross check',2*5+1*-5+(-1)*5,0,0),
    ('missing minus check',2*5+1*5+(-1)*5,10,0),
    *[(f'secant [2;{b}]',(b*b/4-1)/(b-2),shown,1e-9) for b,shown in
      [(4,1.5),(3,1.25),(2.5,1.125),(2.25,1.0625),(2.1,1.025),(2.01,1.0025)]],
    ('tangent slope t/2 at 2',2/2,1,0),
    *[(f'rod x({t})',2*t**3-9*t**2+12*t,shown,0) for t,shown in [(0,0),(1,5),(2,4),(3,9)]],
    *[(f'rod v({t})',6*t**2-18*t+12,0,0) for t in (1,2)],
    ('rod secant [0,9;1]',(5-(2*.9**3-9*.9**2+12*.9))/.1,.32,1e-9),
    ('rod secant [1;1,1]',((2*1.1**3-9*1.1**2+12*1.1)-5)/.1,-.28,1e-9),
    ('extremum f(0)',0**3-3*0**2,0,0), ('extremum f(2)',2**3-3*2**2,-4,0),
    ('integral tool',2**2/2,2,0),
]: check('T0',name,value,shown,tol)

for name, value, shown, tol in [
    ('mean velocity',(5-2)/6,.5,.0005), ('mean speed',(6+3)/6,1.5,.005),
    ('pass origin',12/5,2.4,.005), ('meeting',60/3,20,.05),
    ('meeting position',-20+2*20,20,.05), ('same direction meeting',60/(2-1),60,.05),
    ('no future meeting',60/(2-3),-60,.05),
    ('stop',12/3,4,.005), ('stop position',100+12*4-1.5*4**2,124,.5),
    ('return position',100+12*6-1.5*6**2,118,.5),
    ('read santo grial turn',8/4,2,1e-10), ('read santo grial position',4+8*2-2*2**2,12,1e-10),
    ('maximum height time',18/G,1.83,.005),
    ('maximum height',1.5+18*(18/G)-G/2*(18/G)**2,18.0,.05),
    ('ground time',(-18-sqrt(18**2+6*G/2))/-G,3.75,.005),
    ('ground negative root',(-18+sqrt(18**2+6*G/2))/-G,-.0815,.00005),
    ('impact velocity',18-G*(18+sqrt(18**2+6*G/2))/G,-18.8,.05),
    ('return to hand',36/G,3.67,.005),
    ('reaction distance',20*.8,16,.05), ('braking distance',20*4-2.5*4**2,40,.05),
    ('total stop position',16+20*4-2.5*4**2,56,.05), ('total stop time',.8+20/5,4.8,.005),
    ('double speed distance',40*.8+40**2/10,192,.5),
    ('table acceleration',2*(12-10),4,.005), ('table prediction',10+2*4**2,42,.05),
]: check('T1',name,value,shown,tol)

vx,vy=12*cos(35),12*sin(35)
vyw=10*sin(20)
th=sqrt(2*1.25/G)
for name,value,shown,tol in [
    ('crossing',42/1.4,30,.05), ('drift',.6*42/1.4,18,.05),
    ('swimmer speed',math.hypot(.6,1.4),1.52,.005),
    ('horizontal time',th,.505,.0005),
    ('horizontal range',3*th,1.51,.005),
    ('impact speed',math.hypot(3,G*th),5.79,.005),
    ('impact angle',math.degrees(math.atan2(G*th,3)),58.8,.05),
    ('oblique vx',vx,9.83,.005), ('oblique vy',vy,6.88,.005),
    ('oblique time',2*vy/G,1.40,.005), ('oblique range',vx*2*vy/G,13.8,.05),
    ('oblique height',vy**2/(2*G),2.41,.005),
    ('complementary range',400*sin(60)/G,35.3,.05),
    ('30 degrees time',2*20*sin(30)/G,2.04,.005),
    ('30 degrees height',(20*sin(30))**2/(2*G),5.10,.005),
    ('60 degrees time',2*20*sin(60)/G,3.53,.005),
    ('60 degrees height',(20*sin(60))**2/(2*G),15.3,.05),
    ('window impact',(vyw+sqrt(vyw**2+4*G/2*8))/G,1.67,.005),
    ('window negative root',(vyw-sqrt(vyw**2+4*G/2*8))/G,-.975,.0005),
    ('window range',10*cos(20)*(vyw+sqrt(vyw**2+4*G/2*8))/G,15.7,.05),
    ('window peak',8+vyw**2/(2*G),8.60,.005),
    ('window ascending',(vyw-sqrt(vyw**2-4*G/2*.4))/G,.149,.0005),
    ('window descending',(vyw+sqrt(vyw**2-4*G/2*.4))/G,.549,.0005),
    ('window x1',10*cos(20)*(vyw-sqrt(vyw**2-4*G/2*.4))/G,1.40,.005),
    ('window x2',10*cos(20)*(vyw+sqrt(vyw**2-4*G/2*.4))/G,5.16,.005),
    ('wheel omega',8*math.pi,25.1,.05), ('wheel speed',.35*8*math.pi,8.8,.005),
    ('wheel normal acceleration',.35*(8*math.pi)**2,221,.5),
    ('half radius acceleration',.175*(8*math.pi)**2,111,.5),
    ('angular stop turns',50/(2*math.pi),7.96,.005),
    ('angular acceleration magnitude at 2s',math.hypot(.8,.2*12**2),28.8,.05),
]: check('T2',name,value,shown,tol)

for name,value,shown,tol in [
    ('opposed forces',(3-1)/.25,8,.005),
    ('normal upward',2*G-10*sin(30),14.6,.05), ('normal downward',2*G+10*sin(30),24.6,.05),
    ('incline acceleration',G*sin(20),3.355,.0005),
    ('incline stop time',2.6/(G*sin(20)),.775,.0005),
    ('incline distance',2.6**2/(2*G*sin(20)),1.01,.005),
    ('incline height',2.6**2/(2*G),.345,.0005),
    ('descent acceleration',G*sin(30),4.91,.0051),
    ('descent time',sqrt(2*.6/(G*sin(30))),.495,.0005), ('descent speed',sqrt(2*G*sin(30)*.6),2.43,.005),
    ('pulley acceleration',.2*G/(.1+.2),6.54,.005),
    ('pulley tension',.1*.2*G/(.1+.2),.654,.0005),
    ('pulley normal',.1*G,.981,.0005),
    ('equal masses acceleration',.1*G/.2,4.91,.0051), ('equal masses tension',.1*.1*G/.2,.491,.0005),
    ('conical tension',.2*G/cos(30),2.27,.005),
    ('conical speed',sqrt(.5*G*tan(30)),1.68,.005),
]: check('T3',name,value,shown,tol)

for name,value,shown,tol in [
    ('normal',2*G,19.6,.05),
    ('static threshold',.4*2*G,7.85,.005), ('kinetic friction',.3*2*G,5.89,.005),
    ('kinetic acceleration',(7-.3*2*G)/2,.557,.0005),
    ('free deceleration',.3*G,2.94,.005), ('stop time',3/(.3*G),1.02,.005),
    ('stop distance',3**2/(2*.3*G),1.53,.005),
    ('incline weight parallel',.3*G*sin(25),1.24,.005),
    ('incline normal',.3*G*cos(25),2.67,.005),
    ('incline static max',.5*.3*G*cos(25),1.33,.005),
    ('incline kinetic friction',.35*.3*G*cos(25),.934,.0005),
    ('incline downhill acceleration',G*(sin(25)-.35*cos(25)),1.03,.005),
    ('incline uphill acceleration',G*(sin(25)+.35*cos(25)),7.26,.005),
    ('critical angle',math.degrees(math.atan(.5)),26.6,.05),
    ('flat curve',sqrt(.8*G*30),15.3,.05), ('banked curve',sqrt(30*G*tan(10)),7.20,.005),
    ('wet curve',sqrt(.5*G*30),12.1,.05),
    ('spring equilibrium',.2*G/100,.0196,.00005), ('spring acceleration',(.2*G-100*(.2*G/100+.01))/.2,-5,.005),
    ('pendulum fit',4*math.pi**2/4.015,9.83,.005),
    ('pendulum discrepancy',4*math.pi**2/4.015-G,.02,.005),
    ('spring fit',4*math.pi**2/11.7,3.37,.005), ('effective mass',.0664/11.7,.00568,.000005),
    ('squared period',.983**2,.966,.0005),
]: check('T4',name,value,shown,tol)

wf=8*6*cos(30)
wpush=-.3*(G+8*sin(30))*6
wpull=-.3*(G-8*sin(30))*6
for name,value,shown,tol in [
    ('applied work',wf,41.6,.05), ('pushing normal',G+8*sin(30),13.8,.05),
    ('pushing friction work',wpush,-24.9,.05),
    ('pushing speed',sqrt(2*(4.5+wf+wpush)),6.51,.005),
    ('pulling normal',G-8*sin(30),5.81,.005), ('pulling friction work',wpull,-10.5,.05),
    ('pulling speed',sqrt(2*(4.5+wf+wpull)),8.44,.005),
    ('variable force max kinetic',6*3-3**2,9,.005),
    ('variable force final speed',sqrt(6*4-4**2),2.83,.005),
    ('elevator useful power',50*G*.4,196,.5), ('elevator input energy',50*G*4/.8,2450,5),
    ('elevator useful energy',50*G*4,1960,5),
    ('throw kinetic',.5*.5*12**2,36,.05), ('throw potential at 5m',.5*G*5,24.5,.05),
    ('throw speed at 5m',sqrt(2*(36-.5*G*5)/.5),6.77,.005),
    ('throw peak',36/(.5*G),7.34,.005), ('reference shift',.5*G*2,9.81,.005),
    ('fall initial energy',1*G*10,98.1,.05),
    ('free fall kinetic at 4m',G*10-G*4,58.9,.05),
    ('resistance at 4m',G*10-2*(10-4)-G*4,46.9,.05),
    ('free fall final speed',sqrt(2*G*10),14.0,.05), ('resisted final speed',sqrt(2*(G*10-20)),12.5,.05),
    ('spring energy',.5*100*.2**2,2,.005), ('spring speed',sqrt(2*2/.5),2.83,.005),
    ('ramp height',2/(.5*G),.408,.0005), ('ramp 30 distance',2/(.5*G)/sin(30),.815,.0005),
    ('ramp 60 distance',2/(.5*G)/sin(60),.471,.0005),
    ('rough approach loss',.2*.5*G*.5,.491,.0005), ('rough approach height',(2-.2*.5*G*.5)/(.5*G),.308,.0005),
    ('system balance',4+18-12,10,.05), ('lifting work',2*G*3,58.9,.05),
]: check('T5',name,value,shown,tol)

def collision(m1,m2,u1,u2,e):
    p=m1*u1+m2*u2
    v1=(p-m2*e*(u1-u2))/(m1+m2)
    v2=v1+e*(u1-u2)
    return v1,v2,.5*m1*v1**2+.5*m2*v2**2
v1,v2,k=collision(.5,.3,4,-6,.4)
for name,value,shown,tol in [
    ('rebound impulse',.2*(5-(-10)),3,.005), ('short pulse average',3/.02,150,.5),
    ('long pulse average',3/.1,30,.05), ('short triangle area',.5*.02*300,3,.005),
    ('long triangle area',.5*.1*60,3,.005),
    ('plasticine kinetic final',.5*.75*(10/3)**2,4.17,.005),
    ('plasticine loss',12.5-.5*.75*(10/3)**2,8.33,.005),
    ('plasticine deceleration',.2*G,1.96,.005),
    ('plasticine stopping distance',(10/3)**2/(2*.2*G),2.83,.005),
    ('external impulse percentage',1.5*.01/2.5*100,.6,.0005),
    ('skater velocity',-60*2/40,-3,.005), ('skater energy',.5*60*2**2+.5*40*3**2,300,.5),
    ('collision v1',v1,-1.25,.005), ('collision v2',v2,2.75,.005),
    ('collision kinetic',k,1.525,.0005), ('collision loss',9.4-k,7.88,.0050001),
    ('adhesion speed',(.5*4+.3*-6)/.8,.25,.0005),
    ('adhesion energy',.5*.8*.25**2,.025,.00005),
]: check('T6',name,value,shown,tol)
for e, answers in [(0,(8,8,64)),(.5,(7,9,65)),(1,(6,10,68))]:
    for name,value,shown in zip(['v1','v2','energy'],collision(1,1,10,6,e),answers):
        check('T6',f'e={e} {name}',value,shown,1e-10)
for name,value,shown in zip(['v1','v2'],collision(1,4,10,6,1)[:2],(3.6,7.6)):
    check('T6','unequal elastic '+name,value,shown,1e-10)

# T7 uses the data printed on its first page.
GN, MT, RT, ML, RL = 6.67e-11, 5.97e24, 6.37e6, 7.35e22, 1.74e6
GMT, GML, DAY = GN*MT, GN*ML, 86400
moon = 3.84e8
null = moon/(1+sqrt(ML/MT))
asteroid = GN*1e15/5000**2
perigee, apogee = 7.00e6, 2.10e7
va = sqrt(GMT*(1/perigee-1/apogee)/4)
fall = GMT*500*(1/RT-1/(RT+4e5))
low, high = RT+4e5, RT+8e5
year = 365.25*DAY
for name,value,shown,tol in [
    ('surface field',GMT/RT**2,9.81,.005), ('moon radius ratio',moon/RT,60.3,.05),
    ('moon expected acceleration',9.81/60.3**2,2.70e-3,.005e-3),
    ('moon real acceleration',(2*math.pi/(27.3*DAY))**2*moon,2.72e-3,.0051e-3),
    ('field at 2R',9.81/4,2.45,.005), ('field at 3R',9.81/9,1.09,.005),
    ('field at 400 km',GMT/low**2,8.69,.005), ('field fraction at 400 km',(RT/low)**2,.89,.007),
    ('null point',null,3.46e8,.005e8), ('null point to moon',moon-null,3.84e7,.005e7),
    ('null point potential',-GMT/null-GML/(moon-null),-1.28e6,.005e6),
    ('asteroid field',asteroid,2.67e-3,.005e-3), ('asteroid total',1.6*asteroid,4.27e-3,.005e-3),
    ('probe force',200*1.6*asteroid,.854,.0005),
    ('fall energy',fall,1.85e9,.005e9), ('fall speed',sqrt(2*fall/500),2.72e3,.005e3),
    ('mgh estimate',500*G*4e5,1.96e9,.005e9), ('mgh excess',500*G*4e5/fall-1,.06,.005),
    ('orbit speed',sqrt(GMT/6.87e6),7.61e3,.005e3),
    ('orbit period',2*math.pi*sqrt(6.87e6**3/GMT),5.67e3,.005e3),
    ('orbit turns',DAY/(2*math.pi*sqrt(6.87e6**3/GMT)),15.2,.05),
    ('geostationary radius',(GMT*DAY**2/(4*math.pi**2))**(1/3),4.22e7,.005e7),
    ('geostationary height',(GMT*DAY**2/(4*math.pi**2))**(1/3)-RT,3.59e7,.005e7),
    ('ellipse apogee speed',va,3.08e3,.005e3), ('ellipse perigee speed',3*va,9.24e3,.005e3),
    ('ellipse period',2*math.pi*sqrt(((perigee+apogee)/2)**3/GMT),1.65e4,.005e4),
    ('ellipse energy check',(3*va)**2/2-GMT/perigee,-GMT/(perigee+apogee),1),
    ('block 6 orbit field',GMT/6.87e6**2,8.44,.005), ('block 6 ground energy',-GMT*200/RT,-1.250e10,.0005e10),
    ('block 6 orbit energy',-GMT*200/(2*6.87e6),-5.80e9,.005e9), ('block 6 launch energy',GMT*200*(1/RT-1/(2*6.87e6)),6.71e9,.005e9),
    ('block 6 launch speed',sqrt(2*GMT*(1/RT-1/(2*6.87e6))),8.19e3,.005e3), ('block 6 field ratio',(1/4)**2,1/16,1e-12),
    ('circular at perigee',sqrt(GMT/perigee),7.54e3,.005e3),
    ('sun mass',4*math.pi**2*1.5e11**3/(GN*year**2),2.01e30,.005e30), ('mars year',1.52**1.5,1.87,.005),
    ('earth escape',sqrt(2*GMT/RT),1.12e4,.005e4), ('moon escape',sqrt(2*GML/RL),2.37e3,.005e3),
    ('moon launch height',1/(1/RL-1500**2/(2*GML))-RL,1.16e6,.005e6),
    ('moon launch residual speed',sqrt(3000**2-2*GML/RL),1.83e3,.005e3),
    ('raise orbit energy',GMT*500*(1/low-1/high),1.64e9,.005e9),
    ('raise orbit potential',GMT*1000*(1/low-1/high),3.28e9,.005e9),
    ('low orbit speed',sqrt(GMT/low),7.67e3,.005e3), ('high orbit speed',sqrt(GMT/high),7.45e3,.005e3),
]: check('T7',name,value,shown,tol)

slope = (4.04-1.61)/(1.00-.400)
chair_k = 4*math.pi**2*12/.9**2
string_v = 2*.33*440
for name,value,shown,tol in [
    ('omega',2*math.pi/.8,7.85,.005), ('start position',.04*sin(30),.02,1e-10),
    ('max speed',.04*2.5*math.pi,.314,.0005), ('max acceleration',.04*(2.5*math.pi)**2,2.47,.005),
    ('chair spring',chair_k,585,.5), ('astronaut mass',chair_k*2.2**2/(4*math.pi**2)-12,59.7,.05),
    *[(f'pendulum T2 {t}',t*t,shown,.005) for t,shown in [(1.27,1.61),(1.55,2.40),(1.79,3.20),(2.01,4.04)]],
    ('pendulum slope',slope,4.05,.005), ('pendulum g',4*math.pi**2/slope,9.75,.005),
    ('pendulum g error',1-9.75/G,.006,.0005),
    ('oscillator energy',.5*50*.1**2,.25,1e-10), ('oscillator max speed',sqrt(2*.25/.5),1,1e-10),
    ('oscillator omega check',.1*sqrt(50/.5),1,1e-10), ('oscillator Ep',.5*50*.06**2,.09,1e-10),
    ('oscillator speed at 6 cm',sqrt(2*.16/.5),.8,1e-10), ('equal energies',10/sqrt(2),7.07,.005),
    ('wave length',4/5,.8,1e-10), ('wave number over pi',2/.8,2.5,1e-10),
    ('vibration speed',.02*10*math.pi,.628,.0005), ('phase gap over pi',2.5*.2,.5,1e-10),
    ('read wave length',2/(1/2),4,1e-10), ('read wave speed',4*2,8,1e-10),
    ('water path ratio',(47.5-40)/(50/10),1.5,1e-10), ('water path ratio 20 Hz',7.5/(50/20),3,1e-10),
    ('string speed',string_v,290,.5), ('string third harmonic',3*440,1320,0),
    ('string shorter length',string_v/(2*523),.278,.0005), ('string shortening cm',33-100*string_v/(2*523),5.2,.05),
]: check('T8',name,value,shown,tol)

sound=340
alarm=.02/(4*math.pi*25)
level=lambda i: 10*math.log10(i/1e-12)
for name,value,shown,tol in [
    ('air wavelength',sound/440,.773,.0005), ('water wavelength',1480/440,3.36,.005), ('echo',sound*1.5/2,255,1e-10),
    ('double distance dB',20*math.log10(2),6.0,.05), ('two sources dB',10*math.log10(2),3.0,.05),
    ('alarm intensity',alarm,6.37e-5,.005e-5), ('alarm level',level(alarm),78,.05),
    ('alarm distance',sqrt(.02/(4*math.pi*1e-6)),39.9,.05), ('three alarms',level(3*alarm),82.8,.05),
    ('level ratio',10**.3,1.995,.0005), ('sound meter distance',10/(10**.3-1),10,.05),
    ('open tube',sound/(2*.5),340,1e-10), ('closed tube',sound/(4*.5),170,1e-10),
    ('closed tube third',3*sound/2,510,1e-10), ('closed tube fifth',5*sound/2,850,1e-10),
    ('resonance speed',2*(.491-.159)*512,340,.5),
    ('speaker silence 1',sound/200/4,.425,1e-10), ('speaker silence 2',3*sound/200/4,1.28,.0051), ('speaker silence 3',5*sound/200/4,2.13,.0051),
    ('siren approaching',700*340/315,756,.5), ('siren receding',700*340/365,652,.5),
    ('train speed',sound*(480-420)/(480+420),22.7,.05), ('train speed km/h',sound/15*3.6,81.6,.05),
]: check('T9',name,value,shown,tol)

KE,QE,ME,MP,MU0 = 9e9,1.602e-19,9.11e-31,1.67e-27,4e-7*math.pi
E1,E2 = KE*5e-9/.05**2, KE*1.6e-9/.04**2
electron_a = QE*4000/ME
electron_t = .05/2e7
proton_v = sqrt(2*QE*500/MP)
neon = lambda u: u*1.66e-27*5e4/(QE*.2)
for name,value,shown,tol in [
    ('E1',E1,1.8e4,1e-6), ('E2',E2,9e3,1e-6), ('Ex',.8*E1-E2,5.4e3,1e-6), ('Ey',-.6*E1,-10.8e3,1e-6),
    ('E total',math.hypot(.8*E1-E2,.6*E1),1.21e4,.005e4), ('force x',-2e-9*(.8*E1-E2),-1.08e-5,1e-12), ('force y',2e-9*.6*E1,2.16e-5,1e-12),
    ('zero field same sign',4/.2**2-1/.1**2,0,1e-9), ('zero field opposite sign',4/.6**2-1/.3**2,0,1e-9),
    ('potential',KE*(5e-9/.05-1.6e-9/.04),540,1e-9), ('work of the field',-2e-6*540,-1.08e-3,1e-12),
    ('electron acceleration',electron_a,7.03e14,.005e14), ('electron time',electron_t,2.5e-9,1e-15),
    ('electron deflection',.5*electron_a*electron_t**2,2.2e-3,.005e-3), ('electron vy',electron_a*electron_t,1.76e6,.005e6),
    ('electron tan',electron_a*electron_t/2e7,.0879,.00005), ('electron angle',math.degrees(math.atan(electron_a*electron_t/2e7)),5.02,.005),
    ('drop charge',4.9e-15*G/1e5,4.81e-19,.005e-19), ('drop electrons',4.9e-15*G/1e5/QE,3,.005),
    ('alpha energy',5e6*QE,8.01e-13,.005e-13), ('alpha distance',KE*158*QE/5e6,4.56e-14,.005e-14),
    ('proton speed',proton_v,3.1e5,.005e5), ('proton radius',MP*proton_v/(QE*.1),3.23e-2,.005e-2), ('proton period',2*math.pi*MP/(QE*.1),6.55e-7,.005e-7),
    ('neon 20',neon(20),.0518,.00005), ('neon 22',neon(22),.0570,.00005), ('neon separation',2*(neon(22)-neon(20)),.0104,.00005),
    ('midpoint B',MU0/(2*math.pi)*2/.04,1e-5,1e-12), ('zero B',5/5-3/3,0,1e-12), ('force per metre',MU0*15/(2*math.pi*.08),3.75e-5,1e-12),
    ('floating wire',.0981/.05,1.96,.005), ('solenoid',MU0*500/.25*2,5.03e-3,.005e-3),
]: check('T10',name,value,shown,tol)

coil_s = math.pi*.04**2
for name,value,shown,tol in [
    ('loop flux',.3*.01,3e-3,1e-12), ('tilted loop flux',.3*.01*cos(60),1.5e-3,1e-12),
    ('coil area',coil_s,5.03e-3,.005e-3), ('coil emf',200*coil_s*.4/.08,5.03,.005), ('coil current',200*coil_s*.4/.08/10,.503,.0005),
    ('varying field emf',2*100*.04*.05*3,1.2,1e-10), ('rod emf',.4*.25*3,.3,1e-10), ('rod current',.3/.6,.5,1e-10),
    ('rod force',.5*.25*.4,.05,1e-10), ('rod power',.05*3-.5**2*.6,0,1e-10), ('crossing emf',.5*.1*2,.1,1e-10),
    ('crossing energy',.5**2*.2*2*.1/2,5e-3,1e-10), ('alternator omega',100*math.pi,314,.5),
    ('alternator emf',100*.25*.02*100*math.pi,157,.5), ('alternator double',100*.25*.02*200*math.pi,314,.5),
    ('mains peak',230*sqrt(2),325,.5), ('charger turns',920*12/230,48,1e-10), ('charger I1',36/230,.157,.0005),
    ('block 6 total flux',50*.2*.01,.1,1e-12), ('block 6 changing B',.1/.04,2.5,1e-10), ('block 6 changing S',50*.2*.1*.5,.5,1e-10),
    ('block 6 turning coil',.1*2*math.pi*10,6.28,.005), ('block 6 exit time',.1/.5,.2,1e-10),
    ('line loss 1 kV',100**2*2/1e5,.2,1e-10), ('line loss 20 kV',5**2*2/1e5,.0005,1e-10),
]: check('T11',name,value,shown,tol)

C0,EPS0 = 3e8,8.85e-12
sun_e = sqrt(2*1000/(C0*EPS0))
for name,value,shown,tol in [
    ('light speed',1/sqrt(4e-7*math.pi*EPS0),3e8,.005e8), ('red frequency',C0/6e-7,5e14,1e3),
    ('wave number',2*math.pi/6e-7,1.05e7,.005e7), ('omega',2*math.pi*5e14,3.14e15,.005e15), ('B amplitude',120/C0,4e-7,1e-15),
    ('radio wave speed',1e8*3,3e8,1e-3), ('radio B',6/C0,2e-8,1e-16), ('FM wavelength',C0/98.1e6,3.06,.005),
    ('wifi wavelength',C0/2.45e9,.122,.0005), ('green frequency',C0/550e-9,5.45e14,.005e14), ('radar',C0*2e-4/2,3e4,1e-6),
    ('moon',3.84e8/C0,1.28,1e-10), ('sun E',sun_e,868,.5), ('sun B',sun_e/C0,2.89e-6,.005e-6), ('earth ratio',5e-5/(sun_e/C0),17,.5),
    ('antenna 100 m',20/(4*math.pi*1e4),1.59e-4,.005e-4), ('antenna 200 m',20/(4*math.pi*4e4),3.98e-5,.005e-5),
]: check('T12',name,value,shown,tol)

gamma = lambda b: 1/sqrt(1-b*b)
MUON = gamma(.995)
MEV = 1.602e-13
rest = 9.11e-31*9e16
g1 = 1+MEV/rest
for name,value,shown,tol in [
    *[(f'gamma {b}',gamma(b),shown,tol) for b,shown,tol in [(.1,1.005,.0005),(.5,1.15,.005),(.6,1.25,1e-9),(.8,1.67,.005),(.9,2.29,.005),(.99,7.09,.005)]],
    ('plane gamma',250**2/(2*9e16),3.47e-13,.005e-13), ('plane delay',250**2/(2*9e16)*36000,1.25e-8,.005e-8),
    ('muon classical',.995*3e8*2.2e-6,657,.5), ('muon gamma',MUON,10.0,.05), ('muon life',MUON*2.2,22,.05),
    ('muon range',MUON*.995*3e8*2.2e-6,6.58e3,.005e3), ('muon atmosphere',10/MUON,1,.005),
    ('trip crew',10/gamma(.8),6,1e-9), ('trip length',8/gamma(.8),4.8,1e-9),
    ('electron newton',sqrt(2*MEV/9.11e-31),5.93e8,.005e8), ('electron rest J',rest,8.2e-14,.005e-14), ('electron rest MeV',rest/MEV,.512,.0005),
    ('electron gamma',g1,2.95,.005), ('electron beta',sqrt(1-1/g1**2),.941,.0005), ('electron speed',3e8*sqrt(1-1/g1**2),2.82e8,.005e8),
    ('sun mass loss',3.83e26/9e16,4.26e9,.005e9), ('kinetic equals rest',sqrt(3)/2,.866,.0005),
]: check('T13',name,value,shown,tol)

HP = 6.63e-34
HC = HP*3e8
photon = HC/4e-7
kin = photon/QE-2.28
planck = QE*1.66/4e14
bohr_r = HP**2/(4*math.pi**2*KE*ME*QE**2)
pe = sqrt(2*ME*QE*100)
for name,value,shown,tol in [
    ('laser photon J',HC/650e-9,3.06e-19,.005e-19), ('laser photon eV',HC/650e-9/QE,1.91,.005), ('laser photons',5e-3/(HC/650e-9),1.63e16,.005e16),
    ('sodium threshold',HC/(2.28*QE),545e-9,.5e-9), ('sodium photon J',photon,4.97e-19,.005e-19), ('sodium photon eV',photon/QE,3.10,.005),
    ('sodium kinetic eV',kin,.824,.0005), ('sodium kinetic J',kin*QE,1.32e-19,.005e-19), ('sodium speed',sqrt(2*kin*QE/ME),5.38e5,.005e5),
    ('planck slope',planck,6.65e-34,.005e-34), ('planck work',planck*6e14/QE-.2,2.29,.005),
    ('electron momentum',pe,5.4e-24,.005e-24), ('electron wavelength',HP/pe,1.23e-10,.005e-10), ('ball wavelength',HP/(.0577*50),2.3e-34,.005e-34),
    ('bohr radius nm',bohr_r*1e9,.0529,.00005), ('ground level',KE*QE**2/(2*bohr_r)/QE,13.6,.05), ('level 2',13.6/4,3.4,1e-9), ('level 3',13.6/9,1.51,.005),
    ('red line eV',13.6*5/36,1.89,.005), ('red line J',13.6*5/36*QE,3.03e-19,.005e-19), ('red line nm',HC/(13.6*5/36*QE)*1e9,657,.5),
    ('lyman nm',HC/(13.6*.75*QE)*1e9,122,.5), ('ionisation nm',HC/(13.6*QE)*1e9,91.3,.05),
    ('electron uncertainty',HP/(4*math.pi*ME*1e-10),5.79e5,.005e5), ('ball uncertainty',HP/(4*math.pi*.0577*1e-6),9.14e-28,.005e-28),
]: check('T14',name,value,shown,tol)

helium = 2*1.007276+2*1.008665-4.001506
iodine = math.log(2)/(8.02*86400)
iodine_n = 1e-6/131*6.022e23
fission = 235.043930-140.914411-91.926156-2*1.008665
fusion = 2.014102+3.016049-4.002602-1.008665
grams = 6.022e23/235.04
for name,value,shown,tol in [
    ('nuclear density',1.66e-27/(4/3*math.pi*1.2e-15**3),2.3e17,.05e17), ('helium defect',helium,.030376,1e-9),
    ('helium binding',931.5*helium,28.3,.05), ('helium per nucleon',931.5*helium/4,7.07,.005),
    ('iodine constant',iodine,1e-6,.005e-6), ('iodine nuclei',iodine_n,4.6e15,.005e15), ('iodine activity',iodine*iodine_n,4.6e9,.005e9),
    ('iodine 30 d',iodine*iodine_n*2**(-30/8.02),3.44e8,.005e8), ('iodine fraction',2**(-30/8.02),.0748,.00005), ('iodine 1 percent',8.02*math.log2(100),53.3,.05),
    ('carbon age',-math.log(.6)/math.log(2)*5730,4.22e3,.005e3),
    ('fission defect',fission,.186033,1e-9), ('fission energy',931.5*fission,173,.5), ('fission energy long',931.5*fission,173.3,.05),
    ('uranium nuclei',grams,2.56e21,.005e21), ('uranium gram',grams*931.5*fission*1.602e-13,7.11e10,.005e10), ('coal tonnes',7.11e10/3e7/1000,2.37,.005),
    ('fusion defect',fusion,.018884,1e-9), ('fusion energy',931.5*fusion,17.6,.05), ('fusion per nucleon',931.5*fusion/5,3.52,.005), ('fission per nucleon',931.5*fission/236,.734,.0005),
    ('annihilation photon',9.11e-31*9e16,8.2e-14,.005e-14), ('annihilation MeV',9.11e-31*9e16/1.602e-13,.512,.0005), ('annihilation wavelength',HC/(9.11e-31*9e16),2.43e-12,.005e-12),
]: check('T15',name,value,shown,tol)

asin = lambda x: math.degrees(math.asin(x))
image = lambda s,f: 1/(1/f+1/s)
mirror = lambda s,f: 1/(1/f-1/s)
fibre = 90-asin(1.46/1.48)
for name,value,shown,tol in [
    ('snell sine',sin(40)/1.33,.483,.0005), ('snell angle',asin(sin(40)/1.33),28.9,.05), ('water speed',3e8/1.33,2.26e8,.005e8), ('water wavelength',600/1.33,451,.5),
    ('water critical',asin(1/1.33),48.8,.05), ('glass critical',asin(1/1.5),41.8,.05), ('fibre critical',90-fibre,80.6,.05), ('fibre axis',fibre,9.43,.005),
    ('fibre sine',1.48*sin(fibre),.242,.0005), ('fibre entry',asin(1.48*sin(fibre)),14.0,.05),
    ('red ray',asin(sin(50)/1.51),30.49,.005), ('violet ray',asin(sin(50)/1.53),30.05,.005), ('dispersion',asin(sin(50)/1.51)-asin(sin(50)/1.53),.44,.005),
    ('fringes',6.33e-7*1.5/2e-4,4.75e-3,.005e-3), ('lens 15 cm',image(-15,10),30,1e-9), ('lens 15 cm A',image(-15,10)/-15,-2,1e-9),
    ('lens 6 cm',image(-6,10),-15,1e-9), ('lens 6 cm A',image(-6,10)/-6,2.5,1e-9), ('diverging',image(-15,-10),-6,1e-9), ('diverging A',image(-15,-10)/-15,.4,1e-9),
    ('concave',mirror(-30,-20),-60,1e-9), ('concave A',-mirror(-30,-20)/-30,-2,1e-9), ('convex',mirror(-30,20),12,1e-9), ('convex A',-mirror(-30,20)/-30,.4,1e-9),
    ('myopia',1/-.5,-2,1e-9), ('hyperopia',1/-1-1/-.25,3,1e-9), ('magnifier',25/5,5,1e-9),
]: check('T16',name,value,shown,tol)

OUTPUT.write_text(json.dumps(checks,indent=2),encoding='utf8')
failed=[c for c in checks if not c['passed']]
print(f'{len(checks)} numerical checks; {len(failed)} failures')
for item in failed: print(item)
assert not failed
