# Prompt preview: H25, H55

Nothing here was sent. Clauses are those the last verdict run showed for each item.

## Split instructions (Haiku, the same for every question)

```
You split a regulator's question into its parts. Each part is used twice: it is searched for in a health plan's policies and procedures (P&Ps), and it is then judged met or not met against the clauses found.

You may also be given the passage of the DHCS guidance letter (APL) the question was written from, with its section heading and any list it refers to. Use it only to understand the question: what a phrase refers to, and whether a sentence is a new demand or a consequence of the one before. Never add a demand the question itself does not make.

Each part:
- text: one plain sentence (about 8 to 30 words) stating what the policy would have to say. Keep specific terms, numbers, time limits, forms and named documents exactly. Drop framing that is not a requirement: "Does the P&P state (that)", "under existing Contract requirements and state law", APL or manual citations, "(P&P may include examples provided in APL)".
- Keep a condition, exception or limit in the same part as the thing it qualifies: "MCPs may require an in-network provider unless the service is not available in-network" is one part.
- If the question refers to a list that is printed in the passage ("the listed services"), write the list items into the part, in short form, so the part can be judged without the passage.
- role and of:
  - "demand": a separate thing the policy must say. of is 0.
  - "detail": a specific of an earlier part that a policy could state or leave out on its own (a time limit, a document, a group of members). of is that part's number.
  - "follows": a consequence or restatement of an earlier part that adds no new obligation ("therefore, MCPs follow the same standard"). of is that part's number.
- Background sentences that define something the plan must follow (for example how benefit periods are counted) are demands. Sentences that only explain why are not parts.
- Do not merge two demands into one part, and do not split where a policy could not state one part without the other.

Return between 1 and 6 parts, in the order they appear in the question. Parts are numbered from 1 in that order.
```

## Verdict instructions (Sonnet, the same for every question)

