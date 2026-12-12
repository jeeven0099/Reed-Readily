You are helping test a search engine that finds clauses in a health plan's policies and procedures (P&Ps). The plan is a California Medi-Cal managed care plan. Its compliance analyst gets questions from the state regulator (DHCS) and must find the policy clause that answers each one. Below are 20 real policy clauses. For each clause, write the question a regulator or auditor would ask, worded so that this clause is the answer.

The test is whether the search can find the clause when the question uses different words from the policy. So the question must ask about the same requirement, but in fresh language:

1. Ask about the substance of the clause: who must do what, by when, under what condition. Use one requirement only; if the clause has several, pick the most specific one (a deadline, number, or condition beats a general statement).
2. Do not copy any run of 4 or more consecutive words from the clause. Use synonyms and the regulator's vocabulary instead of the plan's: for example "the plan" or "the MCP" instead of "CalOptima Health", "enrollee" or "beneficiary" instead of "Member", "delegated entity" instead of "Health Network", "within two weeks" may be kept as "14 days".
3. Keep any numbers, deadlines, and amounts, because a real question would include them. You may write them differently ("thirty (30) calendar days" -> "30 days").
4. Do not mention the policy number, the policy title, or the section label.
5. Write one or two sentences, in either style: "Does the P&P state that ...?" (like a DHCS questionnaire) or a plain question ("How quickly must the plan ...?").
6. If a clause is pure procedure with nothing a regulator would ask about (for example a list of internal form fields), still write the best question you can and set "weak" to true.

Return only a JSON array, one object per clause, in the same order, with exactly these keys:
  "clause_id": copied exactly from the input
  "question": your question
  "requirement": one short phrase naming the requirement you chose
  "weak": true or false

The clauses:

[1] clause_id: AA.1219a:III.B
policy topic: Member Advisory Committee
text: B. MAC meeting frequency
  1. The MAC shall hold its first regular meeting promptly after all initial members have been selected by the MAC selection committee and at least quarterly thereafter.
  2. The MAC shall adopt a yearly meeting schedule at the first regularly scheduled meeting in or after January of each year.
  3. MAC meetings shall be open to the public, in person or virtually, meeting information shall be posted publicly on CalOptima Health’s MAC webpage thirty (30) calendar days prior to the meeting, and in no event later than seventy-two (72) hours prior to the meeting.
  4. Attendance by a simple majority of appointed members shall constitute a quorum.
    a. A quorum must be present for any votes to be valid.


[2] clause_id: AA.1220:III.E
policy topic: Member Billing
text: E. Payment for services during a period of Retroactive Eligibility. If a Provider collected payment for Covered Services rendered to a Member during a period of Retroactive Eligibility, the Provider shall reimburse the Member and bill CalOptima Health.


[3] clause_id: DD.2006b:II.B
policy topic: CalOptima Health Community Network Member Primary Care Provider Selection/Assignment
text: B. As part of CalOptima Health’s commitment to these objectives, a CHCN Member is encouraged to select a participating PCP in accordance with the terms and conditions of this policy. If a CHCN Member does not select a participating PCP, CalOptima Health shall assign the Member to a participating PCP in accordance with this policy.


[4] clause_id: DD.2008:III.A.1
policy topic: Health Network and CalOptima Health Community Network Selection Process
text: 1. Upon receipt of the Member’s eligibility information from the Department of Health Care Services (DHCS), CalOptima Health shall send an enrollment packet to a Health Network Eligible Member. The enrollment packet shall include, but not be limited to, the following information:
  a. New Member Welcome Letter/CalOptima Health Medi-Cal Identification Card;
  b. CalOptima Health, Health Network Selection Form;
  c. Health Information Form;
  d. Medi-Cal Summary of Benefits;
  e. Invitation to a Member orientation;
  f. Health Network Selection Form Guide;
  g. Instructions on how to access the Provider Directory and Member Handbook;
  h. Initial Health Assessment;
  i. Notice of Nondiscrimination/Language Assistance Taglines; and
  j. Postage-paid envelope to return materials to CalOptima Health.


[5] clause_id: EE.1111:II.G.1
policy topic: Health Network Encounter Reporting Requirements
text: 1. Change in management companies: Testing shall begin no later than sixty (60) calendar days and completed no later than ninety (90) calendar days after a management company change. If testing is not completed timely, CalOptima Health may impose Sanctions for non-compliance in accordance with CalOptima Health Policy HH.2002: Sanctions.


