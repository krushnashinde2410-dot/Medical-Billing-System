# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing — Clinical & Pharmacological Knowledge Engine
Comprehensive local clinical monographs, drug interactions, symptom triage protocols,
and salt-to-brand substitution mapping for ChatGPT-grade AI responses.
"""

from typing import Dict, Any, List, Optional

# =============================================================================
# 1. COMPREHENSIVE CLINICAL DRUG MONOGRAPHS (50+ Common Retail Drugs)
# =============================================================================
DRUG_MONOGRAPHS: Dict[str, Dict[str, Any]] = {
    "paracetamol": {
        "display_name": "Paracetamol (Acetaminophen)",
        "salt": "Paracetamol 500mg / 650mg",
        "aliases": [
            "paracetamol", "acetaminophen", "dolo", "dolo 650", "calpol", "calpol 500", "calpol 650",
            "crocin", "crocin 650", "crocin advance", "pacimol", "pacimol 650", "p-650", "sumo l"
        ],
        "category": "Analgesic & Antipyretic",
        "schedule": "OTC (Over-The-Counter)",
        "indications": [
            "Reduction of fever (Pyrexia) associated with viral, bacterial or post-vaccine conditions",
            "Mild to moderate pain relief (Headache, toothache, muscle aches, back pain, dysmenorrhea)",
            "Osteoarthritis symptomatic pain management",
            "General discomfort from common cold and influenza"
        ],
        "adult_dosage": "500 mg to 650 mg orally every 4 to 6 hours as needed. **Maximum safe limit: 4,000 mg (4g) in 24 hours**. In patients with liver impairment, chronic alcohol use, or low body weight (<50kg), limit to maximum 2,000–3,000 mg/day.",
        "pediatric_dosage": "10 to 15 mg/kg per dose every 4 to 6 hours (maximum 5 doses in 24 hours). Always use calibrated pediatric drops/syrup and weigh the child. Never guess child doses.",
        "administration": "Can be taken with or without food. Taking with a full glass of water on an empty stomach provides faster onset of action (~30 minutes).",
        "side_effects": [
            "Generally well-tolerated at recommended therapeutic doses",
            "Rare: Mild nausea, dyspepsia, or allergic cutaneous rash",
            "High Dose / Overdose (>4g/day): Acute severe hepatotoxicity (liver failure)"
        ],
        "contraindications": [
            "Severe active hepatic impairment or acute liver failure",
            "Known hypersensitivity to paracetamol or acetaminophen",
            "Severe chronic alcohol dependence"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Considered the safest first-line analgesic and antipyretic during all trimesters of pregnancy at the lowest effective dose for the shortest duration. Compatible with breastfeeding.",
        "alcohol_warning": "⚠️ **High Hepatotoxicity Risk**: Alcohol induces cytochrome P450 2E1 enzymes, converting more paracetamol into the toxic metabolite NAPQI, depleting protective liver glutathione and increasing liver injury risk. Avoid alcohol while taking paracetamol.",
        "substitutes": [
            "Dolo 650 Tablet (Micro Labs)",
            "Calpol 650 Tablet (GSK)",
            "Crocin 650 Advance (Haleon)",
            "Pacimol 650 Tablet (Ipca)",
            "P-650 Tablet (Apex)",
            "Sumo L 650 (Alkem)"
        ],
        "counseling": "Check labels of combination cough/cold medications to avoid accidental paracetamol double-dosing. Consult a physician if fever lasts longer than 3 days or pain exceeds 5 days."
    },

    "amoxicillin_clavulanate": {
        "display_name": "Amoxicillin + Clavulanic Acid (Co-Amoxiclav)",
        "salt": "Amoxicillin 500mg + Potassium Clavulanate 125mg (625mg)",
        "aliases": [
            "augmentin", "augmentin 625", "augmentin 625 duo", "clavam", "clavam 625",
            "moxikind-cv", "moxikind cv 625", "novamox-cv", "sensiclav", "amoxyclav", "moxclav"
        ],
        "category": "Broad-Spectrum Penicillin Antibiotic + Beta-Lactamase Inhibitor",
        "schedule": "Schedule H1 (Prescription Required)",
        "indications": [
            "Lower respiratory tract infections (Community-acquired pneumonia, acute bronchitis)",
            "Upper respiratory tract infections (Sinusitis, otitis media, recurrent tonsillitis)",
            "Skin, soft tissue, and wound infections (Cellulitis, animal bites)",
            "Urinary tract infections (Pyelonephritis, complicated cystitis)",
            "Dental infections (Severe dental abscess, post-extraction prophylaxis)"
        ],
        "adult_dosage": "1 tablet (625 mg) orally twice daily (every 12 hours) or three times daily for severe infections, as prescribed by doctor. Typical course: 5 to 7 days.",
        "pediatric_dosage": "Based on amoxicillin component (25–45 mg/kg/day divided into 2 doses). Use oral pediatric dry syrup suspension.",
        "administration": "Best taken **at the start of a meal or with food**. This enhances absorption and significantly reduces gastrointestinal upset/nausea.",
        "side_effects": [
            "Diarrhea / loose stools (clavulanate accelerates gut motility)",
            "Nausea, mild abdominal cramping, or vomiting",
            "Oral thrush / vaginal candidiasis (secondary fungal overgrowth)",
            "Rare: Hypersensitivity skin rash, cholestatic jaundice"
        ],
        "contraindications": [
            "History of severe penicillin allergy / anaphylaxis",
            "Previous history of amoxicillin-clavulanate associated cholestatic jaundice/hepatic dysfunction",
            "Infectious mononucleosis (increases risk of erythematous maculopapular rash)"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Generally considered safe when clinically needed. Small amounts excreted in breast milk; monitor nursing infant for loose stools or oral candidiasis.",
        "alcohol_warning": "🟡 Moderate Caution: While not a severe disulfiram reaction, alcohol can irritate the GI tract, worsen diarrhea, and impair immune recovery.",
        "substitutes": [
            "Augmentin 625 Duo (GSK)",
            "Clavam 625 Tablet (Alkem)",
            "Moxikind-CV 625 (Mankind)",
            "Novamox-CV 625 (Cipla)",
            "Sensiclav 625 (Macleods)",
            "Polyclav 625 (Mankind)"
        ],
        "counseling": "Always complete the full prescribed course of antibiotics even if feeling better after 2 days to prevent antibiotic resistance. Take with a probiotic or curd to protect gut flora."
    },

    "azithromycin": {
        "display_name": "Azithromycin",
        "salt": "Azithromycin 250mg / 500mg",
        "aliases": [
            "azithromycin", "azithral", "azithral 500", "azee", "azee 500", "zady", "zady 500",
            "azax", "azax 500", "aziwok", "azimax"
        ],
        "category": "Macrolide Antibiotic",
        "schedule": "Schedule H1 (Prescription Required)",
        "indications": [
            "Upper and lower respiratory tract infections (Pharyngitis, tonsillitis, atypical pneumonia)",
            "Skin and soft tissue infections",
            "Uncomplicated genital infections (Chlamydia trachomatis, gonococcal urethritis)",
            "Typhoid fever (alternative regimen)",
            "Acute bacterial exacerbations of chronic obstructive pulmonary disease (COPD)"
        ],
        "adult_dosage": "500 mg orally once daily for 3 consecutive days (total 1.5g), OR 500 mg on Day 1 followed by 250 mg once daily on Days 2 to 5.",
        "pediatric_dosage": "10 mg/kg orally once daily for 3 days, or 10 mg/kg Day 1 then 5 mg/kg Days 2–5. Pediatric suspension.",
        "administration": "Can be taken with or without food. If stomach upset occurs, take with a light meal. **Avoid taking aluminum- or magnesium-containing antacids within 2 hours**.",
        "side_effects": [
            "Nausea, diarrhea, abdominal cramps, vomiting",
            "Headache, dizziness",
            "Rare: QT interval prolongation (cardiac arrhythmia risk in vulnerable patients)"
        ],
        "contraindications": [
            "Hypersensitivity to azithromycin, erythromycin, or other macrolides/ketolides",
            "History of cholestatic jaundice/hepatic impairment with prior azithromycin use",
            "Severe uncorrected electrolyte abnormalities (hypokalemia, hypomagnesemia) or congenital prolonged QT syndrome"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Safe when clearly needed and prescribed by an obstetrician. Excreted in breast milk in small amounts.",
        "alcohol_warning": "🟡 Moderate Caution: Alcohol does not directly stop azithromycin from working, but may exacerbate dizziness and stomach upset, and taxes liver metabolism.",
        "substitutes": [
            "Azithral 500 Tablet (Alembic)",
            "Azee 500 Tablet (Cipla)",
            "Zady 500 Tablet (Mankind)",
            "Azax 500 Tablet (Sun Pharma)",
            "Aziwok 500 (Wockhardt)",
            "Azifast 500 (Ipca)"
        ],
        "counseling": "Its long half-life allows convenient once-daily dosing. Do not stop early; complete the full 3-day or 5-day regimen."
    },

    "pantoprazole_domperidone": {
        "display_name": "Pantoprazole + Domperidone (Pan D)",
        "salt": "Pantoprazole 40mg (EC) + Domperidone 30mg (SR)",
        "aliases": [
            "pan d", "pan-d", "pantocid dsr", "pantodac dsr", "dompan", "pantocar d",
            "penta d", "pantop d", "panto d", "pantoprazole domperidone"
        ],
        "category": "Proton Pump Inhibitor (PPI) + Prokinetic / Antiemetic",
        "schedule": "Schedule H (Prescription Required)",
        "indications": [
            "Gastroesophageal Reflux Disease (GERD) with acid regurgitation and nausea",
            "Dyspepsia, bloating, heartburn, and feeling of gastric fullness",
            "Gastric and duodenal ulcers associated with hyperacidity",
            "NSAID-induced gastrointestinal ulcer and erosion prophylaxis"
        ],
        "adult_dosage": "1 capsule orally once daily in the morning, **30 to 60 minutes before breakfast (on an empty stomach)**.",
        "pediatric_dosage": "Not routinely recommended for pediatric patients under 12 years unless explicitly prescribed by a pediatric gastroenterologist.",
        "administration": "Swallow whole with a glass of water. **Do NOT chew, crush, or break the capsule**, as it contains enteric-coated and sustained-release pellets.",
        "side_effects": [
            "Dry mouth, mild headache, dizziness",
            "Diarrhea or mild constipation",
            "Flatulence, mild abdominal cramps",
            "Domperidone rare: Hyperprolactinemia (galactorrhea, gynecomastia), QT prolongation at high doses"
        ],
        "contraindications": [
            "Prolactin-releasing pituitary tumor (prolactinoma)",
            "Gastrointestinal hemorrhage, mechanical bowel obstruction, or perforation",
            "Severe hepatic impairment",
            "Concomitant use of QT-prolonging medicines (e.g., ketoconazole, erythromycin)"
        ],
        "pregnancy_lactation": "🟡 **Category C**: Use during pregnancy only if potential benefits outweigh potential fetal risks. Consult treating doctor.",
        "alcohol_warning": "⚠️ Strong Caution: Alcohol stimulates excess gastric acid secretion and irritates the stomach lining, directly counteracting the healing purpose of Pan D.",
        "substitutes": [
            "Pan D Capsule (Alkem)",
            "Pantocid DSR (Sun Pharma)",
            "Pantodac DSR (Zydus)",
            "Dompan SR (Cipla)",
            "Penta D (Mankind)",
            "Nupenta D (Macleods)"
        ],
        "counseling": "Must be taken 30 minutes before the first meal of the day. Avoid heavy oily/spicy foods and do not lie down immediately after eating."
    },

    "pantoprazole": {
        "display_name": "Pantoprazole 40mg",
        "salt": "Pantoprazole Sodium 40mg (Enteric-Coated)",
        "aliases": [
            "pantoprazole", "pan 40", "pantocid 40", "pantodac 40", "pantosec", "pentaloc"
        ],
        "category": "Proton Pump Inhibitor (Acid Suppressant)",
        "schedule": "Schedule H",
        "indications": [
            "Peptic ulcer disease (Gastric and Duodenal ulcers)",
            "Gastroesophageal Reflux Disease (GERD) and erosive esophagitis",
            "Zollinger-Ellison Syndrome and pathological hypersecretory states",
            "Prevention of gastric mucosal damage caused by NSAID pain relievers"
        ],
        "adult_dosage": "40 mg orally once daily in the morning, 30 to 60 minutes before breakfast. In severe cases, 40 mg twice daily.",
        "pediatric_dosage": "For adolescents > 12 years: 40 mg once daily for up to 8 weeks. Pediatric use requires doctor supervision.",
        "administration": "Take 30–60 minutes before meals. Swallow whole with water; do not crush or chew the enteric coating.",
        "side_effects": [
            "Headache, diarrhea, nausea, abdominal pain",
            "Flatulence, dry mouth",
            "Long-term use (>1 year): Potential risk of vitamin B12 deficiency, hypomagnesemia, and bone fracture risk"
        ],
        "contraindications": [
            "Known hypersensitivity to pantoprazole or substituted benzimidazoles"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Generally safe if indicated.",
        "alcohol_warning": "🟡 Moderate Caution: Alcohol stimulates gastric acid secretion, counteracting therapy.",
        "substitutes": [
            "Pan 40 Tablet (Alkem)",
            "Pantocid 40 (Sun Pharma)",
            "Pantodac 40 (Zydus)",
            "Pantosec 40 (Cipla)"
        ],
        "counseling": "Best taken first thing in the morning before breakfast for peak acid suppression throughout the day."
    },

    "montelukast_levocetirizine": {
        "display_name": "Montelukast + Levocetirizine",
        "salt": "Montelukast Sodium 10mg + Levocetirizine Dihydrochloride 5mg",
        "aliases": [
            "montair lc", "montair-lc", "telekast-l", "montek lc", "romilast l",
            "levocet m", "monticope", "montral", "montemac-l"
        ],
        "category": "Leukotriene Receptor Antagonist (LTRA) + Second-Generation Antihistamine",
        "schedule": "Schedule H (Prescription Required)",
        "indications": [
            "Allergic rhinitis (Seasonal hay fever and perennial allergic rhinitis)",
            "Chronic urticaria (Hives, skin itching, and dermographism)",
            "Allergic asthma and exercise-induced bronchoconstriction prevention",
            "Nasal congestion, continuous sneezing, runny nose, and allergic watery itchy eyes"
        ],
        "adult_dosage": "1 tablet orally once daily, **preferably in the evening or at bedtime**.",
        "pediatric_dosage": "For children 6–14 years: Montelukast 4mg/5mg + Levocetirizine 2.5mg formulation (Montair LC Kid).",
        "administration": "Can be taken with or without food. Taking at bedtime helps mitigate mild drowsiness and aligns with peak nighttime allergy symptoms.",
        "side_effects": [
            "Mild drowsiness, sedation, fatigue, or dry mouth",
            "Headache, upper respiratory tract infection symptoms",
            "Rare neuropsychiatric warnings for montelukast: Sleep disturbances, vivid dreams, irritability, depression"
        ],
        "contraindications": [
            "Severe end-stage renal disease (ESRD, CrCl < 10 mL/min) or patients undergoing hemodialysis",
            "Known allergy to levocetirizine, cetirizine, or montelukast"
        ],
        "pregnancy_lactation": "🟡 **Category B/C**: Use during pregnancy only if clearly prescribed. Avoid during nursing without pediatrician guidance.",
        "alcohol_warning": "⚠️ Strong Caution: Concomitant use with alcohol produces additive central nervous system depression, marked drowsiness, and impaired psychomotor performance.",
        "substitutes": [
            "Montair LC Tablet (Cipla)",
            "Telekast-L Tablet (Lupin)",
            "Montek LC Tablet (Sun Pharma)",
            "Romilast L Tablet (Ranbaxy/Sun)",
            "Monticope Tablet (Mankind)",
            "Levocet M (Hetero)"
        ],
        "counseling": "Take at night to avoid daytime sedation. Do not drive or operate heavy machinery until you know how the medication affects your alertness."
    },

    "cetirizine": {
        "display_name": "Cetirizine / Levocetirizine",
        "salt": "Cetirizine 10mg / Levocetirizine 5mg",
        "aliases": [
            "cetirizine", "cetzine", "okacet", "alerdiz", "cetcip", "levocetirizine",
            "levocet", "1-al", "xyzal", "teczine"
        ],
        "category": "Second-Generation Antihistamine (H1 Receptor Blocker)",
        "schedule": "OTC / Schedule H",
        "indications": [
            "Relief of allergic symptoms (Sneezing, runny nose, itchy watery eyes, itching palate)",
            "Chronic idiopathic urticaria (hives, severe skin itching)",
            "Insect bite reactions and contact allergic dermatitis"
        ],
        "adult_dosage": "Cetirizine: 10 mg once daily. Levocetirizine: 5 mg once daily, preferably in the evening.",
        "pediatric_dosage": "Cetirizine syrup: 2.5mg to 5mg once daily based on age. Consult pediatrician.",
        "administration": "Take with or without food, preferably before bedtime with a glass of water.",
        "side_effects": [
            "Mild somnolence / drowsiness (less than first-generation antihistamines like chlorpheniramine)",
            "Dry mouth, fatigue, headache, dizziness"
        ],
        "contraindications": [
            "Severe renal impairment (Creatinine clearance < 10 mL/min)"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Considered safe in pregnancy when clinically needed.",
        "alcohol_warning": "⚠️ Caution: Additive sedative effects with alcohol.",
        "substitutes": [
            "Cetzine 10mg (Dr. Reddy's)",
            "Okacet 10mg (Cipla)",
            "Levocet 5mg (Hetero)",
            "1-AL 5mg (FDC)",
            "Teczine 5mg (Sun Pharma)"
        ],
        "counseling": "Unlike older anti-allergics, it does not cause intense sleepiness, but taking it at night is safest. Avoid alcohol."
    },

    "metformin_glimepiride": {
        "display_name": "Metformin + Glimepiride (Glycomet GP 1 / GP 2)",
        "salt": "Metformin Hydrochloride 500mg (SR) + Glimepiride 1mg / 2mg",
        "aliases": [
            "glycomet gp", "glycomet gp 1", "glycomet gp 2", "amaryl m", "amaryl m 1",
            "amaryl m 2", "glimestar m", "gemer 1", "gemer 2", "zoryl m"
        ],
        "category": "Oral Antidiabetic Dual Fixed-Dose Combination (Biguanide + Sulfonylurea)",
        "schedule": "Schedule H (Prescription Required)",
        "indications": [
            "Type 2 Diabetes Mellitus management when diet, exercise, and single-agent monotherapy fail to achieve target glycemic control (HbA1c)",
            "Dual-action: Glimepiride stimulates pancreatic insulin secretion while Metformin reduces hepatic glucose output and improves peripheral insulin sensitivity"
        ],
        "adult_dosage": "1 tablet orally once or twice daily, **administered immediately with or shortly after the morning breakfast or main meal**.",
        "pediatric_dosage": "Safety and efficacy not established in pediatric populations.",
        "administration": "Must be taken **with meals**. Never take on an empty stomach due to the risk of glimepiride-induced hypoglycemia.",
        "side_effects": [
            "Hypoglycemia (Low blood sugar: shakiness, sweating, rapid pulse, dizziness, hunger, confusion)",
            "Gastrointestinal: Metallic taste, nausea, bloating, mild diarrhea (metformin component)",
            "Weight gain (sulfonylurea component)"
        ],
        "contraindications": [
            "Type 1 Diabetes Mellitus, Diabetic Ketoacidosis (DKA), or hyperosmolar hyperglycemic state",
            "Severe renal impairment (eGFR < 30 mL/min/1.73m²)",
            "Severe hepatic dysfunction or severe cardiovascular collapse"
        ],
        "pregnancy_lactation": "🔴 **Pregnancy Category C**: Contraindicated in pregnancy; insulin is the gold standard for gestational diabetes.",
        "alcohol_warning": "🔴 DANGEROUS: Alcohol severely masks and potentiates prolonged hypoglycemia and drastically increases the risk of fatal Metformin-induced Lactic Acidosis.",
        "substitutes": [
            "Glycomet GP 1 / GP 2 (USV)",
            "Amaryl M 1 / M 2 (Sanofi)",
            "Glimestar M 1 / M 2 (Mankind)",
            "Gemer 1 / Gemer 2 (Sun Pharma)",
            "Zoryl M 1 / M 2 (Intas)"
        ],
        "counseling": "Always carry glucose candy or sugar sachets. If you experience cold sweats, tremors, or dizziness, consume fast-acting sugar immediately. Monitor blood sugar regularly."
    },

    "metformin": {
        "display_name": "Metformin Hydrochloride",
        "salt": "Metformin 500mg / 850mg / 1000mg (Sustained Release)",
        "aliases": [
            "metformin", "glycomet", "glycomet 500", "glycomet 850", "glycomet 1000",
            "glucophage", "obimet", "cetapin"
        ],
        "category": "Biguanide Antidiabetic",
        "schedule": "Schedule H",
        "indications": [
            "First-line drug of choice for Type 2 Diabetes Mellitus",
            "Polycystic Ovary Syndrome (PCOS) insulin-resistance management",
            "Prediabetes progression prevention"
        ],
        "adult_dosage": "Start with 500 mg once or twice daily with meals. Titrate up to 1,000–2,000 mg/day as needed based on HbA1c and renal function.",
        "pediatric_dosage": "Approved for Type 2 diabetes in children >= 10 years (initial 500 mg twice daily).",
        "administration": "Take with meals to minimize gastrointestinal discomfort.",
        "side_effects": [
            "Nausea, diarrhea, abdominal cramps, metallic taste in mouth",
            "Long-term: Vitamin B12 malabsorption (check B12 levels periodically)",
            "Rare: Lactic acidosis (primarily in acute renal failure or severe hypoxia)"
        ],
        "contraindications": [
            "Severe renal impairment (eGFR < 30 mL/min)",
            "Metabolic acidosis / DKA",
            "Iodinated radiocontrast procedures (hold metformin 48 hrs prior/post)"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Sometimes prescribed under obstetrician guidance for PCOS or gestational diabetes.",
        "alcohol_warning": "⚠️ Strong Warning: Increases lactic acidosis risk.",
        "substitutes": [
            "Glycomet 500 SR (USV)",
            "Glucophage 500 (Sanofi)",
            "Obimet 500 (Abbott)",
            "Cetapin 500 (Sanofi)"
        ],
        "counseling": "Take with food to protect your stomach. Does not typically cause hypoglycemia when used alone."
    },

    "telmisartan": {
        "display_name": "Telmisartan",
        "salt": "Telmisartan 40mg / 80mg",
        "aliases": [
            "telmisartan", "telma", "telma 40", "telma 80", "telpres", "tazloc",
            "micardis", "telmikind", "telvas", "arbitel"
        ],
        "category": "Angiotensin II Receptor Blocker (ARB) / Antihypertensive",
        "schedule": "Schedule H (Prescription Required)",
        "indications": [
            "Essential Hypertension (High Blood Pressure control)",
            "Cardiovascular risk reduction in patients with atherothrombotic cardiovascular disease or Type 2 diabetes with end-organ damage",
            "Diabetic nephropathy renal protection"
        ],
        "adult_dosage": "40 mg orally once daily. May be increased to 80 mg once daily if target blood pressure is not attained after 4–8 weeks.",
        "pediatric_dosage": "Safety not established in pediatric patients under 18.",
        "administration": "Take once daily, with or without food, at the same time each day (typically in the morning).",
        "side_effects": [
            "Dizziness, lightheadedness (especially when standing up quickly)",
            "Back pain, sinus congestion",
            "Hyperkalemia (elevated potassium levels)",
            "Rare: Angioedema, hypotension, renal function alteration"
        ],
        "contraindications": [
            "**PREGNANCY (Black Box Warning): Drugs acting directly on the renin-angiotensin system can cause serious fetal injury and death**",
            "Bilateral renal artery stenosis",
            "Severe biliary obstructive disorders or severe hepatic impairment",
            "Co-administration with aliskiren in patients with diabetes"
        ],
        "pregnancy_lactation": "🔴 **PREGNANCY BLACK BOX WARNING: STRICTLY CONTRAINDICATED in 2nd and 3rd trimesters**. Can cause severe fetal renal failure, oligohydramnios, and neonatal skull hypoplasia.",
        "alcohol_warning": "🟡 Moderate Caution: Alcohol potentiates blood-pressure-lowering effects, causing orthostatic hypotension and syncope.",
        "substitutes": [
            "Telma 40 Tablet (Glenmark)",
            "Telpres 40 Tablet (Abbott)",
            "Tazloc 40 Tablet (USV)",
            "Telvas 40 Tablet (Aristo)",
            "Telmikind 40 (Mankind)",
            "Arbitel 40 (Micro Labs)"
        ],
        "counseling": "Never stop taking your blood pressure medication suddenly. Avoid potassium salt substitutes without consulting your doctor."
    },

    "amlodipine": {
        "display_name": "Amlodipine Besylate",
        "salt": "Amlodipine 2.5mg / 5mg / 10mg",
        "aliases": [
            "amlodipine", "amlong", "amlong 5", "stamlo", "stamlo 5", "norvasc", "amlovas"
        ],
        "category": "Dihydropyridine Calcium Channel Blocker (CCB)",
        "schedule": "Schedule H",
        "indications": [
            "Hypertension (Blood Pressure management alone or combined with Telmisartan)",
            "Chronic stable angina pectoris",
            "Vasospastic angina (Prinzmetal's angina)"
        ],
        "adult_dosage": "Initial 5 mg orally once daily; maximum 10 mg once daily. In elderly: initial 2.5 mg once daily.",
        "pediatric_dosage": "2.5 to 5 mg once daily for children 6–17 years.",
        "administration": "Take once daily with or without food.",
        "side_effects": [
            "Peripheral edema (swelling of ankles/feet - classic CCB effect)",
            "Flushing, headache, dizziness, palpitations, fatigue"
        ],
        "contraindications": [
            "Severe hypotension, cardiogenic shock, unstable angina post-MI"
        ],
        "pregnancy_lactation": "🟡 **Category C**: Use only if safer alternatives are unavailable.",
        "alcohol_warning": "🟡 Moderate Caution: Risk of orthostatic dizziness.",
        "substitutes": [
            "Amlong 5mg (Micro Labs)",
            "Stamlo 5mg (Dr. Reddy's)",
            "Amlovas 5mg (Macleods)",
            "Norvasc 5mg (Pfizer)"
        ],
        "counseling": "Elevate feet if mild ankle swelling occurs. Report severe swelling to your doctor."
    },

    "calcium_vitamin_d3": {
        "display_name": "Calcium + Vitamin D3 (Cholecalciferol)",
        "salt": "Elemental Calcium 500mg + Vitamin D3 250 IU / 400 IU",
        "aliases": [
            "shelcal", "shelcal 500", "gemcal", "cipcal", "cipcal 500", "calcium",
            "vitamin d3", "cholecalciferol", "ostocalcium"
        ],
        "category": "Nutritional Mineral & Vitamin Supplement",
        "schedule": "OTC (Over-The-Counter)",
        "indications": [
            "Prevention and treatment of Calcium and Vitamin D3 deficiency",
            "Osteoporosis, osteopenia, and postmenopausal bone loss management",
            "Hypocalcemia, rickets, and osteomalacia",
            "Increased nutritional calcium demand during pregnancy and lactation"
        ],
        "adult_dosage": "1 tablet orally once or twice daily, **after meals**.",
        "pediatric_dosage": "Use pediatric syrups/drops or as advised by pediatrician.",
        "administration": "Best taken **with or immediately after a meal** with plenty of water. Food stimulates stomach acid, which dramatically improves calcium carbonate absorption.",
        "side_effects": [
            "Generally very safe at recommended doses",
            "Constipation, bloating, mild gas",
            "Rare at high doses: Hypercalcemia, kidney stones"
        ],
        "contraindications": [
            "Hypercalcemia (abnormally high blood calcium) or hypercalciuria",
            "Severe hypervitaminosis D",
            "Renal calculi (calcium kidney stones)"
        ],
        "pregnancy_lactation": "🟢 Safe and strongly recommended during pregnancy and lactation to support fetal skeletal development under obstetrician advice.",
        "alcohol_warning": "🟢 No direct toxic interaction, but chronic alcohol reduces dietary calcium absorption and weakens bone density.",
        "substitutes": [
            "Shelcal 500 Tablet (Torrent)",
            "Gemcal Tablet (Alkem)",
            "Cipcal 500 Tablet (Cipla)",
            "Ostocalcium Plus (GSK)",
            "Maxical 500 (Mankind)"
        ],
        "counseling": "Drink plenty of water throughout the day to prevent constipation. Do not take within 2 hours of iron supplements or thyroid medications (levothyroxine), as calcium blocks their absorption."
    },

    "ascoril_ls": {
        "display_name": "Levosalbutamol + Ambroxol + Guaiphenesin (Ascoril LS)",
        "salt": "Levosalbutamol 1mg + Ambroxol HCl 30mg + Guaiphenesin 50mg / 5ml",
        "aliases": [
            "ascoril ls", "ascoril-ls", "bro-zedex ls", "mucolite ls", "chericof ls",
            "ascoril", "cough syrup wet", "expectorant", "wet cough"
        ],
        "category": "Expectorant, Mucolytic & Bronchodilator Combination",
        "schedule": "Schedule H (Prescription Required)",
        "indications": [
            "Wet / Productive cough with thick, tenacious bronchial mucus",
            "Bronchitis, chronic obstructive pulmonary disease (COPD), and bronchial asthma with chest congestion",
            "Clears phlegm by thinning mucus (Ambroxol) and opening airways (Levosalbutamol)"
        ],
        "adult_dosage": "5 ml to 10 ml orally three times daily after food.",
        "pediatric_dosage": "Children 2–5 years: 1.25–2.5 ml; 6–12 years: 2.5–5 ml three times daily under doctor supervision. Ascoril LS Junior.",
        "administration": "Take after meals. **Drink plenty of warm water throughout the day**, which acts synergistically to liquefy mucus.",
        "side_effects": [
            "Mild hand tremors, nervousness, restlessness (levosalbutamol)",
            "Palpitations or rapid heart rate",
            "Nausea, loose stools, gastric discomfort, headache"
        ],
        "contraindications": [
            "Severe uncontrolled cardiovascular disease, arrhythmia, or thyrotoxicosis",
            "Active peptic ulcer disease (mucolytics may disrupt gastric mucosal barrier)"
        ],
        "pregnancy_lactation": "🟡 **Category C**: Use only if prescribed by a physician.",
        "alcohol_warning": "🟡 Moderate Caution: May increase dizziness and nausea.",
        "substitutes": [
            "Ascoril LS Syrup (Glenmark)",
            "Bro-Zedex LS Syrup (Wockhardt)",
            "Mucolite LS Syrup (Dr. Reddy's)",
            "Chericof LS Syrup (Sun Pharma)",
            "Ventorlin LS (GSK)"
        ],
        "counseling": "This is specifically for WET cough with phlegm. It helps you cough out mucus. Avoid drinking cold water; warm fluids help immensely."
    },

    "benadryl": {
        "display_name": "Diphenhydramine + Ammonium Chloride (Benadryl)",
        "salt": "Diphenhydramine HCl 14mg + Ammonium Chloride 138mg + Sodium Citrate / 5ml",
        "aliases": [
            "benadryl", "benadryl cough", "corex t", "sedative cough syrup", "diphenhydramine"
        ],
        "category": "First-Generation Sedating Antihistamine & Expectorant Cough Syrup",
        "schedule": "OTC / Schedule H",
        "indications": [
            "Relief of dry irritating allergic cough and throat tickle",
            "Cough associated with common cold, runny nose, and sneezing",
            "Nighttime cough relief due to mild sedative properties"
        ],
        "adult_dosage": "5 ml to 10 ml orally every 4 to 6 hours as needed (not to exceed 40 ml in 24 hours).",
        "pediatric_dosage": "Not recommended for children under 6 years without pediatric guidance.",
        "administration": "Can be taken with or without food. Ideal at bedtime to allow restful sleep without coughing spells.",
        "side_effects": [
            "Marked sedation, drowsiness, dizziness, impaired reaction time",
            "Dry mouth, thickened respiratory secretions, blurred vision",
            "Urinary retention in elderly males with BPH"
        ],
        "contraindications": [
            "Narrow-angle glaucoma, severe bladder neck obstruction, symptomatic benign prostatic hyperplasia",
            "Concomitant use of Monoamine Oxidase Inhibitors (MAOIs)"
        ],
        "pregnancy_lactation": "🟡 **Category B**: Short term use under doctor advice.",
        "alcohol_warning": "🔴 DANGEROUS: Severe central nervous system and respiratory depression. DO NOT consume alcohol with Benadryl.",
        "substitutes": [
            "Benadryl Cough Syrup (Johnson & Johnson)",
            "Corex T (Pfizer)",
            "TusQ D (Blue Cross)"
        ],
        "counseling": "Causes significant drowsiness. Do NOT drive, operate machinery, or ride motorcycles after taking this syrup."
    },

    "ibuprofen_paracetamol": {
        "display_name": "Ibuprofen + Paracetamol (Combiflam)",
        "salt": "Ibuprofen 400mg + Paracetamol 325mg",
        "aliases": [
            "combiflam", "brufen plus", "ibugesic plus", "ibuprofen", "brufen"
        ],
        "category": "NSAID + Non-Opioid Analgesic Combination",
        "schedule": "OTC / Schedule H",
        "indications": [
            "Moderate to severe body ache, muscular pain, sprains, and backache",
            "Toothache and post-dental procedure pain",
            "Arthritis pain and acute joint inflammation",
            "High fever refractory to paracetamol alone"
        ],
        "adult_dosage": "1 tablet orally 2 to 3 times daily, **strictly after meals**.",
        "pediatric_dosage": "Use pediatric suspensions (Ibugesic Plus suspension) based strictly on weight under medical advice.",
        "administration": "Must ALWAYS be taken **after food or with milk** to prevent NSAID gastric mucosal erosion.",
        "side_effects": [
            "Gastric burning, acidity, nausea, indigestion",
            "Long-term or high-dose: Peptic ulcers, GI bleeding, fluid retention, kidney impairment"
        ],
        "contraindications": [
            "Active peptic ulcer, history of GI bleeding or perforation",
            "Severe heart failure, renal failure, or hepatic impairment",
            "Third trimester of pregnancy",
            "Aspirin-induced asthma / bronchospasm"
        ],
        "pregnancy_lactation": "🔴 **Pregnancy Category D in 3rd Trimester**: STRICTLY CONTRAINDICATED in 3rd trimester (risk of premature closure of fetal ductus arteriosus).",
        "alcohol_warning": "⚠️ High Risk: Alcohol combined with NSAIDs greatly increases the risk of stomach ulcers and gastrointestinal bleeding.",
        "substitutes": [
            "Combiflam Tablet (Sanofi)",
            "Brufen Plus Tablet (Abbott)",
            "Ibugesic Plus Tablet (Cipla)",
            "Flexon Tablet (Aristo)"
        ],
        "counseling": "Never take on an empty stomach. If you have a history of acidity or ulcers, pair with an antacid like Pantoprazole."
    },

    "aceclofenac_paracetamol": {
        "display_name": "Aceclofenac + Paracetamol (Zerodol-P)",
        "salt": "Aceclofenac 100mg + Paracetamol 325mg",
        "aliases": [
            "zerodol p", "zerodol-p", "hifenac-p", "dolowin plus", "aceclo plus",
            "zerodol", "hifenac", "aceclofenac"
        ],
        "category": "Selective COX-2 preferential NSAID + Analgesic",
        "schedule": "Schedule H",
        "indications": [
            "Osteoarthritis, Rheumatoid Arthritis, Ankylosing Spondylitis",
            "Acute dental pain, orthopedic pain, post-surgical pain",
            "Lumbago, cervical spondylosis, traumatic swelling and sprains"
        ],
        "adult_dosage": "1 tablet orally twice daily (morning and evening) after meals.",
        "pediatric_dosage": "Not recommended for children under 18 years.",
        "administration": "Take with or immediately after food.",
        "side_effects": [
            "Epigastric pain, nausea, dizziness, flatulence",
            "Elevation of hepatic enzymes, fluid retention"
        ],
        "contraindications": [
            "Active GI bleeding, ischemic heart disease, peripheral arterial disease, severe kidney failure"
        ],
        "pregnancy_lactation": "🔴 Contraindicated in pregnancy especially 3rd trimester.",
        "alcohol_warning": "⚠️ Strong Warning: Synergistic liver strain and GI ulceration.",
        "substitutes": [
            "Zerodol-P Tablet (Ipca)",
            "Hifenac-P Tablet (Intas)",
            "Dolowin Plus (Micro Labs)",
            "Aroff Plus (Unichem)"
        ],
        "counseling": "Take with food. Discontinue if you notice dark tarry stools or persistent stomach pain."
    },

    "mefenamic_dicyclomine": {
        "display_name": "Mefenamic Acid + Dicyclomine (Meftal-Spas)",
        "salt": "Mefenamic Acid 250mg + Dicyclomine HCl 10mg",
        "aliases": [
            "meftal spas", "meftal-spas", "meftal", "spasmo proxyvon", "cyclopam",
            "period pain", "stomach cramp", "colic pain"
        ],
        "category": "NSAID + Antispasmodic (Smooth Muscle Relaxant)",
        "schedule": "Schedule H",
        "indications": [
            "Primary dysmenorrhea (Painful menstrual periods / menstrual cramps)",
            "Spasmodic abdominal pain, intestinal colic, and biliary colic",
            "Ureteric colic and pain from renal stones"
        ],
        "adult_dosage": "1 tablet orally 2 to 3 times daily as needed for cramps, taken after meals.",
        "pediatric_dosage": "Consult pediatrician for pediatric colic drops/suspension.",
        "administration": "Take with or after food with a glass of water.",
        "side_effects": [
            "Dry mouth, blurred vision, mild dizziness, drowsiness (dicyclomine)",
            "Nausea, vomiting, dyspepsia"
        ],
        "contraindications": [
            "Glaucoma, myasthenia gravis, obstructive urinary tract disease, severe ulcerative colitis"
        ],
        "pregnancy_lactation": "🔴 Avoid during late pregnancy due to mefenamic acid.",
        "alcohol_warning": "⚠️ Moderate Caution: Increases drowsiness and dry mouth.",
        "substitutes": [
            "Meftal-Spas Tablet (Blue Cross)",
            "Cyclopam Tablet (Indoco)",
            "Spasmo-First (Mankind)",
            "Colimex Tablet (Wallace)"
        ],
        "counseling": "Highly effective for spasmodic menstrual pain. Take at the first onset of menstrual cramping with food."
    },

    "cefixime": {
        "display_name": "Cefixime",
        "salt": "Cefixime 200mg",
        "aliases": [
            "cefixime", "taxim-o", "taxim o", "taxim o 200", "zifi", "zifi 200",
            "mahacef", "mahacef 200", "ceftas", "omnicef"
        ],
        "category": "Third-Generation Cephalosporin Antibiotic",
        "schedule": "Schedule H1 (Prescription Required)",
        "indications": [
            "Uncomplicated urinary tract infections (cystitis, urethritis)",
            "Typhoid fever (enteric fever)",
            "Upper and lower respiratory tract infections (acute otitis media, pharyngitis, acute exacerbations of chronic bronchitis)",
            "Uncomplicated gonorrhea"
        ],
        "adult_dosage": "200 mg orally twice daily (every 12 hours) OR 400 mg once daily for 5 to 7 days.",
        "pediatric_dosage": "8 mg/kg/day divided into 1 or 2 doses (pediatric syrup).",
        "administration": "Can be taken with or without food. Taking with food reduces stomach upset.",
        "side_effects": [
            "Diarrhea / loose stools, abdominal pain, nausea, dyspepsia, headache"
        ],
        "contraindications": [
            "Known allergy to cephalosporin class of antibiotics or immediate penicillin anaphylaxis"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Safe and widely prescribed in pregnancy.",
        "alcohol_warning": "🟡 Moderate Caution: Can worsen GI distress and dehydration.",
        "substitutes": [
            "Taxim-O 200 (Alkem)",
            "Zifi 200 (FDC)",
            "Mahacef 200 (Mankind)",
            "Ceftas 200 (Intas)",
            "Omnicef-O (Sanofi)"
        ],
        "counseling": "Complete the full course prescribed. If watery diarrhea develops and persists, consult a physician."
    },

    "ciprofloxacin": {
        "display_name": "Ciprofloxacin",
        "salt": "Ciprofloxacin 500mg",
        "aliases": [
            "ciprofloxacin", "ciplox", "ciplox 500", "cifran", "cifran 500", "cipro"
        ],
        "category": "Fluoroquinolone Antibiotic",
        "schedule": "Schedule H1",
        "indications": [
            "Complicated and uncomplicated urinary tract infections (UTIs)",
            "Infectious bacterial diarrhea / gastroenteritis",
            "Bone and joint infections, intra-abdominal infections",
            "Typhoid fever, bacterial prostatitis"
        ],
        "adult_dosage": "500 mg orally every 12 hours for 5 to 7 days (up to 14 days for complicated UTIs).",
        "pediatric_dosage": "Not recommended in children due to potential arthropathy/cartilage damage, unless specific indications (complicated UTI/inhalational anthrax).",
        "administration": "Take with plenty of fluids. **Do NOT take with milk, yogurt, calcium-fortified juice, or antacids within 2 hours** (calcium and magnesium bind and deactivate ciprofloxacin).",
        "side_effects": [
            "Nausea, diarrhea, headache, insomnia, photosensitivity (sunburn risk)",
            "Black box warning: Tendinitis and tendon rupture (especially Achilles tendon), peripheral neuropathy, central nervous system effects"
        ],
        "contraindications": [
            "History of tendon disorders related to fluoroquinolones",
            "Concomitant tizanidine administration (severe hypotensive interaction)",
            "Myasthenia gravis (black box warning for exacerbation)"
        ],
        "pregnancy_lactation": "🔴 **Pregnancy Category C**: Avoid in pregnancy due to cartilage damage risk.",
        "alcohol_warning": "🟡 Moderate Caution: Enhances central nervous system toxicity.",
        "substitutes": [
            "Ciplox 500 (Cipla)",
            "Cifran 500 (Sun Pharma)",
            "Alcipro 500 (Alkem)",
            "Ciprobid 500 (Zydus)"
        ],
        "counseling": "Drink at least 2 liters of water daily to prevent crystal formation in urine. Stop immediately and call doctor if heel or tendon pain occurs."
    },

    "ofloxacin_ornidazole": {
        "display_name": "Ofloxacin + Ornidazole (O2)",
        "salt": "Ofloxacin 200mg + Ornidazole 500mg",
        "aliases": [
            "o2", "o2 tablet", "zenflox-oz", "zenflox oz", "ornof", "oflox oz", "loose motion medicine"
        ],
        "category": "Fluoroquinolone + Nitroimidazole Dual Antimicrobial",
        "schedule": "Schedule H1",
        "indications": [
            "Mixed bacterial and protozoal diarrhea / dysentery (Amoebiasis, Giardiasis)",
            "Gastrointestinal infections, food poisoning with cramps and loose motions",
            "Gynecological, pelvic, and dental infections caused by anaerobic bacteria"
        ],
        "adult_dosage": "1 tablet orally twice daily after meals for 3 to 5 days.",
        "pediatric_dosage": "Use pediatric suspension (O2 suspension) strictly under doctor supervision.",
        "administration": "Take after meals with water.",
        "side_effects": [
            "Metallic taste in mouth, nausea, loss of appetite, headache, dizziness"
        ],
        "contraindications": [
            "History of hypersensitivity to fluoroquinolones or nitroimidazoles",
            "Epilepsy / seizure disorders, pregnancy"
        ],
        "pregnancy_lactation": "🔴 Contraindicated in 1st trimester of pregnancy and lactation.",
        "alcohol_warning": "🔴 DANGEROUS: Severe disulfiram-like reaction (violent flushing, palpitations, vomiting, headache) from the Ornidazole component.",
        "substitutes": [
            "O2 Tablet (Medley)",
            "Zenflox-OZ (Mankind)",
            "Ornof Tablet (Aristo)",
            "Oflox-OZ (Cipla)"
        ],
        "counseling": "Drink Oral Rehydration Salts (ORS) alongside this medicine to stay hydrated. Complete the 3 to 5 day course."
    },

    "ondansetron": {
        "display_name": "Ondansetron",
        "salt": "Ondansetron 4mg / 8mg",
        "aliases": [
            "ondansetron", "emeset", "emeset 4", "vomikind", "vomikind 4", "ondem",
            "zofran", "vomiting medicine", "nausea medicine"
        ],
        "category": "Selective 5-HT3 Receptor Antagonist (Antiemetic)",
        "schedule": "Schedule H",
        "indications": [
            "Prevention and treatment of nausea and vomiting (viral gastroenteritis, chemotherapy, radiotherapy, post-operative)",
            "Severe motion sickness / vomiting refractory to prokinetics"
        ],
        "adult_dosage": "4 mg to 8 mg orally (or mouth-dissolving MD tablet) every 8 hours as needed. Maximum 16–24 mg/day.",
        "pediatric_dosage": "Based on weight (0.15 mg/kg per dose) or age: children 4–11 years typically 4 mg every 8 hours. Emeset syrup / MD.",
        "administration": "Can be taken with or without food. Mouth-dissolving (MD) tablets dissolve on tongue without water.",
        "side_effects": [
            "Headache (very common), constipation, sensation of flushing/warmth",
            "Rare: QT interval prolongation"
        ],
        "contraindications": [
            "Concomitant apomorphine use (severe profound hypotension)",
            "Congenital long QT syndrome"
        ],
        "pregnancy_lactation": "🟢 **Pregnancy Category B**: Often prescribed for hyperemesis gravidarum (severe pregnancy vomiting) under doctor supervision.",
        "alcohol_warning": "🟡 Moderate Caution: Can worsen dizziness.",
        "substitutes": [
            "Emeset 4 Tablet (Cipla)",
            "Vomikind 4 Tablet (Mankind)",
            "Ondem 4 Tablet (Alkem)",
            "Zofran 4 (Novartis)"
        ],
        "counseling": "Place the mouth-dissolving tablet on the tongue and let it melt. Take 30 minutes before food or travel if vomiting is expected."
    },

    "ors": {
        "display_name": "Oral Rehydration Salts (ORS)",
        "salt": "Sodium Chloride, Potassium Chloride, Sodium Citrate, Dextrose (WHO Standard Osmolarity Formula)",
        "aliases": [
            "ors", "electral", "electral powder", "w.h.o. ors", "enerzal", "prolyte", "dehydration"
        ],
        "category": "Oral Electrolyte & Fluid Replacement Therapy",
        "schedule": "OTC (Over-The-Counter)",
        "indications": [
            "Dehydration and electrolyte loss from acute diarrhea, vomiting, cholera",
            "Heat exhaustion, severe sweating, and dehydration from exercise or fever",
            "First-line life-saving therapy in all cases of acute loose motions"
        ],
        "adult_dosage": "Dissolve entire standard sachet (21.8g) in **exactly 1 Liter of clean drinking or boiled water**. Drink freely (typically 2 to 3 liters over 24 hours as needed).",
        "pediatric_dosage": "For infants and children: Give 50–100 ml after each loose stool using a clean spoon or cup. Continue breastfeeding uninterrupted.",
        "administration": "Mix ONLY with plain water. **Do NOT boil the mixed solution, and do NOT add sugar, salt, milk, or juice** (which alters the critical osmolarity). Use within 24 hours of mixing.",
        "side_effects": [
            "Extremely safe. If mixed with too little water (too concentrated), hypernatremia can occur."
        ],
        "contraindications": [
            "Severe intractable vomiting preventing oral intake (requires IV fluids)",
            "Unconscious patients, bowel perforation, or acute intestinal obstruction"
        ],
        "pregnancy_lactation": "🟢 100% Safe and essential during pregnancy and lactation.",
        "alcohol_warning": "🟢 Highly beneficial for correcting alcohol-induced dehydration and electrolyte depletion.",
        "substitutes": [
            "Electral Powder (FDC)",
            "Prolyte ORS (Cipla)",
            "W.H.O. ORS Sachet (Government / Generic)",
            "PBL ORS (Wallace)"
        ],
        "counseling": "ORS does not stop diarrhea immediately; it prevents fatal dehydration while the gut heals. Drink sips continuously."
    },

    "vitamin_b_complex": {
        "display_name": "Vitamin B-Complex + Zinc / Neurobion",
        "salt": "B1, B2, B3, B6, B12, Folic Acid + Zinc",
        "aliases": [
            "becosules", "neurobion", "neurobion forte", "b complex", "vitamin b",
            "cobadex forte", "mouth ulcer medicine", "nerve medicine"
        ],
        "category": "Essential Nutritional Coenzymes & Neurotropic Vitamins",
        "schedule": "OTC",
        "indications": [
            "Aphthous ulcers (Mouth ulcers and stomatitis)",
            "Peripheral neuropathy, tingling, numbness, nerve regeneration",
            "Adjuvant therapy during antibiotic treatment to replenish microflora-derived B-vitamins",
            "General fatigue, convalescence, and nutritional deficiency"
        ],
        "adult_dosage": "1 capsule or tablet orally once or twice daily after meals.",
        "pediatric_dosage": "Use pediatric syrup formulations under guidance.",
        "administration": "Take with or after food. Harmless bright yellow urine is normal due to Riboflavin (Vitamin B2) excretion.",
        "side_effects": [
            "Extremely safe. Very rare: Mild stomach upset or flushing"
        ],
        "contraindications": [
            "Known hypersensitivity to any vitamin component"
        ],
        "pregnancy_lactation": "🟢 Safe and beneficial under obstetrician guidance.",
        "alcohol_warning": "🟡 Chronic alcohol causes severe thiamine (B1) and folate deficiency; B-complex is strongly recommended.",
        "substitutes": [
            "Becosules Capsule (Pfizer)",
            "Neurobion Forte Tablet (P&G)",
            "Cobadex Forte (Sun Pharma)",
            "Optineuron (Lupin)"
        ],
        "counseling": "Do not be alarmed if your urine turns bright yellow; it is merely excess water-soluble Vitamin B2 leaving your body safely."
    }
}

# =============================================================================
# 2. DANGEROUS & COMMON DRUG-DRUG AND DRUG-FOOD INTERACTIONS
# =============================================================================
DRUG_INTERACTIONS: List[Dict[str, Any]] = [
    {
        "pair": {"paracetamol", "alcohol"},
        "severity": "🔴 HIGH RISK / HEPATOTOXIC",
        "title": "Paracetamol + Alcohol Interaction",
        "mechanism": "Alcohol induces hepatic CYP2E1 enzymes, accelerating conversion of Paracetamol into the reactive toxic intermediate NAPQI, while simultaneously depleting cellular glutathione. This drastically increases the probability of acute toxic hepatitis and liver necrosis even at moderate doses.",
        "guidance": "Do NOT consume alcohol while taking Paracetamol or Dolo. Never use Paracetamol to cure an alcohol hangover headache. Rehydrate with ORS and water instead."
    },
    {
        "pair": {"metronidazole", "alcohol"},
        "severity": "🔴 DANGEROUS / CONTRAINDICATED",
        "title": "Metronidazole / Ornidazole + Alcohol (Disulfiram-Like Reaction)",
        "mechanism": "Metronidazole and nitroimidazoles (Ornidazole in O2/Zenflox-OZ) inhibit the enzyme aldehyde dehydrogenase (ALDH). This causes acetaldehyde accumulation in blood, producing a violent Disulfiram-like reaction within minutes: facial flushing, severe throbbing headache, palpitations, tachycardia, nausea, copious vomiting, and hypotensive collapse.",
        "guidance": "STRICTLY AVOID all alcoholic beverages, cough syrups containing alcohol, and tinctures during treatment and for at least 48 to 72 hours after the last dose."
    },
    {
        "pair": {"aspirin", "warfarin"},
        "severity": "🔴 CRITICAL / BLEEDING HAZARD",
        "title": "Aspirin / NSAIDs + Oral Anticoagulants (Warfarin, Heparin, NOACs)",
        "mechanism": "NSAIDs inhibit platelet cyclooxygenase (COX-1), impairing platelet aggregation, while also causing gastric mucosal erosion. Combined with systemic anticoagulants, this results in synergistically elevated risk of major gastrointestinal and intracerebral hemorrhages.",
        "guidance": "Contraindicated unless specifically prescribed by a cardiologist under intense INR monitoring. Use Paracetamol for analgesia instead."
    },
    {
        "pair": {"ciprofloxacin", "antacid"},
        "severity": "🟠 MODERATE RISK / DRUG INACTIVATION",
        "title": "Fluoroquinolones (Ciprofloxacin/Levofloxacin) + Antacids / Milk / Calcium / Iron",
        "mechanism": "Multivalent cations (Al3+, Mg2+, Ca2+, Fe2+) chelate with the fluoroquinolone ring, forming insoluble chemical complexes that cannot cross the intestinal wall. Oral antibiotic bioavailability drops by up to 85%, causing clinical treatment failure and resistance.",
        "guidance": "Take Ciprofloxacin at least 2 hours before or 4 to 6 hours after taking antacids, calcium tablets, iron pills, or milk products."
    },
    {
        "pair": {"combiflam", "alcohol"},
        "severity": "🔴 HIGH RISK / GI BLEEDING",
        "title": "Ibuprofen / Combiflam / NSAIDs + Alcohol",
        "mechanism": "Both NSAIDs and ethanol directly disrupt the protective gastric mucosal barrier and inhibit gastroprotective prostaglandins. Concomitant use multiplies the risk of acute gastric erosions, peptic ulcers, and upper gastrointestinal bleeding.",
        "guidance": "Avoid alcohol entirely when taking NSAID pain relievers. Take Combiflam strictly after food with a glass of water."
    },
    {
        "pair": {"paracetamol", "ibuprofen"},
        "severity": "🟢 SAFE COMBINATION (WHEN USED AS DIRECTED)",
        "title": "Paracetamol + Ibuprofen (Combiflam)",
        "mechanism": "Paracetamol works centrally as an antipyretic/analgesic, while Ibuprofen works peripherally by reducing prostaglandin synthesis and tissue inflammation. Because they have different hepatic and renal metabolic pathways, they complement each other effectively.",
        "guidance": "Safe in fixed combinations (e.g. Combiflam) or alternating every 3–4 hours for stubborn fever/pain under clinical guidance. Take strictly after food to safeguard the stomach."
    },
    {
        "pair": {"metformin", "alcohol"},
        "severity": "🔴 HIGH RISK / LACTIC ACIDOSIS & HYPOGLYCEMIA",
        "title": "Metformin + Alcohol",
        "mechanism": "Alcohol impairs hepatic gluconeogenesis and lactate clearance, potentiating Metformin's inhibition of mitochondrial respiration. This combination drastically escalates the risk of fatal Lactic Acidosis and can trigger prolonged hidden hypoglycemia.",
        "guidance": "Patients on Metformin (Glycomet) must avoid binge drinking or regular heavy alcohol consumption."
    },
    {
        "pair": {"sildenafil", "nitroglycerin"},
        "severity": "🔴 FATAL INTERACTION / CONTRAINDICATED",
        "title": "PDE5 Inhibitors (Sildenafil/Tadalafil) + Nitrates (Sorbitrate/Nitroglycerin)",
        "mechanism": "Both agents dramatically increase cyclic GMP (cGMP) signaling in vascular smooth muscle. Co-administration causes synergistic profound systemic vasodilation, resulting in fatal hypotension and cardiac arrest.",
        "guidance": "ABSOLUTELY CONTRAINDICATED. Never take nitrates within 24–48 hours of taking a PDE5 inhibitor."
    }
]

# =============================================================================
# 3. CLINICAL OTC SYMPTOM & TRIAGE PROTOCOLS
# =============================================================================
SYMPTOM_PROTOCOLS: Dict[str, Dict[str, Any]] = {
    "fever": {
        "title": "Fever (Pyrexia) & Body Ache Clinical Protocol",
        "triage": "Fever is the immune system's physiological response to viral or bacterial infection.",
        "otc_remedies": [
            "**First-Line Analgesic/Antipyretic:** Paracetamol 650mg (Dolo 650, Calpol 650) 1 tablet every 4–6 hours as needed (max 4,000mg/day).",
            "**Supportive Measures:** Rest, copious oral hydration (water, coconut water, lemon water, light soups), and wear light cotton clothing.",
            "**Physical Cooling:** Tepid water sponge bath on forehead and neck if temperature exceeds 101°F."
        ],
        "red_flags": [
            "Temperature exceeding 103°F (39.4°C) or not reducing with antipyretics",
            "Fever lasting more than 3 consecutive days",
            "Stiff neck, severe photophobia, persistent vomiting, confusion, or breathing difficulty"
        ]
    },
    "headache": {
        "title": "Headache & Migraine Management",
        "triage": "Most headaches are tension-type (stress/screen fatigue) or vascular/migraine.",
        "otc_remedies": [
            "**First-Line Relief:** Paracetamol 650mg (Dolo 650) or Ibuprofen 400mg (Combiflam) taken with food.",
            "**Hydration & Rest:** Drink 500ml of water immediately; mild dehydration is a very common hidden headache trigger.",
            "**Quiet Dark Room:** Rest in a dim, silent room to reduce sensory stimulation for migraine-like throbbing pain."
        ],
        "red_flags": [
            "Sudden, catastrophic 'thunderclap' headache (worst headache of your life)",
            "Headache accompanied by fever, stiff neck, confusion, seizure, or focal neurological deficit (slurred speech, weakness on one side)"
        ]
    },
    "wet_cough": {
        "title": "Wet / Chesty Productive Cough Protocol",
        "triage": "Characterized by phlegm, rattling chest congestion, and mucus production.",
        "otc_remedies": [
            "**Expectorant + Mucolytic Syrup:** Levosalbutamol + Ambroxol + Guaiphenesin (Ascoril LS, Bro-Zedex LS) 5–10 ml 3 times daily after food.",
            "**Warm Fluids:** Drink warm water, herbal ginger/tulsi tea, and steam inhalation twice daily to liquefy bronchial secretions."
        ],
        "red_flags": [
            "Coughing up rust-colored, green, or blood-streaked sputum",
            "Shortness of breath, chest pain when inhaling, high fever",
            "Cough persisting beyond 2 weeks"
        ]
    },
    "dry_cough": {
        "title": "Dry / Ticklish Non-Productive Cough Protocol",
        "triage": "Characterized by throat tickle, hacking sensation, and no mucus.",
        "otc_remedies": [
            "**Antitussive Cough Suppressant:** Dextromethorphan syrup (Ascoril D, Chericof) 5–10 ml 3 times daily.",
            "**Throat Soothers:** Warm honey with ginger water, throat lozenges, warm saline gargles."
        ],
        "red_flags": [
            "Difficulty catching breath or wheezing",
            "Severe chest tightness or unexplained weight loss"
        ]
    },
    "acidity_heartburn": {
        "title": "Acidity, Heartburn & GERD Protocol",
        "triage": "Excess stomach acid refluxing into esophagus or irritating gastric lining.",
        "otc_remedies": [
            "**Proton Pump Inhibitor (PPI):** Pantoprazole 40mg or Pan D (Pantoprazole + Domperidone) 1 tablet taken **30 minutes before breakfast on an empty stomach**.",
            "**Immediate Neutralizer:** Antacid liquid/gel (Gelusil, Digene) 10–15 ml after meals for rapid heartburn relief.",
            "**Lifestyle:** Avoid spicy/fried foods, citrus, tea/coffee; do not lie down for 2 hours after meals; elevate bed head by 6 inches."
        ],
        "red_flags": [
            "Difficulty or pain while swallowing food (dysphagia)",
            "Vomiting coffee-ground material or passing black tarry stools",
            "Severe radiating chest pain (must exclude acute myocardial infarction)"
        ]
    },
    "loose_motions_diarrhea": {
        "title": "Acute Diarrhea & Gastroenteritis Protocol",
        "triage": "Frequent watery bowel movements causing dangerous dehydration.",
        "otc_remedies": [
            "**CRITICAL #1 STEP — Hydration:** Drink Oral Rehydration Salts (Electral / WHO ORS) dissolved strictly in 1 liter of water. Drink sips after every loose stool.",
            "**Probiotic:** Enterogermina, Sporlac, or fresh curd to restore gut flora.",
            "**Diet:** BRAT diet (Bananas, Rice, Applesauce, Toast/Khichdi). Avoid oily foods, milk, and sodas.",
            "**Antibiotic Note:** Do NOT self-medicate with antibiotics (O2, Flagyl) unless prescribed by a doctor for diagnosed bacterial/parasitic infection."
        ],
        "red_flags": [
            "Severe dehydration (extreme thirst, sunken eyes, dry mouth, no urine output for 8 hours)",
            "High fever with blood or mucus in stools (dysentery)",
            "Inability to retain liquids due to severe continuous vomiting"
        ]
    },
    "cold_runny_nose": {
        "title": "Common Cold, Sneezing & Allergic Rhinitis",
        "triage": "Viral upper respiratory infection or environmental allergen exposure.",
        "otc_remedies": [
            "**Non-Sedating Antihistamine:** Cetirizine 10mg (Cetzine) or Montair LC (Montelukast + Levocetirizine) 1 tablet at night.",
            "**Nasal Hygiene:** Saline nasal spray/drops (Otrivin S) to clear blocked passages naturally.",
            "**Steam Inhalation:** Inhale warm water steam with eucalyptus drops."
        ],
        "red_flags": [
            "Severe facial sinus pain with purulent green nasal discharge lasting > 10 days",
            "High fever, wheezing, or difficulty breathing"
        ]
    }
}

# =============================================================================
# 4. GENERAL MEDICAL CONCEPTS & DEFINITIONS
# =============================================================================
GENERAL_MEDICAL_CONCEPTS: Dict[str, Dict[str, str]] = {
    "blood_pressure": {
        "title": "What is Blood Pressure (BP)?",
        "content": """**Blood Pressure (BP)** is the lateral pressure exerted by circulating blood against the arterial walls.