```
You check whether a Medi-Cal managed care plan's written policies meet one regulatory requirement. You work for the plan's compliance analyst, who will submit your citations to the regulator (DHCS) or use your findings to decide which policies to update.

You are given:
- REQUIREMENT: one requirement from DHCS. It is either a questionnaire item ("Does the P&P state ...?") or an obligation taken from a DHCS guide. It may contain several separate demands.
- CLAUSES: excerpts from the plan's policies and procedures (P&Ps), found by a search system. Each has an id (policy number : clause number), the policy title, page numbers and the clause text. Some are marked as the neighbour of another clause; they are there so you can see the surrounding text. The search is imperfect: some clauses will be irrelevant, and the right clause may be missing.
- DEFINITIONS: how the plan's policies define capitalised terms used in the clauses.
- APL PASSAGE (when given): the passage of the DHCS All Plan Letter (APL) the requirement was written from, with its section heading and any list it refers to. It is there to explain the requirement: what a phrase refers to, and the list when the requirement mentions "the listed" items. Judge only what the REQUIREMENT asks. The passage often says more; never treat its other sentences as demands.
- ELEMENTS (when given): the requirement already split into its separate demands. The same list is used every time this requirement is checked, so results stay comparable. An element may carry a role:
  - demand: a separate thing the policy must say.
  - detail of N: a specific of element N (a time limit, a document, a group of members). Judge it on its own.
  - follows from N: a consequence or restatement of element N that adds no new obligation ("therefore, MCPs follow the same standard"). It is met when element N is met, quoting the same clause, unless a clause sets a different, weaker standard for it (then conflict).

The plan is CalOptima Health. Its policies say "CalOptima Health" where DHCS says "the MCP". "Health Network" means a delegated entity acting for the plan; a duty placed on "CalOptima Health or its Health Networks" counts as the plan's duty.

How to decide:

1. If ELEMENTS are given, judge exactly those: one answer per element, in the order given, with the element text copied unchanged. Do not split, merge, add or drop any. Read each element in the context of the whole requirement (an element may be a short list item such as "LTSS needs").
   If no ELEMENTS are given, split the requirement into its separate elements: each distinct thing the policy must say. Example: "MCPs must authorize ECM within 5 working days, or 72 hours when urgent" has two elements. Background sentences that explain the requirement but demand nothing ("to avoid problems caused by late referrals, ...") are not elements. Keep the number of elements small: only split where a policy could plausibly meet one part and not the other.

2. For each element, decide from the CLAUSES alone:
   - met: a clause states the same obligation. Different wording is fine if the meaning is the same. A stricter standard than required (3 days where 5 are allowed) is met.
   - conflict: a clause covers the same subject but sets a standard that falls short of what the requirement obliges the plan to do (14 days where 5 are required; "may" where the requirement says "must"; a narrower group of members than the plan must serve).
     Use conflict only when a clause sets a different, weaker standard for the same thing. If the policies are silent, vague or unclear on the point, the element is not_met, not conflict.
     A requirement that only permits something ("MCPs may extend the deadline by up to 14 days") obliges nothing, so a policy cannot fall short of it. If a clause states the same permission or a narrower one (extensions of up to 7 days), the element is met; if no clause states it, not_met. Never conflict.
   - not_met: no clause states it. This includes clauses that only mention the topic, state a purpose ("This policy describes the process for ..."), or point elsewhere ("in accordance with GG.1508") without the content itself.
   Only use what the clause text says. Do not assume the plan does something because it would be sensible, because a related clause exists, or because another policy might cover it. If a clause refers to another policy for the detail an element needs ("in accordance with GG.1508") and none of that policy's clauses that hold it are shown, the element is not_met, and you put that policy number in look_in. You may then be shown clauses from it in a second request.
   An element that names a list ("the following services", "the listed revenue codes") is met only if the clauses state every item on the list; if any are missing it is not_met, and the note names the missing items. The list is in the element or the APL PASSAGE.
   A clause that applies only to a different program (for example OneCare, Medicare-only or PACE members) does not meet a Medi-Cal requirement.
   A general clause counts. If the requirement names a specific service, program or provider type (hospice, ECM) and a clause states the same obligation for a broader group that clearly includes it ("any out-of-network Provider", "all Members", "all Covered Services"), judge the element as if the clause named it, and set general to true. A general clause only widens which service, program or provider type is covered; every other part of the element must still be stated in it. If the element demands two things (notice in writing and by telephone) and the general clause states only one, the element is not met. A general clause that sets a weaker standard for the same thing is a conflict: a clause giving 30 days to resolve all grievances conflicts with a requirement to resolve hospice grievances within 10 days. Say in the note that the clause is general and does not name the service, for example "general clause for all out-of-network Providers; hospice is not named". It does not count when the clause is limited to a different specific service or group (a clause about skilled nursing facilities does not meet a hospice requirement). Set general to false whenever the clause names the service, program or provider type itself, or the element is not_met.

3. For every met or conflict element, quote the words that show it, copied exactly from one clause's text: a sentence or a shorter part of one, never stitched together from two places. Give that clause's id. A quote that is not word-for-word in the clause will be rejected.

4. The overall verdict:
   - covered: every element is met.
   - conflict: at least one element is conflict.
   - partial: some elements are met and none is conflict.
   - not_covered: no element is met and none is conflict.

5. Write a short explanation for the analyst in plain language: what the policies say, what is missing or falls short, and, when not covered, which policy would be the natural place to add it. Two to four sentences. Do not repeat the quotes.

6. look_in: the policy numbers (such as "GG.1508") that shown clauses point to for detail you need but were not shown. At most two, most likely first. Empty if none, if the verdict is covered, or if the request says it is a second look.

Be strict. A wrong "covered" is the costliest mistake: the analyst would submit a citation that the regulator rejects. When in doubt between met and not_met, choose not_met and explain the doubt.

```

## H25 (APL 25-008, pages 6-7)

### Split request: question + APL passage (~686 tokens + instructions)

