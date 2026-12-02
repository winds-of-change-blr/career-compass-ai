import textwrap, html
W,H=1600,1120
out=[]
def esc(s): return html.escape(s)
def text(x,y,s,size=14,weight='normal',fill='#1e293b',anchor='start',style=''):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {style}>{esc(s)}</text>')
def para(x,y,s,width,size=13.5,fill='#334155',lh=None,weight='normal'):
    lh=lh or size*1.38
    chars=int(width/(size*0.52))
    lines=[]
    for p in s.split('\n'): lines+=textwrap.wrap(p,chars) or ['']
    for i,l in enumerate(lines): text(x,y+i*lh,l,size,weight,fill)
    return y+len(lines)*lh
def rect(x,y,w,h,fill,stroke,r=10,sw=1.5,dash=''):
    d=f'stroke-dasharray="{dash}"' if dash else ''
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {d}/>')
def arrow(pts,color='#475569',label=None,lx=None,ly=None,dash='',anchor='middle'):
    d='M'+' L'.join(f'{x},{y}' for x,y in pts)
    da=f'stroke-dasharray="{dash}"' if dash else ''
    mid={'#475569':'a','#0f766e':'t','#b45309':'m','#3730a3':'i'}[color]
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" {da} marker-end="url(#{mid})"/>')
    if label:
        tw=len(label)*6.4+12
        bx = lx - tw/2 if anchor=='middle' else lx-6
        out.append(f'<rect x="{bx}" y="{ly-14}" width="{tw}" height="20" rx="4" fill="#ffffff" opacity="0.95"/>')
        text(lx,ly,label,12,'bold',color,anchor)
def badge(x,y,s,fill,color):
    w=len(s)*7+16
    rect(x,y,w,22,fill,color,11,1)
    text(x+w/2,y+15,s,11.5,'bold',color,'middle')
    return w
def hitl(cx,cy):
    out.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="#b45309"/>')
    text(cx,cy+5,'H',14,'bold','#ffffff','middle')

EMP=('#eef0fb','#3730a3'); AI=('#e6f4f1','#0f766e'); HUM=('#fdf3e3','#b45309'); RED=('#fdecec','#b91c1c')

# title
text(40,52,'Career Compass AI: Concept of Operations',26,'bold','#0f172a')
text(40,80,'How employees, managers and L&D use the system across the three career transitions. The AI drafts; people decide.',15,'normal','#475569')
# column headers
for x,w,s,c in [(40,370,'1. People the plans are for',EMP[1]),(470,600,'2. Career Compass AI drafts',AI[1]),(1190,370,'3. People who decide',HUM[1])]:
    text(x,122,s,17,'bold',c)
    out.append(f'<line x1="{x}" y1="132" x2="{x+w}" y2="132" stroke="{c}" stroke-width="3"/>')

# persona cards
personas=[
 ('A','Onboarding','New hire',
  'Starts when the offer is accepted (nightly batch), then again at the Week-1 check-in when the manager logs the "unsaid" duties.',
  'Gets: an onboarding plan that covers JD gaps, interview improvement areas and unsaid duties.'),
 ('B','Promotion','Promotion candidate',
  'Starts in the quarterly promotion sweep (batch) or when nominated (on demand).',
  'Gets: a development plan to the target role with a higher bar. Never a "ready / not ready" verdict.'),
 ('C','Stack shift / PoC','PoC or short-assignment engineer',
  'Starts when tagged to a PoC with a brief, KT notes and a hard demo date (on demand).',
  'Gets: a compressed, must-have plan whose evaluation is the PoC demo itself.'),
]
ys=[150,330,510]; cardh=165
for (k,trk,who,trig,gets),y in zip(personas,ys):
    rect(40,y,370,cardh,EMP[0],EMP[1])
    bw=badge(56,y+14,f'Track {k}: {trk}','#ffffff',EMP[1])
    text(56,y+58,who,16,'bold','#1e1b4b')
    yy=para(56,y+80,trig,340,13)
    para(56,yy+4,gets,340,13,'#1e1b4b',weight='bold')
# employee events card
y=700
rect(40,y,370,110,'#ffffff',EMP[1],10,1.5,'6 4')
text(56,y+26,'Anyone: life and work change',15,'bold','#1e1b4b')
para(56,y+48,'Employee raises leave or travel. Manager raises a release crunch, quarter-end, shift duty or a moved PoC deadline.',340,13)

# AI panel
rect(470,150,600,660,'#f8fbfa',AI[1],14,2)
steps=[
 (165,'Gather and check the evidence',
  'Reads resumes, interview feedback, JDs, appraisals and 360s, Week-1 notes, PoC briefs, KT docs and transcripts, plus leave and calendar feeds. Quality gates mask personal data and hold back incomplete or unsafe records instead of guessing.'),
 (325,'Find the real gaps',
  'Compares the evidence with the target role or platform, picks out unsaid duties that the JD misses, and scores each skill gap with its source. Leave, shifts and workload never change these scores.'),
 (485,'Draft the plan and how it will be judged',
  'Orders modules so prerequisites come first and fits dates to the hours the person really has. Each module gets a practical task or demo, a rubric, a pass mark and a named reviewer. Everything is saved as a DRAFT with the reason for each module.'),
 (655,'Re-plan when the schedule changes',
  'A leave, crunch or deadline event creates a new plan version with a before-and-after diff. Content and pass marks stay the same; only dates move. If a hard deadline is now missed, it flags "at risk" and suggests options.'),
]
hs=[140,140,150,140]
for i,((y,t,b),h) in enumerate(zip(steps,hs)):
    rect(490,y,560,h,AI[0],AI[1],10,1.5)
    out.append(f'<circle cx="518" cy="{y+28}" r="15" fill="{AI[1]}"/>')
    text(518,y+33,str(i+1),15,'bold','#ffffff','middle')
    text(544,y+34,t,16,'bold','#134e4a')
    para(512,y+60,b,525,13.5)
for y1,y2 in [(305,325),(465,485),(635,655)]:
    arrow([(770,y1),(770,y2-2)],AI[1])

# human cards
hum=[
 (150,150,'Manager (hiring, reporting or PoC)','Reviews the draft, then approves or edits it. Chooses what to do when a plan is at risk. Signs off the final evaluation.','Receives: draft plans (3), new versions with diff (4)'),
 (320,110,'SME assessor','Scores the practical task or PoC demo against the rubric.','Receives: rubric per module (3)'),
 (450,110,'L&D partner','Curates modules and rubric templates. Watches plan relevance, skill lift and drift.',None),
 (580,110,'Promotion panel','Reads the evidence and gap pack, then makes the promotion decision outside the system.','Receives: evidence and gap pack (2)'),
 (705,115,'Data steward','Fixes records the gates held back and handles DPDP access and erasure requests.','Receives: held-back records (1)'),
]
for y,h,t,b,rcv in hum:
    rect(1190,y,370,h,HUM[0],HUM[1])
    hitl(1536,y+24)
    text(1206,y+30,t,15.5,'bold','#78350f')
    yy=para(1206,y+54,b,320,13)
    if rcv: text(1206,y+h-12,rcv,12.5,'bold',HUM[1])

# arrows persona -> step1
for y in ys:
    arrow([(410,y+cardh/2),(440,y+cardh/2),(440,237),(488,237)],EMP[1])
arrow([(410,755),(450,755),(450,725),(488,725)],EMP[1])
# lanes in the 1050-1190 gap
arrow([(1050,200),(1075,200),(1075,760),(1188,760)],AI[1],dash='5 4')      # 1 -> steward
arrow([(1050,400),(1095,400),(1095,630),(1188,630)],AI[1])                  # 2 -> panel
arrow([(1050,575),(1115,575),(1115,375),(1188,375)],AI[1])                  # 3 -> SME
arrow([(1050,540),(1135,540),(1135,210),(1188,210)],HUM[1])                 # 3 -> manager
arrow([(1050,725),(1160,725),(1160,245),(1188,245)],HUM[1])                 # 4 -> manager
# return loop band
y=830
rect(40,y,1520,62,'#ffffff','#94a3b8',10,1.5)
text(60,y+26,'After approval:',14,'bold','#0f172a')
para(180,y+26,'the employee sees their own plan and rubric, learns, and submits the task or demo. The SME and manager sign it off. Results feed L&D metrics such as skill lift, but are never fed back as inputs for scoring people. Reviewer edits teach us where the drafts need tuning.',1360,13.5)

# run modes
y=910
text(40,y+20,'Run modes',15,'bold','#0f172a')
modes=[('Batch','Pre-joining preparation, quarterly promotion sweep. Minutes.'),
       ('On demand','Week-1 check-in, promotion nomination, PoC tagging. Seconds.'),
       ('Event-driven','Leave, crunch, travel, deadline move. Under 2 seconds per person.')]
x=150
for t,b in modes:
    rect(x,y,460,48,'#f1f5f9','#64748b',8,1)
    text(x+14,y+20,t,14,'bold','#0f172a')
    para(x+14,y+38,b,430,12.5)
    x+=470

# guardrails
y=975
rect(40,y,1520,105,RED[0],RED[1],10,1.5)
text(60,y+28,'The system must never',15.5,'bold',RED[1])
rules=['Approve or reject a promotion, or decide probation','Use leave, health or shift patterns to judge ability or pick content',
       'Use future results (post-training scores, outcomes) as inputs','Show interview, committee or calendar details to roles not allowed to see them',
       'Keep or pass on unmasked personal data beyond the restricted raw zone','Let unchecked LLM output reach a plan']
for i,r in enumerate(rules):
    cx=60+ (i%3)*500; cy=y+56+(i//3)*28
    text(cx,cy,'✕  '+r,13,'normal','#7f1d1d')

# legend
y=1100
text(40,y,'Legend:',12.5,'bold','#475569')
rect(100,y-12,16,14,EMP[0],EMP[1],3,1); text(122,y,'Employee and trigger',12.5,'normal','#475569')
rect(270,y-12,16,14,AI[0],AI[1],3,1); text(292,y,'AI drafts (status DRAFT)',12.5,'normal','#475569')
hitl(462,y-5); text(482,y,'Human decision point',12.5,'normal','#475569'); out.append(f'<line x1="1180" y1="{y-5}" x2="1220" y2="{y-5}" stroke="#b45309" stroke-width="2"/>'); text(1228,y,'Sent for approval',12.5,'normal','#475569')
out.append(f'<line x1="640" y1="{y-5}" x2="680" y2="{y-5}" stroke="#0f766e" stroke-width="2" stroke-dasharray="5 4"/>'); text(688,y,'Held-back records go to the data steward',12.5,'normal','#475569')

defs=''.join(f'<marker id="{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k,c in [('a','#475569'),('t','#0f766e'),('m','#b45309'),('i','#3730a3')])
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif"><defs>{defs}</defs><rect width="{W}" height="{H}" fill="#ffffff"/>'+'\n'.join(out)+'</svg>'
open('conops-operational-view.svg','w').write(svg)
