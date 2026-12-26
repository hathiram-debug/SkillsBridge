from flask import Flask, render_template, request, jsonify
import re
import fitz

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

SKILLS = {
 'Python': ['python'], 'Java': ['java'], 'C': ['c programming','language c'],
 'JavaScript': ['javascript','node.js','js'], 'HTML': ['html'], 'CSS': ['css'],
 'React': ['react','reactjs'], 'SQL': ['sql','mysql','postgresql','sqlite'],
 'Git': ['git','github','gitlab'], 'Linux': ['linux','ubuntu','bash'],
 'Networking': ['networking','computer networks','tcp/ip','dns'],
 'Cybersecurity': ['cybersecurity','cyber security','information security'],
 'SIEM': ['siem','splunk','microsoft sentinel'],
 'Incident Response': ['incident response','incident handling'],
 'Vulnerability Assessment': ['vulnerability assessment','vulnerability scanning'],
 'Risk Assessment': ['risk assessment','risk management'],
 'Docker': ['docker','containerization'], 'REST APIs': ['rest api','restful api','rest apis'],
 'Flask': ['flask'], 'Django': ['django'], 'Excel': ['excel','spreadsheets'],
 'Power BI': ['power bi','powerbi'], 'Data Visualization': ['data visualization','data visualisation','tableau'],
 'Statistics': ['statistics','statistical analysis'], 'Machine Learning': ['machine learning'],
 'Scikit-learn': ['scikit-learn','sklearn'], 'TensorFlow': ['tensorflow'],
 'AWS': ['aws','amazon web services'], 'Azure': ['azure'],
 'Testing': ['unit testing','pytest','junit','software testing'],
 'Communication': ['communication','presentations'], 'Data Cleaning': ['data cleaning','data preprocessing']
}
ROLE_DEFAULTS = {
 'Cybersecurity Analyst': ['Networking','Linux','Cybersecurity','Python','SIEM','Incident Response','Vulnerability Assessment','Risk Assessment','SQL','Communication'],
 'Frontend Developer': ['HTML','CSS','JavaScript','React','Git','REST APIs','Testing','Communication'],
 'Backend Developer': ['Python','Java','SQL','Git','REST APIs','Docker','Testing','Linux'],
 'Data Analyst': ['Excel','SQL','Python','Power BI','Data Visualization','Statistics','Data Cleaning','Communication'],
 'Machine Learning Engineer': ['Python','SQL','Machine Learning','Statistics','Scikit-learn','TensorFlow','Git','Docker']
}
LEARN = {
 'Networking':'Practice IP addressing, DNS and TCP/IP with a network simulator.',
 'Linux':'Practice file permissions, processes and basic log analysis.',
 'Cybersecurity':'Study authentication, encryption and security fundamentals.',
 'SIEM':'Explore sample alerts and build a basic detection dashboard.',
 'Incident Response':'Write a response playbook for a fictional incident.',
 'Vulnerability Assessment':'Document a safe assessment of a deliberately vulnerable lab.',
 'Risk Assessment':'Create a risk register for a sample application.',
 'Python':'Build a small automation or data processing script.',
 'SQL':'Practice joins, filtering and grouping on sample data.',
 'Git':'Publish a project with clear commits and a README.',
 'JavaScript':'Build an interactive form using DOM events.',
 'React':'Build a small component-based frontend.',
 'Docker':'Containerize a sample local application.',
 'Power BI':'Create a report using an open sample dataset.',
 'Machine Learning':'Train and evaluate a baseline classification model.'
}

def hits(text, aliases):
    found=[]
    for term in aliases:
        # Word boundaries prevent Java matching JavaScript, or SQL matching NoSQL.
        pat=r'(?<![a-z0-9])'+re.escape(term)+r'(?![a-z0-9])'
        for m in re.finditer(pat,text,re.I):
            found.append((m.start(),m.end()))
    return sorted(found)

def evidence(text, spans):
    if not spans: return ''
    a,b=spans[0]
    start=max(0,a-75); end=min(len(text),b+90)
    return ' '.join(text[start:end].split())[:180]

def priority_for(skill, descriptions):
    # Explicit required/preferred words near skill mentions, otherwise recurring across postings is prioritized.
    must=0; nice=0; mentions=0
    for desc in descriptions:
        spans=hits(desc,SKILLS[skill])
        if not spans: continue
        mentions+=1
        for a,b in spans:
            context=desc[max(0,a-100):min(len(desc),b+100)].lower()
            if re.search(r'\b(required|must have|essential|mandatory|minimum qualifications)\b',context): must+=1
            if re.search(r'\b(preferred|nice to have|bonus|optional|desirable)\b',context): nice+=1
    if must>nice or (mentions>=2 and must==nice): return 'Must-have'
    if nice>must: return 'Nice-to-have'
    return 'Must-have' if mentions else 'Nice-to-have'