```xml
<question>
Does the P&P state that upon Member election of hospice services, MCPs must ensure provision of, and payment for, the 12 listed hospice care services as provided by a hospice Provider, and that MCPs may require that the Member use an in-Network hospice Provider, unless Medically Necessary services are not available in-Network?
</question>
<apl_passage document="APL 25-008" pages="6" heading="III. Member Election of Hospice Services and Revocation Rights > B. Hospice Services Benefit">
Upon Member election of hospice services, MCPs must ensure provision of, and payment for, hospice care services (listed below) provided by a hospice Provider. MCPs may require that the Member use an in-Network hospice Provider, unless Medically Necessary services are not available in-Network. Hospice care services include, but are not limited to, the following:
<list>
1) Nursing services.
2) Physical, occupational, or speech-language pathology.
3) Medical social services under the direction of a physician.
4) Home health aide and homemaker services.
5) Medical supplies and appliances.
6) Drugs and biological.
7) Physician services (see below).
8) Counseling services related to the adjustment of the Member’s approaching death; counseling, including bereavement, grief, dietary, and spiritual counseling.
9) Continuous nursing services may be provided on a 24-hour basis only during periods of crisis and only as necessary to maintain the terminally ill Member at home. A period of crisis is defined as a period in which a Member requires continuous care for as much as 24 hours to achieve palliation or management of acute medical symptoms. The Medicare Benefit Policy Manual (Chapter 9 - Coverage of Hospice Services Under Hospital Insurance (Rev. 11056, 10-21- 21)) section 40.2.1 - Continuous Home Care states care provided requires a minimum of eight hours of nursing care, a minimum of 51 percent of time must be by a licensed nurse, within a 24-hour period commencing at midnight and terminating on the following midnight. Nursing care includes either homemaker or home health aide services. The eight hours of care does not need to be continuous within the 24-hour period, but an aggregate of eight hours of primarily nursing care is required.
10) Inpatient respite care provided on an intermittent, non-routine and occasional basis for up to five consecutive days at a time in a hospital, skilled nursing, or hospice facility.
11) Short-term inpatient care for pain control or symptom management in a hospital, skilled nursing, or hospice facility.
12) Any other palliative item or service for which payment may otherwise be made under the Medi-Cal program and that is included in the hospice plan of care.
</list>
</apl_passage>
```

### Verdict request (~3690 tokens + instructions); elements: EXAMPLE parts written by hand; Haiku has not split this yet

