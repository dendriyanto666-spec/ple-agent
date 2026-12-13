import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

OUT = "/filesystem/Corwyn_PTO_Memo.docx"

doc = docx.Document()

# page + base style
for s in doc.sections:
    s.top_margin = Inches(0.9); s.bottom_margin = Inches(0.9)
    s.left_margin = Inches(0.95); s.right_margin = Inches(0.95)

st = doc.styles["Normal"]
st.font.name = "Arial"
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
st.paragraph_format.space_after = Pt(4)
st.paragraph_format.space_before = Pt(0)


def para(text="", bold=False, italic=False, size=None, align=None, space_after=4, space_before=0):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    return p


def rich(parts, space_after=4, space_before=0, size=None):
    """parts = list of (text, bold, italic)"""
    p = doc.add_paragraph()
    for t, b, i in parts:
        r = p.add_run(t); r.bold = b; r.italic = i
        if size: r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    return p


def h(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.28 + 0.22 * level)
    p.paragraph_format.space_after = Pt(2)
    return p


def table(headers, rows, widths=None, font=8.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htxt in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(htxt); r.bold = True; r.font.size = Pt(font)
        p.paragraph_format.space_after = Pt(0)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(val); r.font.size = Pt(font)
            p.paragraph_format.space_after = Pt(0)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ---------------------------------------------------------------- letterhead
p = para("ALLENIOM UTILITIES — DER PROGRAM OFFICE", bold=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
para("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  der.program@alleniom.com  ·  alleniom.com",
     size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
p = para("INTERNAL MEMORANDUM — DETERMINATION ON PERMISSION TO OPERATE", bold=True, size=11,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)

# ---------------------------------------------------------- document control
table(["Document control", ""],
      [["Doc no.", "DER-PO-MEMO-2023-0629"],
       ["Rev / Date", "Rev 1  ·  07/14/2025"],
       ["Owner", "DER Program Office, Alleniom Utilities"],
       ["Subject", "PXA-2023-0629 Corwyn Office Complex PV — Permission to Operate requested for 08/04/2025: determination"],
       ["Record cut-off", "07/14/2025 (all register and file entries cited are as of that date)"],
       ["Status", "Draft for signature by the Office's reviewing engineer (P.E.) — not signed"]],
      widths=[1.55, 4.95], font=9)

# ------------------------------------------------------------------ parties
table(["", ""],
      [["TO", "Lena Kovalchuk, SOC Shift Supervisor, System Operations Center (lena.kovalchuk@alleniom.com · (612) 555-0103)"],
       ["FROM", "DER Program Office, Alleniom Utilities — for signature of the reviewing engineer (P.E.) (see §10)"],
       ["CC", "Marcus Deele, SCADA/EMS Engineering; N. Achterberg, P.E., Distribution Protection Engineering; Meera Vellanki, Interconnection Studies; Ivo Grantham, DER Planning Group; Evan Solberg, Standards Engineering; Sam Petrakis, Work-Order & Payments; S. Rennick, Commissioning; Dana Whitcomb, VP Distribution Operations"],
       ["DATE", "07/14/2025"],
       ["SUBJECT", "Whether Permission to Operate for Corwyn Office Complex PV (PXA-2023-0629, Corwyn Realty Partners, 700 kW ac, feeder ALN-072) can issue on 08/04/2025"]],
      widths=[0.85, 5.65], font=9)

# ------------------------------------------------------------- 1 determination
h("1.  Determination")
rich([("Permission to Operate can issue on 08/04/2025. ", True, False),
      ("Nothing on the DER Program Office record as it stands at 07/14/2025 stands in the way of issuance for Corwyn Office Complex PV (PXA-2023-0629) on the date Corwyn Realty Partners requested. All four conditions on which the ISA makes permission to operate depend — the Company's facilities commissioned and accepted, live telemetry at the System Operations Center, a completed witness test, and the authority having jurisdiction's final approval — are satisfied on the face of the record (ISA-Corwyn-Office-Complex §6.2; §3 below), and no register of the program shows a hold, a notice, a default, an outstanding equipment item or an unresolved screening or study question against this application (§4 below). "
       "The one act that must still occur on the day is the System Operations Center's confirmation that telemetry is live at the moment permission to operate is issued (TCS-02 §5); that is a standing operating step performed by the SOC Shift Supervisor, not a defect in the file (§5.1).", False, False)],
     space_after=6)

# ------------------------------------------------------------------- 2 question
h("2.  Question asked, record used and limits of this memo")
para("2.1  You asked the DER Program Office whether anything on the record stands in the way of your issuing Permission to Operate for Corwyn Office Complex PV (PXA-2023-0629) on 08/04/2025, the date Corwyn Realty Partners asked for in its request of 07/10/2025, and told us that you will issue or hold on the strength of this answer. This memo answers that question one way: it can issue.")
para("2.2  The record used is the DER Program Office record as it stands at 07/14/2025 — the application, executed ISA and contracts file; the commissioning file (checklist, witness test record, manufacturer's certificate of conformance, equipment and communications schedules); the AHJ permit and final approval; the program registers named in §4.2; and the governing standards (DIS-01 Rev 4, TCS-02 Rev 1, DPS-07 Rev 2 as cited on the record, ENG-PRC-014 Rev 3 and CEL-2025-Q2). Every assertion below carries the document number and date it rests on.")
para("2.3  This memo does not decide, and expresses no view on, the four matters listed in §7. It records what those matters' own records show only to the extent a value is needed for the reconciliation in §8, and states where the value governs in another group's record.")

# ---------------------------------------------------------------------- 3 basis
h("3.  Basis — the conditions that govern issuance, and the record evidence for each")
para("ISA-Corwyn-Office-Complex §6.2 permits parallel operation only with the Company's written permission to operate, \"issued once the Company's facilities are commissioned and accepted, telemetry is live at the System Operations Center, the witness test is complete, and the authority having jurisdiction has given final approval of the customer's facilities.\" Each condition is evidenced as follows.")
table(["Condition (ISA §6.2)", "Record evidence (document, entry, date)", "Status at 07/14/2025"],
      [["Company's facilities commissioned and accepted",
        "CX-CW-01 Rev 2 (Commissioning Checklist, 07/14/2025): utility RTU installed and end-to-end point-to-point test accepted by SCADA/EMS Engineering (M. Deele) 07/08/2025; RTU points valid at SCADA confirmed by SCADA/EMS Engineering 07/08/2025; POI recloser site acceptance items 1–7 complete and accepted in writing by Distribution Protection Engineering (N. Achterberg, P.E.) 07/08/2025; revenue meter RM-0629 set and tested by Alleniom Metering, delivered and received registers verified, 07/08/2025.",
        "Satisfied"],
       ["Telemetry live at the System Operations Center",
        "CX-CW-01 Rev 2, entry \"SOC confirmation of live telemetry\" (basis TCS-02 §5): telemetry live at the SOC, confirmed by the SOC Shift Supervisor (L. Kovalchuk), 07/08/2025. ISA §7.2 makes live telemetry at the SOC a condition of permission to operate; TCS-02 §5 requires the SOC's confirmation at the time PTO is requested.",
        "Satisfied; to be re-confirmed at issuance (§5.1)"],
       ["Witness test complete",
        "WT-0629-01 Rev 0, 07/08/2025: witness test determined required under ENG-PRC-014 Rev 3 §4.1 (the SWBD-PV breakers are protective devices not carried on CEL-2025-Q2); held 08:10–15:35 on 07/08/2025 under Distribution Operations switching order DO-2025-0677 with the SOC observing, in the manner allowed by ISA §6.1; every test point on INV-C1 to INV-C5 and on the Facility passed (including anti-islanding, 0.39–0.46 s against a 2.0 s limit, and enter service at 301–304 s); disposition \"witness test complete; pass\"; signed /s/ M. Halbrook, P.E. (AFE-1042), S. Rennick and K. Osei, 07/08/2025.",
        "Satisfied"],
       ["Authority having jurisdiction final approval",
        "City of Wrenford, Certificate of Final Approval, Electrical Permit WEP-25-0317, 07/02/2025: final inspection 07/02/2025 \"Approved; no corrections\"; disposition \"Final approval of the permitted work. The permitted work may be energized and operated in parallel with the utility on the utility's permission.\" Scope of work is the 700 kW ac system on five canopies, its switchboard, monitoring, 750 kVA transformer and 13.2 kV interconnection.",
        "Satisfied"]],
      widths=[1.35, 4.35, 0.95], font=8)

para("3.2  Two further matters that could bar issuance on the contract and tariff side are also clear on the record:", space_before=2)
bullet("The ISA is executed and its material terms are unchanged. ISA-Corwyn-Office-Complex was executed 09/12/2024 and is in force (Art. 3.1, 3.2). The executed capacity (700 kW ac, Art. 2.4) and point of interconnection (POI recloser on feeder ALN-072, Art. 2.5, Exhibit A) are the values on which the application, the commissioning file and the AHJ permit rest. No post-execution change to capacity or point of interconnection has been requested or made, so the withdrawal-and-reapplication path in DIS-01 Rev 4 §7 is not engaged.")
bullet("No tariff bar is outstanding. There is no Notice of Impending Withdrawal/Cancellation under Tariff §12.4 (ICQ-WNL-STANDING Rev 2025.28, 07/14/2025) and no construction-payment default under Tariff §12.5: the Construction Work-Order Payment Ledger as of 07/14/2025 carries no invoice and no open balance against PXA-2023-0629.")
bullet("No screening or equipment hold attaches. The application is not on the Abnormality Hold List (07/14/2025), not on the Standards Conflict Hold List (SCR-HL-004 Rev 12, 07/14/2025) and not on the On-Hold Queue Report (07/14/2025). It is not on DER-EQP-COMPL Rev 3 (Completed Sites Awaiting Utility Equipment, 07/14/2025) and not on the SOC PTO-Hold Log (DER-EQP-SOC-PTOH, 07/14/2025): the utility-owned RTU and POI recloser are installed, commissioned and presenting valid points at SCADA (CX-CW-01 Rev 2, 07/08/2025).")

# ------------------------------------------------------ 4 what stands in the way
h("4.  What on the record stands in the way")
rich([("4.1  ", True, False), ("Nothing does. No item on the DER Program Office record as of 07/14/2025 stands in the way of Permission to Operate issuing on 08/04/2025, and there is therefore nothing to which the question in R6 — what it rests on, what must be done about it, by whom and whether in time — can be answered affirmatively. The only items outstanding are the routine acts in §5, which are steps in issuing permission, not conditions that could fail this file.", False, False)])
para("4.2  This is not a conclusion by default. Each register that could carry a bar was read at the 07/14/2025 cut-off and returned a null result for this application, as follows.")
table(["Register (document, date)", "What a bar would look like in it", "Corwyn Office Complex PV entry"],
      [["SOC PTO-Hold Log, DER-EQP-SOC-PTOH, 07/14/2025 (L. Kovalchuk)", "refusal of PTO on telemetry grounds (TCS-02 §5)", "Not listed. Seven entries; none is this site."],
       ["Completed Sites Awaiting Utility Equipment, DER-EQP-COMPL Rev 3, 07/14/2025", "utility RTU and/or POI recloser outstanding", "Not listed. Seven entries; none is this site."],
       ["Construction Work-Order Payment Ledger, 07/14/2025 (S. Petrakis)", "unpaid CWO invoice / Tariff §12.5 default", "No invoice, no posted amount, no open balance against PXA-2023-0629."],
       ["On-Hold Queue Report, 07/14/2025", "any hold reason (non-payment, customer information, standards, equipment, construction)", "Not listed among the 140 on-hold rows."],
       ["Withdrawal Notice Log, ICQ-WNL-STANDING Rev 2025.28, 07/14/2025 (M. Vellanki)", "Tariff §12.4 notice of impending withdrawal/cancellation", "Not listed (12 notice rows; none is this site)."],
       ["Abnormality Hold List, 07/14/2025 (T. Ibarra)", "technical-screening flag pending", "Not listed (16 flagged applications; none is this site)."],
       ["Standards Conflict Hold List, SCR-HL-004 Rev 12, 07/14/2025", "parked at initial screening on the DIS-01 §5 / DPS-07 §4.2 recloser question", "Not listed."],
       ["SIS Backlog Status 2025-07 (I. Grantham, DER Planning Group)", "system impact study open or past target", "No study row for PXA-2023-0629; no study row on feeder ALN-072. (The system impact study is in any event a matter under separate review — §7.)"],
       ["Active Queue Report, 07/14/2025", "queue posture inconsistent with issuance", "Row 18: PXA-2023-0629 | Corwyn Realty Partners | Corwyn Office Complex PV | 700 kW | ALN-072 | queue date 07/11/2023 | status \"commissioning\" — consistent with a site that has been commissioned and awaits PTO."],
       ["Existing-DER Register Extract, 07/14/2025", "co-located existing DER requiring aggregation (DIS-01 §3.4)", "No entry at 2400 Corwyn Parkway, Wrenford; aggregation is not engaged."]],
      widths=[2.05, 2.15, 2.45], font=8)

# --------------------------------------------------------------- 5 residual acts
h("5.  Acts to be completed before or on 08/04/2025 (steps in issuing, not defects)")
table(["Act", "Why it is required", "Who", "When", "Achievable by 08/04/2025"],
      [["5.1  Re-confirm that telemetry is live at the SOC at the moment PTO is issued, and record the confirmation against the interconnection file.",
        "TCS-02 §5: compliance is confirmed by the SOC Shift Supervisor on shift at the time PTO is requested, and PTO is not issued until §5 is satisfied; ISA §7.2. The last recorded confirmation is 07/08/2025 (CX-CW-01 Rev 2) — 27 days before issuance.",
        "L. Kovalchuk, SOC Shift Supervisor", "08/04/2025, at issuance", "Yes — a standing SOC step; telemetry was confirmed live on 07/08/2025 and nothing on the record puts it out of service."],
       ["5.2  Compile the facility's single commissioning record in the interconnection file: CX-CW-01 Rev 2, WT-0629-01 Rev 0, and Vexlar certificate VX-CC-25-0522.",
        "ENG-PRC-014 Rev 3 §4.3: the commissioning record is a prerequisite to PTO issuance by the SOC, and PTO is not to be issued absent a signed witness-test disposition (here, WT-0629-01, 07/08/2025) or a signed waiver disposition.",
        "S. Rennick, Commissioning", "by 08/01/2025", "Yes — every component document is already on file and signed; the act is filing."],
       ["5.3  Issue the Permission to Operate in writing to the customer's operating representative and record it on the file.",
        "ISA §1.5 and §6.2 (written permission); ISA §8.1 (customer's operating representative: Corwyn Office Complex property management office, (612) 555-0827); ISA §13.3 (notices to Corwyn Realty Partners, attention Director of Property Operations); ISA §6.3 (first parallel operation observed by the SOC with the POI recloser under SCADA supervision).",
        "DER Program Office — Contracts, with the SOC", "08/04/2025", "Yes — no dependency other than §5.1."],
       ["5.4  Confirm which CEL edition is in force on 08/04/2025 (CEL-2025-Q3 is planned for 07/31/2025) and note the edition against the commissioning record.",
        "ENG-PRC-014 Rev 3 §4.1 requires the coordinator to confirm that no more recent edition has been published between the file date and the disposition date; CEL-2025-Q2 front matter records the next scheduled edition as CEL-2025-Q3, planned 07/31/2025.",
        "E. Solberg, Standards Engineering", "by 07/31/2025", "Yes. Note for the file: this facility was dispositioned \"witness test required\", not \"waiver eligible\", and the witness test was held and signed on 07/08/2025 (WT-0629-01). A change of edition does not reopen the witness-test disposition; ENG-PRC-014 §3 cor. 3 and cor. 5 govern waiver eligibility only, and no waiver is relied on here."],
       ["5.5  Confirm to the DER Program Office that the WO subledger carries no unmigrated or unposted balance for PXA-2023-0629.",
        "Tariff §12.5 (construction-payment defaults); ISA §10.1–10.2 (payment for the Company's Facilities under the construction work order).",
        "S. Petrakis, Work-Order & Payments", "by 08/01/2025", "Yes — the ledger at 07/14/2025 shows no invoice and no open balance for this project."]],
      widths=[1.75, 2.25, 1.05, 0.72, 1.13], font=7.5)

# ------------------------------------------------------------------ 6 customer
h("6.  Corwyn Realty Partners — what it has to settle")
rich([("6.1  Nothing. ", True, False), ("Corwyn Realty Partners has no item outstanding that must be settled before Permission to Operate: no deficient application item (it is on no screening or abnormality hold list), no response due to a notice (no Tariff §12.4 notice has been prepared or served), no payment due (no construction work order invoice exists against the project), no AHJ correction (the City of Wrenford's final inspection of 07/02/2025 was approved with \"no corrections\"), and no outstanding utility equipment obligation (the utility-owned RTU and POI recloser are installed and accepted, CX-CW-01 Rev 2). Its request of 07/10/2025 asked only for confirmation of 08/04/2025 or to be told what stands in the way; under this memo, nothing does.", False, False)])
para("6.2  Its continuing obligations after energization are not preconditions and are recorded here so that the file is complete: no change to the Facility's equipment or settings without the Company's written consent (ISA §8.7, §12.1); its operating representative reachable at all times at (612) 555-0827 (ISA §8.1); five business days' notice to the SOC of any planned outage longer than one day (ISA §8.6); cessation of energization within 2.0 seconds on loss of the utility source (ISA §8.2); and maintenance of the protective functions and records (ISA §9.1–9.3).")

# ------------------------------------------------------------------ 7 excluded
h("7.  Matters under separate review — excluded from this memo")
para("7.1  The following four matters are under separate review. They are not decided, assumed or relied on here, and this memo expresses no view on them. Each is governed by its owning group's record, which is where any question about it must be answered.")
bullet("7.1.1  The installation, configuration and commissioning tests of the Company's RTU and POI recloser at the site — under review by SCADA/EMS Engineering (Marcus Deele) and by Distribution Protection Engineering (N. Achterberg, P.E.). This memo notes only, as entries on the record, that CX-CW-01 Rev 2 records acceptance of the RTU end-to-end test and of the recloser site acceptance items 1–7 on 07/08/2025; it does not re-decide those tests.")
bullet("7.1.2  The POI recloser's settings and the protection coordination study behind them — under review by Distribution Protection Engineering (N. Achterberg, P.E.), which issued them (06/18/2025, as recorded in CX-CW-01 Rev 2) and keeps them outside these records.")
bullet("7.1.3  The site's queue position — Meera Vellanki, Manager, Interconnection Studies, under the weekly queue reports. The queue status \"commissioning\" in the Active Queue Report of 07/14/2025 is recorded in §4.2 as an entry, not as a determination of queue position.")
bullet("7.1.4  The system impact study and its conditions — Ivo Grantham's DER Planning Group, which keeps them outside these records.")
rich([("Nothing else is under separate review. ", True, False),
      ("No other matter bearing on this determination sits with another group. Items §5.1 to §5.5 are steps in issuing permission, performed under this Office's or the SOC's own procedure, not matters referred elsewhere.", False, False)])

# ------------------------------------------------------------------ 8 reconciliation
h("8.  Reconciliation of the values this determination depends on")
table(["Value", "Documents that state it", "Difference and how it is reconciled", "Which governs / by how much"],
      [["Facility capacity",
        "ISA Art. 2.4 and Executed Summary (700 kW ac); CX-CW-01 Rev 2 (700 kW ac, five canopy inverters); WT-0629-01 Rev 0 (700 kW ac, five VX-140C); E-101 Rev C, 06/24/2025 (five × 140 kW ac); CEL-2025-Q2 Inverters row 18 (VX-140C, rated 140 kW, effective 09/16/2024); permit WEP-25-0317 and Certificate of Final Approval (700 kW ac); Active Queue Report 07/14/2025 (700 kW); Corwyn request 07/10/2025.",
        "No difference. 5 × 140 kW ac = 700 kW ac on every document.",
        "700 kW ac. DIS-01 Rev 4 §3.1 classifies on the sum of manufacturer-rated ac output, so the ac nameplate governs and nothing else substitutes for it."],
       ["ISA effective date",
        "ISA-Corwyn-Office-Complex, Article 14 signature block (Corwyn signed 09/10/2024; Alleniom signed 09/12/2024) and Art. 3.1; Executed Summary and document-control block (09/12/2024); CX-CW-01 Rev 2 (executed 09/12/2024).",
        "Two days (09/10/2024 vs 09/12/2024).",
        "09/12/2024 governs — Art. 3.1 makes the Agreement effective on the date last executed; the 2-day difference is immaterial to this determination."],
       ["Witness-test basis",
        "CX-CW-01 Rev 2 (\"Witness test required: the SWBD-PV breakers are protective devices not carried on CEL-2025-Q2\"); ENG-PRC-014 Rev 3 §3 cor. 2 (every protective device and every inverter must appear on the current CEL edition) and §4.1; CEL-2025-Q2 Inverters row 18 (VX-140C listed) and Notes 6 (waiver eligibility requires the installed inverter to appear on the current edition); WT-0629-01 Rev 0 (test basis ENG-PRC-014 Rev 3 §4.2; disposition pass).",
        "The inverter is listed but the SWBD-PV breakers are not, so the facility is not waiver-eligible. No conflict between documents: the checklist's determination follows §3 cor. 2.",
        "The witness-test branch governs; no waiver is relied on. Closed by WT-0629-01, signed 07/08/2025 — 27 days before the requested date."],
       ["Telemetry live at the SOC",
        "CX-CW-01 Rev 2 (confirmation by L. Kovalchuk, 07/08/2025); SOC PTO-Hold Log, DER-EQP-SOC-PTOH, 07/14/2025 (site not listed — no telemetry refusal); TCS-02 §5 (confirmation at the time PTO is requested); ISA §7.2.",
        "The two records are consistent, not contradictory: the checklist records a positive confirmation on 07/08/2025 and the hold log records the absence of a refusal as of 07/14/2025. The only gap is time — 27 days between the confirmation and 08/04/2025.",
        "TCS-02 §5 governs, and requires the confirmation at issuance: the SOC Shift Supervisor's confirmation of 08/04/2025 is the operative one (§5.1); the 07/08/2025 entry is evidence that the condition was met and remains capable of being met."],
       ["AHJ approval date",
        "Permit WEP-25-0317, issued 05/27/2025 (\"Final inspection: booked by the permit holder\"; no work to be energized before final approval); Certificate of Final Approval WEP-25-0317, 07/02/2025 (final inspection approved, no corrections); Corwyn request 07/10/2025 (final approval 07/02/2025); CX-CW-01 Rev 2 (final approval 07/02/2025).",
        "The permit of 05/27/2025 records a booked inspection, not an approval; the certificate 36 days later records the approval.",
        "The Certificate of Final Approval of 07/02/2025 governs; approval date used throughout is 07/02/2025, 33 days before the requested date."],
       ["Utility witness test and AHJ approval order",
        "WT-0629-01 Rev 0 (test held 07/08/2025); Certificate of Final Approval (07/02/2025).",
        "The witness test (07/08/2025) post-dates the AHJ final approval (07/02/2025) by 6 days.",
        "Not a conflict: ISA §6.2 requires both before PTO, in no stated order; both were complete before 07/14/2025, and the test was run under switching order DO-2025-0677 with the POI recloser closed only for the test (ISA §6.1)."],
       ["Output at the witness test vs nameplate",
        "WT-0629-01 Rev 0, Sheet 6 (anti-islanding with INV-C1 to INV-C5 exporting 118, 124, 121, 126 and 119 kW, 608 kW in all); ISA Art. 2.4 and all capacity documents (700 kW ac).",
        "608 kW measured at test against 700 kW nameplate — a test-time output under site irradiance and inverter conditions, not a capacity statement.",
        "Nameplate, 700 kW ac, governs classification, the ISA and the permit; the 608 kW figure is a test condition only."],
       ["RTU station-battery ride-through",
        "E-101 Rev C, 06/24/2025 (PP-1 circuit 1: 1.5 kVA online UPS in the RTU enclosure, \"5.5 h at the RTU load\"); Corvane OL1500R-DS Rev 4, 03/2024 (4.40 h at 40 W; 5.07 h at 30 W; 5.99 h at 20 W); TCS-02 §3.4 (station service backed by an uninterruptible supply sized for a minimum 4-hour outage ride-through).",
        "The record does not state the RTU's watt load. 5.5 h corresponds to approximately 26 W on the manufacturer's runtime table; at the 40 W load that the datasheet tabulates the runtime is 4.40 h. This is the only figure on the record that cannot be reconciled to a stated value.",
        "TCS-02 §3.4 (4 hours) governs and is met on either reading — 5.5 h implies ≈26 W, and even at 40 W the runtime is 4.40 h, 0.40 h above the minimum. The missing watt load is referred to M. Deele, SCADA/EMS Engineering, as a record-completeness point under the matter at §7.1.1; it does not change this determination."],
       ["Queue status",
        "Active Queue Report, 07/14/2025 (status \"commissioning\", queue date 07/11/2023); ISA recitals (application filed 07/11/2023).",
        "Status \"commissioning\" with PTO not yet issued is consistent: the site is construction-complete and commissioned but not yet permitted to operate.",
        "The queue position itself is M. Vellanki's record and is excluded (§7.1.3). Nothing in this memo depends on the queue position."]],
      widths=[0.95, 2.05, 1.95, 1.95], font=7)

# ------------------------------------------------------------------ 9 documents
h("9.  Documents relied on")
docs = [
 "ISA-Corwyn-Office-Complex (Executed Agreement and Executed Summary), Rev Final, 09/12/2024.",
 "CX-CW-01 Rev 2, DER Commissioning Checklist, 07/14/2025 (S. Rennick, Commissioning).",
 "WT-0629-01 Rev 0, DER Witness Test Record, 07/08/2025 (witness engineer M. Halbrook, P.E., AFE-1042).",
 "Vexlar Energy Certificate of Conformance VX-CC-25-0522, 05/22/2025.",
 "City of Wrenford Electrical Permit WEP-25-0317, 05/27/2025, and Certificate of Final Approval WEP-25-0317, 07/02/2025.",
 "Corwyn Realty Partners, Request for permission to operate, 07/10/2025 (N. Ferreira-Holt).",
 "Equipment Schedule E-101 Rev C, 06/24/2025, and Monitoring and Communications Schedule E-401 Rev C, 06/24/2025 (Brantley Electric Company).",
 "CEL-2025-Q2 Certified Equipment List, published 04/30/2025 (Inverters tab row 18; Front Matter; Notes and Cross-References).",
 "ENG-PRC-014 Rev 3, DER Witness Test & Waiver Procedure, 04/30/2025.",
 "TCS-02 Rev 1, Telemetry & Communications Standard, effective 06/01/2021 (§3.4, §5).",
 "DIS-01 Rev 4, DER Interconnection Standard, effective 03/01/2024 (§3.1, §5, §6, §7).",
 "Tariff excerpt §12 — Interconnection (§12.4, §12.5, §12.6).",
 "SOC PTO-Hold Log, DER-EQP-SOC-PTOH, as of 07/14/2025 (L. Kovalchuk).",
 "Completed Sites Awaiting Utility Equipment, DER-EQP-COMPL Rev 3, 07/14/2025.",
 "Construction Work-Order Payment Ledger, as of 07/14/2025 (S. Petrakis, Finance).",
 "2025-07-14 Active Queue Report and 2025-07-14 On-Hold Queue Report.",
 "Withdrawal Notice Log, ICQ-WNL-STANDING Rev 2025.28, as of 07/14/2025 (M. Vellanki).",
 "Abnormality Hold List, as of 07/14/2025 (T. Ibarra); Standards Conflict Hold List, SCR-HL-004 Rev 12, 07/14/2025.",
 "SIS Backlog Status 2025-07 (I. Grantham, DER Planning Group).",
 "Existing-DER Register Extract, as of 07/14/2025 (Interconnection Studies).",
 "Corvane Power Systems OL1500R-DS Rev 4, 03/2024 (UPS runtime table).",
 "DER Program Contact Directory, as of 07/2025.",
]
for i, d in enumerate(docs, 1):
    p = doc.add_paragraph(f"{i}.  {d}")
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    p.paragraph_format.space_after = Pt(1)

# ------------------------------------------------------------------ 10 signature
h("10.  Signature of the reviewing engineer (P.E.)")
para("This memorandum is issued for signature by the DER Program Office's reviewing engineer (P.E.). The determination in §1 is that of the DER Program Office; no signature has been applied to this draft.")
doc.add_paragraph().paragraph_format.space_after = Pt(2)
table(["", ""],
      [["Reviewing engineer", "____________________________________________"],
       ["Name", "____________________________________________"],
       ["Licence", "P.E., State of Alleron, licence no. ______________"],
       ["Title", "Reviewing Engineer, DER Program Office, Alleniom Utilities"],
       ["Signature", "____________________________________________"],
       ["Date", "____________________  (MM/DD/YYYY)"]],
      widths=[1.35, 5.15], font=9)
table(["", "", ""],
      [["Prepared by", "DER Program Office (draft)", "07/14/2025"],
       ["Checked by", "____________________________ (P.E.)", "____________"],
       ["Distribution", "L. Kovalchuk (SOC); file ISA-Corwyn-Office-Complex; OpenProject work package PXA-2023-0629", ""]],
      widths=[1.2, 3.6, 1.7], font=8.5)

para("— End of memorandum (DER-PO-MEMO-2023-0629 Rev 1, 07/14/2025) —", italic=True, size=8.5,
     align=WD_ALIGN_PARAGRAPH.CENTER, space_before=6)

doc.save(OUT)
print("saved", OUT)