It is recorded as two numbers (e.g., `120/80 mmHg`):
- **Systolic Pressure (Top number, ~120):** The pressure when the heart beats and contracts, pumping oxygenated blood into the arteries.
- **Diastolic Pressure (Bottom number, ~80):** The pressure in the arteries when the heart rests between contractions.

#### 📊 Blood Pressure Classification (AHA / Indian Guidelines):
| Category | Systolic (mmHg) | Diastolic (mmHg) | Action Needed |
|---|---|---|---|
| **Optimal / Normal** | Less than 120 | Less than 80 | Maintain healthy diet & exercise |
| **Elevated** | 120 – 129 | Less than 80 | Lifestyle modification, lower sodium |
| **Stage 1 Hypertension** | 130 – 139 | 80 – 89 | Medical consultation & lifestyle changes |
| **Stage 2 Hypertension** | 140 or higher | 90 or higher | Prescription antihypertensive drugs (e.g. Telma, Amlong) |
| **Hypertensive Crisis** | Higher than 180 | Higher than 120 | **EMERGENCY: Seek immediate hospital care** |

#### 💡 Essential Management Tips:
1. Reduce dietary salt/sodium intake (< 5g salt per day).
2. Exercise 30 minutes daily (brisk walking, swimming, cycling).
3. Manage stress, limit alcohol, and avoid tobacco smoking.
4. Take prescribed antihypertensives daily without skipping doses."""
    },

    "diabetes": {
        "title": "What is Diabetes Mellitus?",
        "content": """**Diabetes Mellitus** is a chronic metabolic condition where the body cannot effectively produce or utilize the hormone **insulin**, leading to chronically elevated blood glucose (blood sugar) levels.

