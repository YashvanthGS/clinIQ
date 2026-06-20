SAMPLE CLINICAL TRIAL DOCUMENT — PLACEHOLDER
=============================================

IMPORTANT: This file is a plain-text placeholder.
Replace the files in data/sample_pdfs/ with real clinical trial PDFs
(e.g. downloaded from ClinicalTrials.gov or PubMed) before running ingestion.

To test the full RAG pipeline quickly, you can use any freely available
clinical study PDF. Good free sources:
  - ClinicalTrials.gov study results PDFs
  - PubMed Open Access articles (https://pubmed.ncbi.nlm.nih.gov)
  - FDA drug approval packages (https://www.fda.gov/drugs/drug-approvals-and-databases)
  - EMA assessment reports (https://www.ema.europa.eu/en/medicines)

STUDY TITLE: Phase III Study of Drug X in Advanced Non-Small Cell Lung Cancer (NSCLC)
TRIAL ID: CT-001
NCT NUMBER: NCT04512345
SPONSOR: AstraZeneca
PHASE: III
STATUS: Completed

ABSTRACT
--------
Background: Advanced NSCLC remains a leading cause of cancer-related mortality worldwide.
Drug X, a novel EGFR inhibitor, was evaluated in patients with locally advanced or
metastatic NSCLC harbouring EGFR exon 19 deletions or exon 21 L858R substitutions.

Objective: To assess the efficacy and safety of Drug X versus platinum-based chemotherapy
as first-line treatment in EGFR-mutant advanced NSCLC.

METHODS
-------
Study Design: Randomised, double-blind, placebo-controlled, multicentre Phase III trial.
Participants: 612 patients aged 18–80 years with histologically confirmed NSCLC,
  ECOG performance status 0–1, and at least one measurable lesion per RECIST 1.1.

Inclusion Criteria:
  - Age ≥ 18 years at time of informed consent
  - Histologically or cytologically confirmed NSCLC
  - Stage IIIB/IV disease not amenable to curative surgery/radiation
  - EGFR mutation (exon 19 del or L858R) confirmed on tumour tissue or ctDNA
  - ECOG PS 0 or 1
  - Adequate hepatic, renal, and haematological function

Exclusion Criteria:
  - Prior systemic therapy for advanced disease
  - Active brain metastases (unless stable ≥ 4 weeks)
  - Known hypersensitivity to EGFR inhibitors
  - Concomitant use of strong CYP3A4 inhibitors

Dosing Regimen:
  Drug X: 80 mg orally once daily, continuous dosing in 21-day cycles.
  Comparator: Carboplatin AUC 5 + Pemetrexed 500 mg/m² IV q3w for up to 6 cycles.

Randomisation: 1:1 allocation via interactive web response system (IWRS), stratified
  by EGFR mutation type and geographic region.

Blinding: Double-blind; patients and investigators blinded to treatment assignment.

PRIMARY ENDPOINT: Overall Survival (OS)

SECONDARY ENDPOINTS:
  - Progression-Free Survival (PFS)
  - Objective Response Rate (ORR)
  - Duration of Response (DoR)
  - Patient-reported outcomes (PRO) using EORTC QLQ-C30
  - Time to deterioration in global health status

STATISTICAL ANALYSIS:
  - Primary analysis: stratified log-rank test; HR estimated via Cox proportional hazards model.
  - Power: 90% power to detect HR = 0.72, two-sided α = 0.05.
  - Sample size: 612 patients (306 per arm); 430 OS events required.
  - Software: SAS Version 9.4 (SAS Institute, Cary NC).

SAFETY MONITORING:
  An independent Data Safety Monitoring Board (DSMB) reviewed unblinded data every
  6 months and had authority to recommend trial suspension.

RESULTS (SUMMARY)
------------------
  - Median OS: Drug X 28.3 months vs Chemotherapy 20.1 months (HR 0.68; 95% CI 0.54–0.84; p < 0.001)
  - Median PFS: 18.1 vs 10.3 months (HR 0.46; 95% CI 0.37–0.58)
  - ORR: 73% vs 31%

ADVERSE EVENTS:
  Common adverse events (≥ 20%) in Drug X arm:
    - Rash/dermatitis: 48%
    - Diarrhoea: 38%
    - Paronychia: 26%
    - Fatigue: 22%
  Grade 3/4 events: 34% (Drug X) vs 51% (Chemotherapy)
  Treatment-related deaths: 2 (0.7%) vs 5 (1.6%)

PROTOCOL AMENDMENTS:
  Amendment 1 (2021-08-15): Expanded eligibility to include patients with
    treated, stable brain metastases.
  Amendment 2 (2022-03-01): Added optional tumour biopsy at progression for
    resistance mechanism analysis.

BIOMARKERS:
  - Plasma ctDNA was assessed at baseline and at each cycle using next-generation sequencing.
  - T790M resistance mutation detected in 42% of progressors in the Drug X arm.

REGULATORY NOTES:
  - Breakthrough Therapy Designation granted by FDA (2020).
  - Filed for approval under FDA NDA and EMA MAA (Q4 2023).

CONFLICT OF INTEREST:
  The trial was funded by AstraZeneca. Lead investigators received research support
  and speaker fees from AstraZeneca, Roche, and Boehringer Ingelheim.

ETHICS:
  Informed consent was obtained from all participants. The protocol was approved by
  institutional review boards (IRBs) at each site in accordance with ICH-GCP E6(R2)
  and the Declaration of Helsinki.