def classify(skill, resume):
    spans=hits(resume,SKILLS[skill]); excerpt=evidence(resume,spans)
    if not spans: return 'Missing','No matching evidence found in resume.'
    # Explicit project or work evidence in nearby context is stronger than a simple skill mention.
    strong=bool(re.search(r'\b(built|developed|implemented|created|deployed|automated|designed|analyzed|analysed|internship|project|experience)\b',excerpt,re.I))
    return ('Have' if strong else 'Partially Have'),excerpt

def roadmap(gaps, weeks, hours):
    # Estimate 4 hours per missing skill, 2 hours for partial skill. No invented calendar dates.
    capacity=max(1,hours)
    buckets=[{'week':i+1,'tasks':[],'hours':0} for i in range(weeks)]
    tasks=[]
    for gap in gaps:
        if gap['status']=='Have': continue
        effort=4 if gap['status']=='Missing' else 2
        tasks.append({'skill':gap['skill'],'task':LEARN.get(gap['skill'],f'Complete a tutorial and build a mini-project demonstrating {gap["skill"]}.'),'hours':effort})
    index=0; unscheduled=[]
    for task in tasks:
        remaining=task['hours']
        while remaining and index<weeks:
            free=capacity-buckets[index]['hours']
            if free<=0: index+=1;continue
            chunk=min(remaining,free)
            buckets[index]['tasks'].append({'skill':task['skill'],'activity':task['task'],'hours':chunk})
            buckets[index]['hours']+=chunk;remaining-=chunk
        if remaining: unscheduled.append({'skill':task['skill'],'hours':remaining})
    return buckets,unscheduled

@app.get('/')
def home(): return render_template('home.html',roles=list(ROLE_DEFAULTS))

@app.post('/analyze')
def analyze():
    resume_text=(request.form.get('resume_text') or '').strip()
    file=request.files.get('resume')
    if file and file.filename:
        if not file.filename.lower().endswith('.pdf'):
            return jsonify(error='Please upload a PDF resume.'),400
        try:
            raw=file.read()
            pdf=fitz.open(stream=raw,filetype='pdf')
            if pdf.page_count>20: return jsonify(error='Resume PDF must have 20 pages or fewer.'),400
            resume_text='\n'.join(page.get_text() for page in pdf)+'\n'+resume_text
            pdf.close()
        except Exception:
            return jsonify(error='Could not read this PDF. Try a text-based PDF or paste resume text.'),400
    if not resume_text.strip(): return jsonify(error='Upload a resume or paste resume text.'),400
    if len(resume_text)>100000: return jsonify(error='Resume text is too long.'),400
    role=request.form.get('role','Cybersecurity Analyst')
    if role not in ROLE_DEFAULTS: return jsonify(error='Choose a valid role.'),400
    try:
        weeks=int(request.form.get('weeks','8')); hours=int(request.form.get('hours','5'))
    except ValueError: return jsonify(error='Weeks and hours must be whole numbers.'),400
    if not 1<=weeks<=24 or not 1<=hours<=40:
        return jsonify(error='Choose 1–24 weeks and 1–40 hours per week.'),400
    descriptions=[(request.form.get(f'jd{i}') or '').strip() for i in range(1,6)]
    descriptions=[d[:15000] for d in descriptions if d]
    if descriptions:
        skills=[s for s,alias in SKILLS.items() if any(hits(d,alias) for d in descriptions)]
        if not skills:return jsonify(error='No recognized skills in descriptions. Try adding technology names or use the role preset.'),400
    else: skills=ROLE_DEFAULTS[role]
    gaps=[]
    for skill in skills:
        status,proof=classify(skill,resume_text)
        frequency=sum(bool(hits(d,SKILLS[skill])) for d in descriptions) if descriptions else 1
        priority=priority_for(skill,descriptions) if descriptions else ('Must-have' if skill in ROLE_DEFAULTS[role][:6] else 'Nice-to-have')
        gaps.append({'skill':skill,'status':status,'evidence':proof,'priority':priority,'postings':frequency})
    gaps.sort(key=lambda g:(g['priority']!='Must-have',{'Missing':0,'Partially Have':1,'Have':2}[g['status']],-g['postings']))
    plan,overflow=roadmap(gaps,weeks,hours)
    counts={status:sum(g['status']==status for g in gaps) for status in ('Have','Partially Have','Missing')}
    return jsonify(role=role,source='Job descriptions' if descriptions else 'Illustrative role preset',postings=len(descriptions),counts=counts,gaps=gaps,plan=plan,overflow=overflow,disclaimer='Evidence is based on keyword matches and nearby resume text. It cannot verify proficiency. Must-have labels are heuristic, not employer-confirmed.')

@app.errorhandler(413)
def too_large(e):return jsonify(error='Upload exceeds the 5 MB limit.'),413

if __name__=='__main__':app.run(debug=True)
@app.route("/")
@app.route("/")