[6] clause_id: EE.1101:II.D
policy topic: Additions, Changes, and Terminations to CalOptima Health Provider Information, CalOptima Health Provider Directory, and Web-based Directory
text: D. CalOptima Health shall submit the Medi-Cal Provider Directory to DHCS every six (6) months and shall include a PDF with the submission which DHCS can use for distribution, as needed.
  1. CalOptima Health shall submit the Medi-Cal Provider Directory to DHCS on a monthly basis.
  2. CalOptima Health shall address any findings during DHCS’ Provider Directory reviews or medial audits within the timeframe specified by DHCS.


[7] clause_id: FF.2011:III.D.1
policy topic: Directed Payments for Qualifying Services Rendered to CalOptima Health, Health Network Members When Health Networks are Financially Responsible for the Qualifying Services
text: 1. As soon as a Health Network has processed and paid a Designated Provider for a Directed Payment, a Health Network shall submit Directed Payment adjustment report(s) for Qualifying Services by the tenth (10th) calendar day after the month ends to CalOptima Health’s secure File Transfer Protocol (sFTP) site. A Health Network shall submit such adjustment report(s) in accordance with CalOptima Health’s requirements and using CalOptima Health’s proprietary format and file naming convention, as set forth in CalOptima Health Policy HH.2003: Health Network and Delegated Entity Reporting. CalOptima Health shall not reimburse a Health Network for any claim submitted in Directed Payment adjustment report(s) and received by CalOptima Health over thirteen (13) months from the month of service due to untimely submission.


[8] clause_id: FF.4000:III.C.3.e
policy topic: Whole-Child Model – Financial Reimbursement for Capitated Health Networks
text: e. Administrative and medical management components of CCS reimbursement will be based on total reimbursement at the established percentage, inclusive of all reimbursement attributed to the Measurement Period regardless of when paid, including the initial Capitation Payment, interim catastrophic reimbursement, and retrospective risk corridor settlements. The established percentage shall be the administrative rate established by DHCS for the WCM program for the rate period, subject to a final reconciliation process once DHCS issues final rates for the rate period.


[9] clause_id: FF.2003:II.D
policy topic: Coordination of Benefits
text: D. CalOptima Health or a Health Network shall not consider payment until both Medicare and any OHC has made payment as appropriate for a Member that has received services that fall within Medicare and/or the OHC’s scope of coverage or has denied payment as non-covered benefits.


[10] clause_id: GA.7110:III.A.9
policy topic: Street Medicine
text: 9. Billing and Claims Submission
  a. Providers shall submit timely claims in accordance with CalOptima Health’s Claims policies, in alignment with the service pathways indicated in DHCS APL 24-001: Street Medicine Provider: Definitions and Participation in Managed Care.
    i. Place of Services (POS) codes to Fee-for-Service Medi-Cal or CalOptima Health when rendering medical services for Street Medicine, of which include Outreach Site/Street – POS code 27, Homeless Shelter – POS code 04, Mobile Unit – POS code 15, and Temporary Lodging – POS code 16.
  b. Providers shall submit other reports to CalOptima Health, as defined in the final contract.
  c. For managed care Members, Street Medicine Providers must comply with the billing provisions for Street Medicine Providers as applicable to CalOptima Health’s policies and procedures.


[11] clause_id: GA.7111:III.A.4.b
policy topic: Health Network Certification Process
text: b. The Network Adequacy and Access Assurances Report (NAAAR)
  i. Section A of the template is prepopulated with the state’s Network adequacy and access standards for which Health Networks are held accountable as applicable.
  ii. Section B to be completed by CalOptima Health delineates the types of analyses used to monitor and determine the Network adequacy and access compliance of Health Networks.
  iii. Section C to be completed by CalOptima Health details the compliance results and findings of all the Subcontractor Network monitoring analyses conducted within the RY.


[12] clause_id: GG.1507:III.B.4
policy topic: Notification Requirements for Covered Services Requiring Prior Authorization
text: 4. The authorization period shall be determined according to the following:
  a. Acute Care Continuing Services: The authorization shall be valid until the date an Appeal or State Hearing decision is rendered, the date on which an Appeal is withdrawn or closed, the date the treating Practitioner documents that the Member is ready for a lower level of care, or the date of discharge, whichever is earliest.
  b. Non-Acute Continuing Services: The authorization shall be valid up to and including the date the Continuing Services were requested by the treating Practitioner, the date an Appeal or State Hearing decision is rendered, or the date on which the hearing Appeal is withdrawn or closed, whichever is earliest.