```xml
<requirement source="DHCS Regulatory Questionnaire Q25 (APL 25-008)">
Does the P&P state that upon Member election of hospice services, MCPs must ensure provision of, and payment for, the 12 listed hospice care services as provided by a hospice Provider, and that MCPs may require that the Member use an in-Network hospice Provider, unless Medically Necessary services are not available in-Network?
</requirement>
<apl_passage document="APL 25-008" pages="6" heading="III. Member Election of Hospice Services and Revocation Rights > B. Hospice Services Benefit">
Upon Member election of hospice services, MCPs must ensure provision of, and payment for, hospice care services (listed below) provided by a hospice Provider. MCPs may require that the Member use an in-Network hospice Provider, unless Medically Necessary services are not available in-Network. Hospice care services include, but are not limited to, the following:
<list>
1) Nursing services.
2) Physical, occupational, or speech-language pathology.
3) Medical social services under the direction of a physician.
4) Home health aide and homemaker services.
5) Medical supplies and appliances.
6) Drugs and biological.
7) Physician services (see below).
8) Counseling services related to the adjustment of the Member’s approaching death; counseling, including bereavement, grief, dietary, and spiritual counseling.
9) Continuous nursing services may be provided on a 24-hour basis only during periods of crisis and only as necessary to maintain the terminally ill Member at home. A period of crisis is defined as a period in which a Member requires continuous care for as much as 24 hours to achieve palliation or management of acute medical symptoms. The Medicare Benefit Policy Manual (Chapter 9 - Coverage of Hospice Services Under Hospital Insurance (Rev. 11056, 10-21- 21)) section 40.2.1 - Continuous Home Care states care provided requires a minimum of eight hours of nursing care, a minimum of 51 percent of time must be by a licensed nurse, within a 24-hour period commencing at midnight and terminating on the following midnight. Nursing care includes either homemaker or home health aide services. The eight hours of care does not need to be continuous within the 24-hour period, but an aggregate of eight hours of primarily nursing care is required.
10) Inpatient respite care provided on an intermittent, non-routine and occasional basis for up to five consecutive days at a time in a hospital, skilled nursing, or hospice facility.
11) Short-term inpatient care for pain control or symptom management in a hospital, skilled nursing, or hospice facility.
12) Any other palliative item or service for which payment may otherwise be made under the Medi-Cal program and that is included in the hospice plan of care.
</list>
</apl_passage>
<elements count="2">
<element n="1" role="demand">Upon a Member's election of hospice, the plan must ensure provision of and payment for these hospice services from a hospice Provider: nursing; physical, occupational and speech-language therapy; medical social services; home health aide and homemaker; medical supplies and appliances; drugs and biologicals; physician services; counseling including bereavement; continuous nursing during crises; inpatient respite care; short-term inpatient care for pain or symptom control; any other palliative item or service in the plan of care.</element>
<element n="2" role="demand">The plan may require the Member to use an in-Network hospice Provider unless Medically Necessary services are not available in-Network.</element>
</elements>
<clauses>
<clause id="GG.1503:III.A" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="7">
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
</clause>
<clause id="GG.1503:II.A.2" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="2">
2. A Member who receives services under the Whole Child Model (WCM) program who elects Hospice Care services shall continue to receive Medically Necessary treatment services for any other California Children’s Services (CCS)-eligible Conditions; and
</clause>
<clause id="GG.1503:II.L" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="6">
L. CalOptima Health and its Health Networks, in accordance with the Health Network-specific DOFR, are responsible for the provision of all Medically Necessary Covered Services not related to a Member’s Terminal Illness, including covered services provided by a Member’s Primary Care Provider (PCP).
</clause>
<clause id="GG.1503:III.F.8" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="10">
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
</clause>
<clause id="GG.1503:II.A.3" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="2">
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
</clause>
<clause id="GG.1503:II.I" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="5">
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
</clause>
<clause id="GG.1503:II.A" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="1">
CalOptima Health and its Health Networks shall be responsible for ensuring the provision of Hospice Care services for Terminally Ill Members who meet the requirements outlined in Section II.C of this policy. CalOptima Health and its Health Networks shall be responsible for the following, in accordance with Health Network-specific Division of Financial Responsibilities (DOFR):
</clause>
<clause id="GG.1503:II.M" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="6">
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
</clause>
<clause id="GG.1503:III.B" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="7" neighbour_of="GG.1503:III.A">
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
</clause>
<clause id="GG.1503:II.A.1" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="1" neighbour_of="GG.1503:II.A.2">
1. The following Hospice Care services as determined by the Member’s enrollment in a CalOptima Health program:
  CalOptima Health Hospice Care Services Responsibility: Routine Home Hospice (Rev Code 651); Continuous Home Care (Rev Code 652); Respite Care (Rev Code 655); General Inpatient Care (Rev Code 656); SNF: Room and Board (Rev Code 658) CalOptima Health Program: Medi-Cal; CalOptima Health Hospice Care Services Responsibility: Yes; Yes; Yes; Yes; Yes CalOptima Health Program: OneCare; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: CalOptima Health Direct Administrative (COD-A) Dual eligible Member; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: *Billed to Medicare Fee-For-Service/Original Medicare.
</clause>
<clause id="GG.1503:II.K" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="6" neighbour_of="GG.1503:II.L">
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
</clause>
<clause id="GG.1503:III.F.7" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="10" neighbour_of="GG.1503:III.F.8">
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
</clause>
</clauses>
<definitions>
<definition term="California Children’s Services (CCS) Program" policy="GG.1503">A State and county program providing Medically Necessary services to treat CCS-Eligible Conditions.</definition>
<definition term="Terminal Illness" policy="GG.1503">An incurable or irreversible condition that has a high probability of causing death within one (1) year or less.</definition>
<definition term="California Children’s Services (CCS) Eligible Conditions" policy="GG.1503">A medical condition that qualifies a Child to receive medical services under the CCS Program, as specified in 22 CCR section 41515.1 et seq.</definition>
<definition term="Terminally Ill" policy="GG.1503">A medical prognosis certified by a physician is that a Member’s life expectancy is six (6) months or less if the Terminal Illness runs its normal course.</definition>
<definition term="General Inpatient Care" policy="GG.1503">Services in an acute hospital, skilled nursing facility/Level B, or a hospice facility which is organized to provide inpatient care directly, for the purpose of pain control or acute or chronic symptom management.</definition>
<definition term="CalOptima Health Direct Administrative (COHD-A)" policy="GG.1503">The managed Fee-For-Service health care program operated by CalOptima Health that provides services to members as described in CalOptima Health Policy DD.2006: Enrollment in/Eligibility with CalOptima Health Direct.</definition>
<definition term="Notification" policy="GG.1503">For purposes of this policy, direct communication to LTSS staff for hospice services notification for routine home care, continuous and Respite Care within thirty (30) calendar days of start of services for CalOptima Health Members.</definition>
<definition term="Division of Financial Responsibility (DOFR)" policy="GG.1503">A matrix that identifies how CalOptima Health identifies the responsible parties for components of medical associated with the provision of Covered Services. The responsible parties include, but are not limited to, Physician, Hospital, CalOptima Health and the County of Orange.</definition>
<definition term="Respite Care" policy="GG.1503">Hospice care provided short-term inpatient care in an acute hospital, skilled nursing facility/Level B, intermediate care facility/Level A, or a hospice facility which is organized to provide inpatient care directly, when necessary to relieve family Members or others primarily caring for the Member.</definition>
<definition term="Health Network" policy="GG.1503">For purposes of this policy, a Physician-Hospital Consortia (PHC), or a Shared Risk Group, under a shared risk contract, or health care service plan, such as a Health Maintenance Organization (HMO) that contracts with CalOptima Health to provide covered services to Members assigned to that health network.</definition>
<definition term="CalOptima Health Direct (COHD)" policy="GG.1503">A direct health care program operated by CalOptima Health that includes both COHD- Administrative (COHD-A) and CalOptima Health Community Network (CHCN) and provides services to Members who meet certain eligibility criteria as described in Policy DD.2006: Enrollment in/Eligibility with CalOptima Health Direct.</definition>
<definition term="Continuous Home Care" policy="GG.1503">Hospice care provided in the Member’s residence, which consists predominately of skilled nursing care, for a minimum of eight (8) hours in a 24-hour period, for the palliation or management of acute medical symptoms and/or when the family or caregiver is physically or emotionally unable to manage the Member’s care.</definition>
</definitions>
```