#### 🩺 Types of Diabetes:
1. **Type 1 Diabetes:** Autoimmune destruction of insulin-producing beta cells in the pancreas. Requires daily insulin injections.
2. **Type 2 Diabetes (90%+ of cases):** Insulin resistance where cells do not respond effectively to insulin, coupled with progressive beta-cell decline. Managed with oral medications (Metformin, Glimepiride), diet, and lifestyle.
3. **Gestational Diabetes:** Blood sugar elevations first detected during pregnancy.

#### 📊 Blood Glucose Diagnostic Reference Ranges:
| Test | Normal Range | Prediabetes | Diabetes |
|---|---|---|---|
| **Fasting Blood Sugar (FBS)** | < 100 mg/dL | 100 – 125 mg/dL | **126 mg/dL or higher** |
| **Postprandial (PPBS, 2 hrs after meal)** | < 140 mg/dL | 140 – 199 mg/dL | **200 mg/dL or higher** |
| **HbA1c (3-month Average Sugar)** | < 5.7% | 5.7% – 6.4% | **6.5% or higher** |

#### ⚠️ Classic Symptoms (The 3 Ps):
- **Polyuria:** Frequent urination (especially at night).
- **Polydipsia:** Excessive unquenchable thirst.
- **Polyphagia:** Excessive hunger accompanied by unexplained weight loss."""
    },

    "antibiotic_resistance": {
        "title": "What is Antibiotic Resistance?",
        "content": """**Antibiotic Resistance** occurs when bacteria mutate and develop biological mechanisms to survive the drugs designed to destroy them, creating 'Superbugs'.