[13] clause_id: GG.1600:II.1.c
policy topic: Access and Availability Standards
text: c. IHCP: CalOptima Health must attempt to contract with each IHCP in its Service Area.
  i. CalOptima Health must submit documentation to DHCS of all efforts to contract with IHCPs.
  ii. When CalOptima Health receives a provider application from an IHCP, it must provide a written notice acknowledging receipt of the application within fifteen (15) days.
  iii. CalOptima Health shall allow IHCPs to voluntarily enter into a contract at any time. If CalOptima Health is unable to contract with an IHCP, CalOptima Health must allow eligible Members to obtain services from OON IHCPs.
  iv. If CalOptima Health does not have an IHCPs in the network, CalOptima Health shall allow eligible Members to obtain services from an out-of-network IHFs.


[14] clause_id: GG.1515:II.E
policy topic: Criteria for Medically Necessary ` Automobile Orthopedic Positioning Devices
text: E. CalOptima Health or a Health Network shall not authorize the purchase of standard commercially available car seats, vests, or harnesses that are required by California state law for children under six (6) years of age and under sixty (60) pounds.


[15] clause_id: GG.1666:III.C
policy topic: CalOptima Health Mobile Texting Program
text: C. To protect data costs incurred by Members and to fully inform Members of such possible costs, Members will receive one (1) Free to End User (FTEU) message through a special short code to welcome them to the CalOptima Health Mobile Texting Program. This welcome message:
  1. Is sent at no charge to the Member;
  2. Informs the Members that message charges (depending on their data plan) may apply to future text messages; and
  3. Notifies Members that they can opt-out of the program with a “STOP” reply to the welcome message at no charge to the Member. Once a Member replies “STOP,” a confirmation message will be sent out at no charge to the Member. If a Member does not reply “STOP,” the Member will continue to receive text messages from CalOptima Health.


[16] clause_id: GG.1834:III.A.2
policy topic: Multipurpose Senior Services Program (MSSP) Appeals, Grievances and Complaints Process
text: 2. Upon receipt of the MSSP Member’s Grievance, MSSP shall:
  a. Send the Member an Acknowledgement Letter within five (5) calendar days after receipt of a Grievance, indicating receipt of the Grievance and identifying a MSSP staff member whom the Member may contact regarding the Grievance, and provide the Member with an estimated completion date of Resolution.
  b. Investigate the Grievance, as necessary.
  c. Send the Member a Grievance Resolution Letter within thirty (30) calendar days after receipt of the Grievance.
  d. In the event the Resolution is not reached in thirty (30) calendar days, notify the Member in writing of the status of the Grievance and provide an estimated completion date of Resolution.


[17] clause_id: GG.1550:II.E.1
policy topic: Palliative Care Services
text: 1. Advanced Care Planning, including documented discussions between a physician or other qualified healthcare professional and a Member, family member, or legally recognized decision-maker. Counseling that occurs during these discussions shall address, but not be limited to, Advance Directives, such as Physician Orders for Life-Sustaining Treatment (POLST);


[18] clause_id: HH.3006:II.A
policy topic: Tracking and Reporting Disclosures of Protected Health Information
text: A. CalOptima Health shall maintain a tracking process for all oral, written, facsimile, electronic, or other form of Disclosures of PHI that is not related to Treatment, Payment, or Health Care Operations, to the Member, or when the Member authorized Disclosure, or other functions specified in this policy.


[19] clause_id: HH.3020:III.C.3
policy topic: Reporting and Providing Notice of Security Incidents, Breaches of Unsecured PHI/PII or other Unauthorized Use or Disclosure of PHI/PII
text: 3. DHCS shall approve the time, manner and content of any such notifications and their review and approval must be obtained before the notifications are made. Breaches of Unsecured PHI/PII or other Unauthorized Use or


[20] clause_id: HH.1107:II.K
policy topic: Fraud, Waste, and Abuse Investigation and Reporting
text: K. CalOptima Health’s Office of Compliance shall maintain a database and a uniform filing system to maintain suspected FWA referrals, including reports, investigations, and correspondence, in accordance with CalOptima Health’s Compliance Program. CalOptima Health’s Office of Compliance shall ensure appropriate confidentiality of case files, or other documentation relating to any investigation of a suspected FWA case.