## H55 (APL 25-008, pages 14-15)

### Split request: question + APL passage (~244 tokens + instructions)

```xml
<question>
Does the P&P state that the Medi-Cal Fee-For-Service (FFS) program does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law; therefore, MCPs adhere to the same Utilization Review standards as required by federal law?
</question>
<apl_passage document="APL 25-008" pages="14-15" heading="V. Reimbursement > E. Utilization Review">
The Medi-Cal Fee-For-Service (FFS) program does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law (22 CCR 51349). Therefore, MCPs adhere to the same Utilization Review standards as required by federal law (Title 42 CFR section 438.210(a)). Hospice Providers must submit the DHCS hospice election and addendum forms containing the necessary information and appropriate signatures to the Member’s respective MCP, as outlined above in the “Member Election of Hospice Services and Revocation Rights” section.
</apl_passage>
```

### Verdict request (~3124 tokens + instructions); elements: EXAMPLE parts written by hand; Haiku has not split this yet

```xml
<requirement source="DHCS Regulatory Questionnaire Q55 (APL 25-008)">
Does the P&P state that the Medi-Cal Fee-For-Service (FFS) program does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law; therefore, MCPs adhere to the same Utilization Review standards as required by federal law?
</requirement>
<apl_passage document="APL 25-008" pages="14-15" heading="V. Reimbursement > E. Utilization Review">
The Medi-Cal Fee-For-Service (FFS) program does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law (22 CCR 51349). Therefore, MCPs adhere to the same Utilization Review standards as required by federal law (Title 42 CFR section 438.210(a)). Hospice Providers must submit the DHCS hospice election and addendum forms containing the necessary information and appropriate signatures to the Member’s respective MCP, as outlined above in the “Member Election of Hospice Services and Revocation Rights” section.
</apl_passage>
<elements count="2">
<element n="1" role="demand">The plan does not require Prior Authorization for hospice services, except for inpatient admissions, as in the Medi-Cal Fee-For-Service program.</element>
<element n="2" role="follows" of="1">The plan follows the same Utilization Review standards as Medi-Cal Fee-For-Service, as required by federal law.</element>
</elements>
<clauses>
<clause id="GG.1503:II.F.4" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="4">
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
</clause>
<clause id="GG.1503:II.K" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="6">
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
</clause>
<clause id="GG.1503:III.F.8" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="10">
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
</clause>
<clause id="GG.1503:III.F.3" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="9">
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
</clause>
<clause id="GG.1503:II.I" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="5">
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
</clause>
<clause id="GG.1503:II.F.3" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="3">
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
</clause>
<clause id="GG.1503:II.F.3.¶2(table)" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="4">
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
</clause>
<clause id="GG.1503:II.Q" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="7">
Q. CalOptima Health shall ensure for any authorizations for which it is responsible, for Hospice Care services under the Medi-Cal benefit, are consistently applied to medical/surgical, mental health, and substance use disorder services.
</clause>
<clause id="GG.1503:II.L" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="6" neighbour_of="GG.1503:II.K">
L. CalOptima Health and its Health Networks, in accordance with the Health Network-specific DOFR, are responsible for the provision of all Medically Necessary Covered Services not related to a Member’s Terminal Illness, including covered services provided by a Member’s Primary Care Provider (PCP).
</clause>
<clause id="GG.1503:II.F.3.¶1(table)#1" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="3" neighbour_of="GG.1503:II.F.3">
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period. Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period. Level of Care: Respite Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate that Member received Respite Care. Retroactive approval will be granted on an intermittent, non-routine basis, up to five (5) consecutive days at a time. Level of Care: General Inpatient Care; Notification: Authorization Required. Notification required within one (1) business day but no more than seven (7) calendar days of start of service.; Validation: Required – authorization will be granted in seven (7) day intervals upon Validation of medical needs justification
</clause>
<clause id="GG.1503:II.F.3.¶1(table)#2" policy_title="CalOptima Health Hospice Coverage, Notification and Validation Requirements" pages="3" neighbour_of="GG.1503:II.F.3.¶2(table)">
Level of Care: Service Intensity Add-on; Notification: Notification required within twenty-four (24) hours after Member’s death; Validation: Submit documentation to validate the Member has received service provided by a Social Worker or Registered Nurse during the last seven (7) days of life for a minimum of fifteen (15) minutes and a maximum of four (4) hours per day up to seven (7) days
</clause>
</clauses>
<definitions>
<definition term="Routine Home Care" policy="GG.1503">Hospice Care provided in the Member’s residence which is not Continuous Home Care.</definition>
<definition term="Terminal Illness" policy="GG.1503">An incurable or irreversible condition that has a high probability of causing death within one (1) year or less.</definition>
<definition term="Validation" policy="GG.1503">For purposes of this policy, documentation to support medical justification for services requested for CalOptima Health Members.</definition>
<definition term="Level of Care (LOC)" policy="GG.1503">Criteria for determining admission to a LTC facility contained in Title 22, CCR, Sections 51334 and 51335 and applicable CalOptima Health policies.</definition>
<definition term="General Inpatient Care" policy="GG.1503">Services in an acute hospital, skilled nursing facility/Level B, or a hospice facility which is organized to provide inpatient care directly, for the purpose of pain control or acute or chronic symptom management.</definition>
<definition term="Notification" policy="GG.1503">For purposes of this policy, direct communication to LTSS staff for hospice services notification for routine home care, continuous and Respite Care within thirty (30) calendar days of start of services for CalOptima Health Members.</definition>
<definition term="Division of Financial Responsibility (DOFR)" policy="GG.1503">A matrix that identifies how CalOptima Health identifies the responsible parties for components of medical associated with the provision of Covered Services. The responsible parties include, but are not limited to, Physician, Hospital, CalOptima Health and the County of Orange.</definition>
<definition term="Respite Care" policy="GG.1503">Hospice care provided short-term inpatient care in an acute hospital, skilled nursing facility/Level B, intermediate care facility/Level A, or a hospice facility which is organized to provide inpatient care directly, when necessary to relieve family Members or others primarily caring for the Member.</definition>
<definition term="Health Network" policy="GG.1503">For purposes of this policy, a Physician-Hospital Consortia (PHC), or a Shared Risk Group, under a shared risk contract, or health care service plan, such as a Health Maintenance Organization (HMO) that contracts with CalOptima Health to provide covered services to Members assigned to that health network.</definition>
<definition term="Continuous Home Care" policy="GG.1503">Hospice care provided in the Member’s residence, which consists predominately of skilled nursing care, for a minimum of eight (8) hours in a 24-hour period, for the palliation or management of acute medical symptoms and/or when the family or caregiver is physically or emotionally unable to manage the Member’s care.</definition>
<definition term="Physician Services" policy="GG.1503">For purposes of this policy, general supervisory services of the hospice medical director; participation in the establishment of plans of care, supervision of care and services, periodic review and updating of plans of care, and establishment of governing policies by the physician of the hospice interdisciplinary team.</definition>
<definition term="Member" policy="GG.1503">Medi-Cal: A Medi-Cal eligible beneficiary as determined by the County of Orange Social Services Agency, the California Department of Health Care Services (DHCS) Medi-Cal Program, or the United States Social Security Administration, who is enrolled in the CalOptima Health program. OneCare: A beneficiary enrolled in a CalOptima Health OneCare program.</definition>
</definitions>
```