#### 🚫 Major Causes of Resistance:
1. **Stopping Antibiotics Early:** When a patient feels better after 2 days and stops taking prescribed antibiotics, the toughest surviving bacteria proliferate and become resistant.
2. **Taking Antibiotics for Viral Infections:** Antibiotics DO NOT kill viruses (Common cold, flu, viral sore throat, dengue). Using them for colds creates resistance without any benefit.
3. **Overusing Broad-Spectrum Antibiotics** without proper bacterial culture tests.

#### 🛡️ Golden Rules for Antibiotic Stewardship:
- **Always complete the full prescribed course** (e.g. 3 days for Azithral, 5–7 days for Augmentin/Taxim-O).
- Never share leftover antibiotics with family members.
- Never demand antibiotics from pharmacies for common viral colds."""
    },

    "generic_vs_branded": {
        "title": "What is the Difference Between Generic and Branded Medicine?",
        "content": """Both generic and branded medicines contain the **exact same active pharmaceutical ingredient (API)**, at the exact same strength, purity, safety profile, and therapeutic efficacy.

- **Branded Medicine (e.g. Augmentin 625 by GSK):** Developed and marketed under a proprietary brand name with heavy marketing, packaging, and patent investment, resulting in higher retail costs.
- **Generic Equivalent (e.g. Moxikind-CV 625 or Amoxicillin+Clavulanate):** Produced by approved pharmaceutical manufacturers after patent expiration, containing the identical therapeutic molecule at **50% to 85% lower cost to the patient**.

Government drug regulatory authorities (such as CDSCO in India and FDA in the USA) require generic drugs to prove **Bioequivalence**, ensuring they produce identical blood concentration and therapeutic cure rates as the original brand."""
    }
}
