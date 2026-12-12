# Verdict test: review pack (33 items)

## What this is

A test of the step that checks one requirement against CalOptima Health's Medi-Cal Policies & Procedures (P&Ps).
- **H items:** questions from the DHCS Regulatory Questionnaire (hospice, APL 25-008), quoted exactly.
- **A items:** rules from the ECM Policy Guide (January 2026), Section VIII, as written by an earlier extraction run.

For each item, Reed (Sonnet 5.5) was shown the policy clauses that local search found, listed under "Clauses shown". It judged each part (element) of the requirement, and the overall verdict was computed from those element statuses.

Three runs of the same 33 items:
- **original:** the first prompt.
- **general_v1:** added the rule that general clauses count.
- **latest:** tightened that rule. The full verdict rules are at the end of this file.

## What needs checking

The "My label" for each item is a hand label made during development with an AI coding assistant, **not an official answer key**. Both the label and the latest run can be wrong. For each item:
1. Is the expected label right, given the verdict rules and the policy clauses?
2. Is the latest run's verdict right? Are its element statuses right? Is each quote in the clause it cites?
3. Was a clause that should decide the item **not** shown? To look, use:
   - every clause: `C:\Users\user\Downloads\Readily\readily-module-2\data\policies\chunks.jsonl` (fields: id, policy, label, text, page_start, page_end);
   - the source PDFs: `C:\Users\user\Downloads\Readily\Public Policies`;
   - the questionnaire: `C:\Users\user\Downloads\Readily\Regulatory Questionnaire.pdf`;
   - the Guide: `C:\Users\user\Downloads\Readily\ECM Policy Guidelines.pdf`.

**Verdicts:**
- **covered:** every element met.
- **conflict:** at least one element where a clause sets a weaker standard.
- **partial:** some elements met, none in conflict.
- **not_covered:** no element met.

The questionnaire answer is Yes only for covered. Scope is Medi-Cal: clauses limited to OneCare, Medicare or PACE don't count. A general clause (such as "all Covered Services") counts when it clearly includes the named service, and is flagged.

The same data is in `verdict_audit_pack.json`.


---

## H1 (DHCS Regulatory Questionnaire Q1 (APL 25-008))

**Requirement:** Does the P&P state that under existing Contract requirements and state law, MCPs are required to provide hospice services upon Member election to start and receive such care services? Hospice coverage is provided in benefit periods: Two 90-day periods, beginning on the date of hospice election; followed by unlimited 60-day periods. A benefit period starts the day the Member receives hospice care and ends when the 90-day or 60-day period ends.

**My label:** partial (also acceptable: covered)

**My reasoning:** GG.1503 II.D has the 90/90/60-day periods and III.A the duty to provide; nothing says a benefit period starts the day care is received.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1503 II.D sets out the two 90-day and unlimited 60-day periods. The shown clauses do not say that CalOptima Health must provide hospice upon Member election, nor when a benefit period starts and ends. GG.1503 section II (Hospice Coverage) would be the natural place to add both statements.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCPs are required to provide hospice services upon Member election to start and receive such care services (under Contract requirements and state law) | not_met |  |  |  | No shown clause states that CalOptima Health must provide hospice services upon Member election; clauses cover election periods, eligibility, notification and payment but not the obligation to provide the services. |
| 2 | Hospice coverage is provided in benefit periods: two 90-day periods followed by unlimited 60-day periods | met |  | GG.1503:II.D | A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. | Same two 90-day then unlimited 60-day structure, stated as election periods. |
| 3 | A benefit period starts the day the Member receives hospice care (beginning on the date of hospice election) and ends when the 90-day or 60-day period ends | not_met |  |  |  | No shown clause states when a benefit period starts (date of election or first day of hospice care) or that it ends when the 90/60-day period ends. |

**Clauses shown (12):**

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:II.F.3.¶2(table): CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶2(table)
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
```

#### GG.1503:II.J: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.J
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
J. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay two (2) different Routine Home Care rates for Medi-Cal primary Members, based upon the following:
  1. Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and
  2. Routine Home Care low rate: defined as day sixty-one (61) and beyond.
  3. For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient and count toward the Member days for the receiving hospice in the determination of whether the receiving Hospice Provider may be considered at the high or low Routine Home Care rate, upon hospice election.
  4. For a Member who has been discharged from Hospice Care for more than sixty (60) calendar days, a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election.
```

#### GG.1503:III.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.2
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
2. Notification/Validation requests submitted after thirty (30) calendar days after start of services, or the one hundred twenty (120) calendar days requirement shall not be approved for those services rendered before the submission of a completed Notification/Validation request.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:II.E: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.E
pages 2-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.D

```
E. Four (4) levels of Hospice Care:
  1. Routine Home Care;
  2. Continuous Home Care;
  3. Respite Care; and
  4. General Inpatient Care.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.7

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.C

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1503:II.F.3.¶1(table)#2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.3.¶2(table)

```
Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period.
```


---

## H3 (DHCS Regulatory Questionnaire Q3 (APL 25-008))

**Requirement:** Does the P&P state that to avoid problems caused by late referrals, MCP P&Ps should clarify and detail how Members may access hospice care services in a timely manner, preferably within 24 hours of the request from in-Network hospice Providers?

**My label:** covered

**My reasoning:** GG.1503 II.F.3: access within 24 hours of notification.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1503 states that Medi-Cal primary Members may access Hospice Care within 24 hours of Notification of the hospice request and that no prior authorization is needed for Routine Home Care, Continuous Home Care and Respite Care. This matches the preferred 24-hour access standard. Doubt remains because the clause does not say it applies to in-Network hospice Providers, and it runs the 24 hours from Notification rather than from the request itself.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | P&P clarifies and details how Members may access hospice care services in a timely manner, preferably within 24 hours of the request, from in-Network hospice Providers | met |  | GG.1503:II.F.3 | Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. | The clause sets a 24-hour access timeframe for Medi-Cal Members and removes prior authorization for the main levels of care, though it does not say 'in-Network' and measures from Notification of the request. |

**Clauses shown (12):**

#### GG.1503:II.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
```

#### GG.1503:II.F.3.¶1(table)#2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period.
```

#### GG.1503:II.F.3.¶2(table): CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶2(table)
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
```

#### GG.1503:II.F.3.¶1(table)#1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period.
```

#### GG.1503:II.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### GG.1503:III.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.3
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.3

```
2. For OneCare, and Medi-Cal primary Members, the Hospice Provider shall notify and coordinate with CalOptima Health or the Member’s assigned Health Network for covered healthcare services that are unrelated to the Terminal Illness.
```

#### GG.1503:II.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.5
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.4

```
5. Notification for Routine Home Care during the last seven (7) days of life – Service Intensity Add-On (SIA)
  a. If a Medi-Cal primary Member was determined to be in the last seven (7) days of life, the Hospice Provider shall notify CalOptima Health within twenty-four (24) hours of Member’s expiration and request SIA when the following criteria are met:
    i. The day was a Routine Home Care Level of Care day;
    ii. The days occurred during the last seven (7) days of life and the Member expired;
    iii. The service was provided in-person by a Social Worker or a Registered Nurse; and
    iv. The SIA number of hours (in fifteen (15) minute increments) of service provided by a Registered Nurse or Social Worker during the last seven (7) days of life met a minimum of fifteen (15) minutes and a maximum of four (4) hours per day, up to seven (7) days, not to exceed a combined maximum of 112 units.
```

#### GG.1503:III.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.2
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.1

```
2. Notification/Validation requests submitted after thirty (30) calendar days after start of services, or the one hundred twenty (120) calendar days requirement shall not be approved for those services rendered before the submission of a completed Notification/Validation request.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.7

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```


---

## H5 (DHCS Regulatory Questionnaire Q5 (APL 25-008))

**Requirement:** Does the P&P state Members who elect hospice care are entitled to curative treatment for conditions unrelated to their terminal illness?

**My label:** covered (also acceptable: partial)

**My reasoning:** GG.1503 II.L: plan covers all Medically Necessary services not related to the Terminal Illness (same meaning as curative care for unrelated conditions).

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1503 III.F.8 recognizes that Members receiving hospice care get Medically Necessary Covered Services for conditions unrelated to the terminal illness, applying the same prior authorizations as for non-hospice Members. It does not expressly say 'curative treatment' or state the entitlement outright, so the analyst should confirm this wording is sufficient. The only explicit statement (II.N) is limited to Medicare coverage and does not apply to Medi-Cal.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Members who elect hospice care are entitled to curative treatment for conditions unrelated to their terminal illness | met | yes | GG.1503:III.F.8 | Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services. | The clause confirms Medi-Cal Members in hospice receive Medically Necessary Covered Services for unrelated conditions, which is broader than curative treatment and does not use the word 'curative' or state an explicit entitlement, so this is a general clause that implies rather than states the entitlement. |

**Clauses shown (12):**

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1550:II.G: Palliative Care Services, POLICY II.G
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by search

```
G. A Member may receive Palliative Care concurrently with Curative Care and may elect to transition to Hospice Care if the Member meets the hospice eligibility criteria. A Member who is twenty-one (21) years of age or older may not be concurrently enrolled Palliative Care and Hospice Care. A Member under age of twenty-one (21) may be eligible for Palliative Care and Hospice Care services concurrently with Curative Care.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1550:II.I: Palliative Care Services, POLICY II.I
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health or a Health Network shall be responsible for providing Hospice Care services for terminally ill Members in accordance with CalOptima Health Policy GG.1503: CalOptima Health Hospice Coverage, Notification and Validation Requirements.
```

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:II.N: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.N
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
N. The Member may still receive medical services not related to the Terminal Illness through Medicare Part A and B or a Medicare health plan.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:II.A.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.3
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.B

```
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
```

#### GG.1550:II.F: Palliative Care Services, POLICY II.F
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1550:II.G

```
F. CalOptima Health or a Health Network shall periodically assess for changes in the Member’s condition or Palliative Care needs. CalOptima Health or a Health Network may discontinue Palliative Care that is no longer Medically Necessary or reasonable.
```

#### GG.1550:II.H: Palliative Care Services, POLICY II.H
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1550:II.G

```
H. CalOptima Health or a Health Network shall provide Medically Necessary Palliative Care services to Members who satisfy the pediatric Palliative Care eligibility criteria set forth in Section III.B. of this policy consistent with the provision of Early and Periodic Screening, Diagnosis, and Treatment (EPSDT) services.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.A

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```


---

## H6 (DHCS Regulatory Questionnaire Q6 (APL 25-008))

**Requirement:** Does the P&P state that for out-of-Network hospice Providers, the MCP should seek an agreement, such as a single case agreement or a letter of agreement, to cover hospice care services, and that agreements with the out-of-Network hospice Provider require the Provider to submit necessary documentation for the MCP to ensure that hospice services are provided in accordance with coverage policy, including Medical Necessity?

**My label:** partial

**My reasoning:** Agreement with out-of-network providers: GG.1508 III.G.5 (LOA), EE.1141 II.E (single case agreement). Nothing requires the agreement to make the provider submit documentation of Medical Necessity.

**Latest run:** partial | vs my label: exact | earlier runs: original not_covered, general_v1 partial

**Latest explanation:** EE.1141 requires CalOptima Health to execute a single case agreement LOA with out-of-network Providers in defined circumstances, which covers hospice by general wording. None of the clauses shown requires out-of-network hospice agreements to oblige the Provider to submit documentation showing services follow coverage policy and Medical Necessity. The natural place to add this is GG.1503 (hospice coverage, notification and validation) or the EE.1141 LOA provisions.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | For out-of-Network hospice Providers, the MCP should seek an agreement (single case agreement or letter of agreement) to cover hospice care services | met | yes | EE.1141:II.E | CalOptima Health shall execute a Single Case Agreement LOA with an out-of-network Provider where Medically Necessary, Covered Services to a Member are required as follows: | General clause for all out-of-network Providers (hospice not named); it requires a single case agreement LOA when care is not available through contracted Providers or for continuity of care, which is at least as strong as 'seek an agreement'. |
| 2 | Agreements with the out-of-Network hospice Provider require the Provider to submit necessary documentation so the MCP can ensure hospice services are provided in accordance with coverage policy, including Medical Necessity | not_met |  |  |  | No clause states that the agreement requires the out-of-network hospice Provider to submit documentation to verify coverage policy or Medical Necessity; GG.1503 clauses shown cover notification for special physician services only and do not tie it to such agreements. |

**Clauses shown (12):**

#### GG.1325:III.G: Continuity of Care for Members Transitioning into CalOptima Health Services, PROCEDURE III.G
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1325_CEO20250306_v20250301.pdf · revised 2025-03-01 · applies to Medi-Cal · found by search

```
G. If the PCP, Specialty Care Provider or other Provider specified in this Policy is an Out-of-Network Provider, CalOptima Health or the Health Network shall make a good faith effort to enter into a contract, letter of agreement (LOA), or single-case agreement, to establish a Continuity of Care relationship for the Member. Upon the execution of a Continuity of Care agreement, CalOptima Health or a Health Network shall establish a Member care plan with the Existing Out-of-Network Provider.
```

#### GG.1503:II.M: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.M
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
```

#### GG.1503:II.L: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.L
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
L. CalOptima Health and its Health Networks, in accordance with the Health Network-specific DOFR, are responsible for the provision of all Medically Necessary Covered Services not related to a Member’s Terminal Illness, including covered services provided by a Member’s Primary Care Provider (PCP).
```

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### EE.1141:III.C.1: CalOptima Health Provider Contracts, PROCEDURE III.C.1
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1141_20250221.pdf · revised 2025-02-01 · applies to Medi-Cal, OneCare, PACE · found by search

```
1. CalOptima Health shall arrange for Medically Necessary, Covered Services to a Member through an out-of-network Provider when CalOptima Health is unable to provide services in the contracted Network, in accordance with CalOptima Health Policy GG.1508: Authorization and Processing of Referrals, or when it is necessary for purposes of Continuity of Care, in accordance with APL 23-022: Continuity of Care for Medi-Cal Beneficiaries who Newly Enroll in Medi-Cal Managed Care from Medi-Cal Fee-For-Service, and for Medi-Cal Members who Transition into a New Medi-Cal Managed Health Plan on or After January 1, 2023 and Health and Safety Code, Section 1373.96.
```

#### EE.1141:II.E: CalOptima Health Provider Contracts, POLICY II.E
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1141_20250221.pdf · revised 2025-02-01 · applies to Medi-Cal, OneCare, PACE · found by search

```
E. CalOptima Health shall execute a Single Case Agreement LOA with an out-of-network Provider where Medically Necessary, Covered Services to a Member are required as follows:
  1. In order to access care not available through contracted Providers and where the Providers of the necessary services do not accept CalOptima Health’s Non-Contracted Provider rates;
  2. In order to meet network adequacy requirements in accordance with CalOptima Health policies effective at the time;
  3. For Continuity of Care needs where the Provider will accept CalOptima Health’s Board-approved contract rates, but does not wish to be a directly contracted CalOptima Health Provider; or
  4. For Continuity of Care needs when the Provider will not accept CalOptima Health’s Non- Contracted Provider rates, but transitioning the care to a contracted Provider:
    a. Would require the Member to receive services from multiple Providers/facilities in an uncoordinated manner which would significantly impact the Member’s condition; or
    b. Could endanger life, cause suffering or pain, cause physical deformity or malfunction, or significantly disrupt the current course of treatment; or
    c. Would require Member to undertake a substantial change in recommended treatment for Medically Necessary, Covered Services.
```

#### GG.1503:II.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
2. For OneCare, and Medi-Cal primary Members, the Hospice Provider shall notify and coordinate with CalOptima Health or the Member’s assigned Health Network for covered healthcare services that are unrelated to the Terminal Illness.
```

#### GG.1550:II.I: Palliative Care Services, POLICY II.I
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health or a Health Network shall be responsible for providing Hospice Care services for terminally ill Members in accordance with CalOptima Health Policy GG.1503: CalOptima Health Hospice Coverage, Notification and Validation Requirements.
```

#### GG.1503:II.N: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.N
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.M

```
N. The Member may still receive medical services not related to the Terminal Illness through Medicare Part A and B or a Medicare health plan.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.L

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:II.H: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.H
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.I

```
H. A Member who moves his or her legal residence outside of Orange County must disenroll from CalOptima Health. Hospice Providers shall provide transferring Members with a transfer summary which shall be signed by the physician. Upon enrollment in the new county, a “change in designated hospice” must be initiated. This may be done only once per election period.
```

#### EE.1141:III.C.2: CalOptima Health Provider Contracts, PROCEDURE III.C.2
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1141_20250221.pdf · revised 2025-02-01 · applies to Medi-Cal, OneCare, PACE · found by neighbour via EE.1141:III.C.1

```
2. Upon receipt of a completed LOA Request Form from CalOptima Health’s Utilization Management, Long Term Services and Support (LTSS), Behavioral Health, or PACE departments, approved by the Medical Director, or assigned Designee, CalOptima Health Contracting shall generate an LOA for:
  a. Medi-Cal: Out-of-network hospitals, physicians, ancillary, or other entities, as necessary, that do not accept CalOptima Health’s Non-Contracted Provider rates as specified in CalOptima Health Policy FF.1003: Payment for Covered Services Rendered to a Member for which CalOptima Health is Financially Responsible.
    i. If CalOptima Health has a DHCS-approved Alternative Access Standard for a Core Specialist(s), the LOA shall be offered to the Core Specialist(s) at no less than the Medi-Cal FFS rate, be agreed upon by CalOptima Health and the Provider, and must be made within the most recent year.
  b. Medicare: Out-of-network OneCare, and PACE Providers that do not accept CalOptima Health’s Non-Contracted Provider rates for these Medicare programs.
  c. LTC: All Medi-Cal out-of-network long-term care facilities.
  d. Whole Child Model (WCM): In accordance with DHCS APL 24-015: California Children’s Service Whole Child Model Program, Inter-County Transfer CalOptima Health may need to enter into a one-time payment agreement with the Providers in the receiving county.
```


---

## H10 (DHCS Regulatory Questionnaire Q10 (APL 25-008))

**Requirement:** Does the P&P state that requirements for the initiation of outpatient hospice services include a certification by the attending physician and/or the hospice medical director that a Member has a terminal illness with a life expectancy of six months or less, and the Member's election of hospice services in lieu of curative care for the terminal illness?

**My label:** covered

**My reasoning:** GG.1503 II.C: physician certifies terminal illness with 6-month life expectancy; Member signs election instead of curative treatment.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1503 section II.C sets Medi-Cal hospice eligibility requirements. They include physician certification of a terminal illness with a life expectancy of six months or less, and the Member's signed election of hospice instead of other treatments for the terminal illness. Both elements are stated.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Hospice initiation requires certification by the attending physician and/or hospice medical director that the Member has a terminal illness with life expectancy of six months or less | met |  | GG.1503:II.C | A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course); | Medi-Cal hospice eligibility requires physician certification of terminal illness with a life expectancy of six months or less. |
| 2 | Hospice initiation requires the Member's election of hospice services in lieu of curative care for the terminal illness | met |  | GG.1503:II.C | The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions. | Medi-Cal eligibility requires a signed election of hospice instead of other covered treatments for the terminal illness, which matches election in lieu of curative care. |

**Clauses shown (12):**

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:III.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.5
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
5. Attestation requirements:
  a. Face-to-face encounter with Member is required to determine eligibility and must be performed by hospice physician or hospice nurse practitioner employed by the Hospice Provider;
  b. Physician signature and date must be separate and a distinct section of, or an addendum to, the recertification form and must be clearly titled.
  c. Attestation performed by a nurse practitioner:
    i. Must state clinical findings of visit was provided to the certifying physician; and
    ii. Determine life expectancy of six (6) months or less, should the illness run its normal course.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1550:II.G: Palliative Care Services, POLICY II.G
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by search

```
G. A Member may receive Palliative Care concurrently with Curative Care and may elect to transition to Hospice Care if the Member meets the hospice eligibility criteria. A Member who is twenty-one (21) years of age or older may not be concurrently enrolled Palliative Care and Hospice Care. A Member under age of twenty-one (21) may be eligible for Palliative Care and Hospice Care services concurrently with Curative Care.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```

#### GG.1503:II.A.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.3
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.B

```
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
```

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.C

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:III.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.4
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.5

```
4. The Hospice Provider shall submit Notification of continued service to CalOptima Health, or its Health Network using the Hospice Notification/Validation Form (HNVF) prior to the expiration of the current election period and shall include:
  a. Recertification of Terminal Illness: For the third benefit period re-certification, and every re-certification thereafter, there must be a face-to-face encounter between the Member and the certifying provider no more than thirty (30) days prior to the certification date, to gather clinical findings to determine continued eligibility for hospice care.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.6

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```


---

## H11 (DHCS Regulatory Questionnaire Q11 (APL 25-008))

**Requirement:** Does the P&P state that election of hospice care occurs when the Member or Authorized Representative voluntarily files an election statement with the hospice Provider, and that the hospice Provider is responsible for the coordination of hospice services and must submit the appropriate Department of Health Care Services' (DHCS) election form (Medi-Cal Hospice Program Election Notice) to the Member's respective MCP within five calendar days of certification and election of hospice care?

**My label:** conflict (also acceptable: partial)

**My reasoning:** Election filed with hospice: III.A.2. Notification deadline is 30 calendar days in GG.1503 III.F.1 vs 5 calendar days required: looser standard.

**Latest run:** conflict | vs my label: exact | earlier runs: original conflict, general_v1 conflict

**Latest explanation:** The policy allows hospice providers up to 30 calendar days after start of services to notify CalOptima Health, which conflicts with the five-calendar-day requirement for submitting the DHCS Medi-Cal Hospice Program Election Notice. It also does not state that election occurs on filing of the election statement with the hospice, nor that the hospice coordinates services. GG.1503 section III.F is the natural place to correct the deadline and add the missing language.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Election of hospice care occurs when the Member or Authorized Representative voluntarily files an election statement with the hospice Provider | not_met |  |  |  | Clauses say the Member signs a statement choosing hospice (II.C.4) and file a revocation statement (II.D), but none states that election occurs when the statement is filed with the hospice Provider. |
| 2 | The hospice Provider is responsible for coordination of hospice services | not_met |  |  |  | III.B makes the Hospice Provider responsible for services related to the Terminal Illness, but does not state responsibility for coordinating hospice services. |
| 3 | The hospice Provider must submit the DHCS Medi-Cal Hospice Program Election Notice to the Member's MCP within five calendar days of certification and election | conflict |  | GG.1503:III.F.1 | A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. | Sets a 30-day notification deadline after start of services, weaker than the required 5 calendar days from certification and election, and does not name the DHCS election form. |

**Clauses shown (12):**

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:III.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.D
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. For Medi-Cal primary Members, CalOptima Health may approve General Inpatient Care on a short-term basis for pain control or management of acute and severe problems. A Hospice Provider must submit the following documents:
  1. CalOptima Health Hospice Notification/Validation Form (HNVF);
  2. Physician orders for General Inpatient Care signed by the Member’s attending hospice physician;
  3. Member’s Hospice Election Form;
  4. Initial written Plan of Care;
  5. Certification of Terminal Illness by a physician;
  6. Clinical documentation that indicates Medical Necessity for General Inpatient Care; and
  7. Medication Administration Records or Flow Charts that document services medically required for the General Inpatient Care.
```

#### GG.1503:II.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
```

#### GG.1503:III.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.4
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. The Hospice Provider shall submit Notification of continued service to CalOptima Health, or its Health Network using the Hospice Notification/Validation Form (HNVF) prior to the expiration of the current election period and shall include:
  a. Recertification of Terminal Illness: For the third benefit period re-certification, and every re-certification thereafter, there must be a face-to-face encounter between the Member and the certifying provider no more than thirty (30) days prior to the certification date, to gather clinical findings to determine continued eligibility for hospice care.
```

#### GG.1503:III.F.9: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.9
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
9. For all CalOptima Health Members in an LTC facility electing Hospice Care services, the Hospice Provider shall submit a completed Hospice Notification/Validation Form (HNVF) and the following documents to CalOptima Health’s LTSS Department:
  a. Initial Plan of Care, including a physician signature and date;
  b. Certification of Terminal Illness, including a physician signature and date; and
  c. Hospice Election Form, including the election date and signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.F.3.¶2(table): CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶2(table)
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.D

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:III.E: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.E
pages 8-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.1

```
E. Medi-Cal primary Members may be admitted for General Inpatient Care for any one (1) or more of the reasons specified below:
  1. Pain control
    a. Required frequent evaluation by a physician/registered nurse;
    b. Need more aggressive treatment to control pain than can be attained in a home setting; or
    c. Frequent adjustment of medications.
  2. Management of symptoms such as:
    a. Sudden acute general deterioration requiring intensive nursing intervention;
    b. Protracted nausea and vomiting;
    c. Respiratory distress which becomes unmanageable, requiring administration of continuous oxygen;
    d. Major pathological fracture;
    e. Open lesions not responsive to home care and in need of frequent skilled care;
    f. Rapid decline or debilitating cachexia inconsistent with home care management; and
    g. Psychological and social problems such as, but not limited to:
      i. Acute anxiety or depression not responding to milieu therapy;
      ii. Collapse of family support resulting from the disease process which requires intensive skilled care in other than the home environment; and
      iii. Psychosis or severe confusion secondary to the underlying organic disease.
```

#### GG.1503:III.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.2
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.1

```
2. Notification/Validation requests submitted after thirty (30) calendar days after start of services, or the one hundred twenty (120) calendar days requirement shall not be approved for those services rendered before the submission of a completed Notification/Validation request.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.A

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```


---

## H14 (DHCS Regulatory Questionnaire Q14 (APL 25-008))

**Requirement:** Does the P&P state that a hospice Provider must obtain written certification of terminal illness for each hospice benefit period? For the initial 90-day benefit period, the hospice Provider must obtain written certification statements from the medical director of the hospice, the physician designee (as defined in 42 CFR 418.3), or the physician member of the hospice interdisciplinary group; as well as the Member's attending physician (generally the Member's Primary Care Physician and/or referring physician), if the Member has an attending physician. For subsequent benefit periods, the certification must be done by the medical director of the hospice, the physician designee, or the physician member of the hospice interdisciplinary group.

**My label:** partial

**My reasoning:** III.A.1 requires certification compliant with 42 CFR 418.22 and III.F.4/5 cover recertification, but who must certify each period is not stated.

**Latest run:** not_covered | vs my label: WRONG | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1503 requires a hospice physician and attending physician to certify terminal illness and refers to 42 CFR 418.22 certification. It does not state that the Hospice Provider must obtain written certification for each benefit period, nor identify the required certifying physicians for the initial and subsequent periods. The natural place to add this is GG.1503, section III.A or III.F.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Hospice Provider must obtain written certification of terminal illness for each hospice benefit period | not_met |  |  |  | Clauses require the physician to have executed a certification for coverage and recertification notice, but none states the Hospice Provider must obtain written certification for each benefit period. |
| 2 | Initial 90-day period: written certification from the hospice medical director, physician designee, or physician member of the interdisciplinary group, plus the attending physician if the Member has one | not_met |  |  |  | GG.1503:II.C.2 says only 'a hospice physician (and attending physician, if any)' certifies; it does not name the medical director, physician designee (42 CFR 418.3) or IDG physician member, nor tie this to the initial 90-day period or written statements, so it is too vague to count as met. |
| 3 | Subsequent benefit periods: certification by the medical director, physician designee, or physician member of the hospice interdisciplinary group | not_met |  |  |  | The recertification clauses address face-to-face encounters and attestation but do not state who may certify subsequent periods in the required terms. |

**Clauses shown (12):**

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:III.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.5
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
5. Attestation requirements:
  a. Face-to-face encounter with Member is required to determine eligibility and must be performed by hospice physician or hospice nurse practitioner employed by the Hospice Provider;
  b. Physician signature and date must be separate and a distinct section of, or an addendum to, the recertification form and must be clearly titled.
  c. Attestation performed by a nurse practitioner:
    i. Must state clinical findings of visit was provided to the certifying physician; and
    ii. Determine life expectancy of six (6) months or less, should the illness run its normal course.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.G: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.G
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
G. Member requests to change a Hospice Provider, the current Hospice Provider shall provide a transferring Member with a transfer summary signed by the Member’s hospice physician. The transfer summary shall include, but not be limited to the following information:
  1. Member’s diagnosis;
  2. Pain treatment, and management;
  3. Medications;
  4. Medical treatments;
  5. Dietary requirement;
  6. Known allergies;
  7. Treatment plan; and
  8. Previous hospice benefit period information.
```

#### GG.1503:II.A.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.3
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.B

```
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.6

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### GG.1503:III.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.4
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.5

```
4. The Hospice Provider shall submit Notification of continued service to CalOptima Health, or its Health Network using the Hospice Notification/Validation Form (HNVF) prior to the expiration of the current election period and shall include:
  a. Recertification of Terminal Illness: For the third benefit period re-certification, and every re-certification thereafter, there must be a face-to-face encounter between the Member and the certifying provider no more than thirty (30) days prior to the certification date, to gather clinical findings to determine continued eligibility for hospice care.
```

#### GG.1503:II.E: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.E
pages 2-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.D

```
E. Four (4) levels of Hospice Care:
  1. Routine Home Care;
  2. Continuous Home Care;
  3. Respite Care; and
  4. General Inpatient Care.
```


---

## H20 (DHCS Regulatory Questionnaire Q20 (APL 25-008))

**Requirement:** Does the P&P state an MCP may require documentation of medical justification for continuous home care and/or respite home care following the provision of general inpatient and continuous care, and that if the documentation does not support the continuous home care or respite home care levels of care, or if the documentation included is inadequate, reimbursement may be reduced to the rate for routine home care? Also, the hospice Provider may submit an appeal for reconsideration of payment by including additional documentation of the medical necessity for the increased level of care?

**My label:** partial (also acceptable: covered)

**My reasoning:** GG.1503 III.F.3: inadequate justification for Continuous Home Care or GIP -> lower Level of Care, with appeal rights. Respite care not mentioned.

**Latest run:** conflict | vs my label: WRONG | earlier runs: original conflict, general_v1 conflict | second look in: GG.1510

**Latest explanation:** GG.1503 lets the Medical Director lower the level of care when justification is missing or inadequate for Continuous Home Care or General Inpatient Care, but it omits Respite Care and does not say the reduction is to the routine home care rate or that payment is reduced. The appeal right is stated generally, without the additional-documentation reconsideration of payment. GG.1503 section III.F.3 is the natural place to align the wording with the requirement.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCP may require documentation of medical justification for continuous home care and/or respite home care following provision of general inpatient and continuous care | conflict |  | GG.1503:II.F.3 | CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care. | Respite Care is not mentioned in the justification clause (III.F.3 covers only Continuous Home Care or General Inpatient Care); II.F.3 requires supporting documentation generally but does not tie it to medical justification following general inpatient care, so it is a weaker or different standard. |
| 2 | If documentation does not support or is inadequate for continuous home care or respite home care, reimbursement may be reduced to the routine home care rate | conflict |  | GG.1503:III.F.3 | If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care | Covers Continuous Home Care but not Respite Care, and reduces to an unspecified 'lower Level of Care' rather than the routine home care rate; the General Inpatient Care clause (II.F.4) is about a different level. |
| 3 | Hospice Provider may submit an appeal for reconsideration of payment by including additional documentation of medical necessity for the increased level of care | not_met |  |  |  | Clauses give a right to appeal the Level of Care decision via GG.1510 and others, but none states that the appeal may include additional documentation of medical necessity for the increased level of care or concerns reconsideration of payment. |

**Clauses shown (15):**

#### GG.1503:III.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.3
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:III.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.D
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. For Medi-Cal primary Members, CalOptima Health may approve General Inpatient Care on a short-term basis for pain control or management of acute and severe problems. A Hospice Provider must submit the following documents:
  1. CalOptima Health Hospice Notification/Validation Form (HNVF);
  2. Physician orders for General Inpatient Care signed by the Member’s attending hospice physician;
  3. Member’s Hospice Election Form;
  4. Initial written Plan of Care;
  5. Certification of Terminal Illness by a physician;
  6. Clinical documentation that indicates Medical Necessity for General Inpatient Care; and
  7. Medication Administration Records or Flow Charts that document services medically required for the General Inpatient Care.
```

#### GG.1503:II.F.3.¶1(table)#1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period.
```

#### GG.1503:III.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.C
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. For a Member residing in an LTC facility, reimbursement will follow the Level of Care table below:
  Level of Care: Routine Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Routine Home Care Level of Care: Continuous Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Continuous Home Care Level of Care: Respite Care; Service Location: Skilled nursing facility or acute facility.; Payment: Standard hospice per diem for Respite Care Level of Care: General Inpatient Care; Service Location: Skilled nursing or acute facility.; Payment: Standard hospice per diem for General Inpatient Care
```

#### GG.1503:III.E: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.E
pages 8-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
E. Medi-Cal primary Members may be admitted for General Inpatient Care for any one (1) or more of the reasons specified below:
  1. Pain control
    a. Required frequent evaluation by a physician/registered nurse;
    b. Need more aggressive treatment to control pain than can be attained in a home setting; or
    c. Frequent adjustment of medications.
  2. Management of symptoms such as:
    a. Sudden acute general deterioration requiring intensive nursing intervention;
    b. Protracted nausea and vomiting;
    c. Respiratory distress which becomes unmanageable, requiring administration of continuous oxygen;
    d. Major pathological fracture;
    e. Open lesions not responsive to home care and in need of frequent skilled care;
    f. Rapid decline or debilitating cachexia inconsistent with home care management; and
    g. Psychological and social problems such as, but not limited to:
      i. Acute anxiety or depression not responding to milieu therapy;
      ii. Collapse of family support resulting from the disease process which requires intensive skilled care in other than the home environment; and
      iii. Psychosis or severe confusion secondary to the underlying organic disease.
```

#### GG.1503:II.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
```

#### GG.1503:II.J: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.J
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
J. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay two (2) different Routine Home Care rates for Medi-Cal primary Members, based upon the following:
  1. Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and
  2. Routine Home Care low rate: defined as day sixty-one (61) and beyond.
  3. For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient and count toward the Member days for the receiving hospice in the determination of whether the receiving Hospice Provider may be considered at the high or low Routine Home Care rate, upon hospice election.
  4. For a Member who has been discharged from Hospice Care for more than sixty (60) calendar days, a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election.
```

#### GG.1503:III.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.4
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.3

```
4. The Hospice Provider shall submit Notification of continued service to CalOptima Health, or its Health Network using the Hospice Notification/Validation Form (HNVF) prior to the expiration of the current election period and shall include:
  a. Recertification of Terminal Illness: For the third benefit period re-certification, and every re-certification thereafter, there must be a face-to-face encounter between the Member and the certifying provider no more than thirty (30) days prior to the certification date, to gather clinical findings to determine continued eligibility for hospice care.
```

#### GG.1503:II.F.3.¶2(table): CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶2(table)
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.4

```
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
```

#### GG.1503:II.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.5
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.4

```
5. Notification for Routine Home Care during the last seven (7) days of life – Service Intensity Add-On (SIA)
  a. If a Medi-Cal primary Member was determined to be in the last seven (7) days of life, the Hospice Provider shall notify CalOptima Health within twenty-four (24) hours of Member’s expiration and request SIA when the following criteria are met:
    i. The day was a Routine Home Care Level of Care day;
    ii. The days occurred during the last seven (7) days of life and the Member expired;
    iii. The service was provided in-person by a Social Worker or a Registered Nurse; and
    iv. The SIA number of hours (in fifteen (15) minute increments) of service provided by a Registered Nurse or Social Worker during the last seven (7) days of life met a minimum of fifteen (15) minutes and a maximum of four (4) hours per day, up to seven (7) days, not to exceed a combined maximum of 112 units.
```

#### GG.1503:II.F.3.¶1(table)#2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.3.¶1(table)#1

```
Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period.
```

#### GG.1510:III.C.2.e: Member Appeal Process, PROCEDURE III.C.2.e
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
e. Ensure an appeals nurse specialist in CalOptima Health’s GARS Department investigates the Appeal, including any aspects of clinical care involved, by:
  i. Reviewing the initial decision and all documents related to the determination of Medical Necessity of the service requested, including any additional comments, documents, records, or other information supplied by a Provider, or Member without regard to whether such information was submitted or considered in the initial action;
  ii. Obtaining and reviewing the Health Network’s initial decision and supporting documentation, including relevant Medical Records; and
  iii. Preparing the case file for review by CalOptima Health’s CMO or their Designee.
```

#### GG.1510:III.E.6: Member Appeal Process, PROCEDURE III.E.6
pages 12-12 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
6. CalOptima Health shall submit a report of Appeals related to a Member’s receiving Long Term Care Services, as required by DHCS. CalOptima Health shall not be responsible for reporting Appeals or Resolutions related to a Member’s receiving In-Home Supportive Services (IHSS) or Multipurpose Senior Services Program (MSSP) if the Appeal was reported to the County of Orange or MSSP site.
```

#### GG.1510:III.D.1: Member Appeal Process, PROCEDURE III.D.1
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
1. CalOptima Health Grievance and Appeals Resolution Services staff shall obtain all documentation related to the Appeal, including but not limited to any claims submitted on behalf of the Member, provider information, Member’s referral and authorization history, and clinical history documentation on file, as well as any information provided by the Member, Authorized Representative or Provider.
```


---

## H25 (DHCS Regulatory Questionnaire Q25 (APL 25-008))

**Requirement:** Does the P&P state that upon Member election of hospice services, MCPs must ensure provision of, and payment for, the 12 listed hospice care services as provided by a hospice Provider, and that MCPs may require that the Member use an in-Network hospice Provider, unless Medically Necessary services are not available in-Network?

**My label:** partial

**My reasoning:** GG.1503 III.B lists hospice services; nothing on requiring in-network hospice providers unless unavailable.

**Latest run:** not_covered | vs my label: WRONG | earlier runs: original not_covered, general_v1 partial

**Latest explanation:** GG.1503 makes CalOptima Health and its Health Networks responsible for ensuring hospice care and paying the per diem. It lists some hospice provider services in III.B, but it does not set out the full list of 12 services as an election-triggered obligation, and it says nothing on in-Network hospice requirements or the exception. The natural place to add this is GG.1503, Section II or III.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Upon Member election of hospice, MCP must ensure provision of, and payment for, the 12 listed hospice care services as provided by a hospice Provider | not_met |  |  |  | GG.1503:III.B lists many hospice services and II.I covers per diem payment, but none ties provision and payment to the member's election or lists all 12 services (e.g., physical/occupational/speech therapy, counseling, and medical social services are not all named), so this is not clearly met. |
| 2 | MCPs may require the Member to use an in-Network hospice Provider unless Medically Necessary services are not available in-Network | not_met |  |  |  | No clause addresses requiring in-Network hospice providers or the exception when Medically Necessary services are unavailable in-Network. |

**Clauses shown (12):**

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.A.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.2
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
2. A Member who receives services under the Whole Child Model (WCM) program who elects Hospice Care services shall continue to receive Medically Necessary treatment services for any other California Children’s Services (CCS)-eligible Conditions; and
```

#### GG.1503:II.L: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.L
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
L. CalOptima Health and its Health Networks, in accordance with the Health Network-specific DOFR, are responsible for the provision of all Medically Necessary Covered Services not related to a Member’s Terminal Illness, including covered services provided by a Member’s Primary Care Provider (PCP).
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:II.A.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.3
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
```

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### GG.1503:II.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
CalOptima Health and its Health Networks shall be responsible for ensuring the provision of Hospice Care services for Terminally Ill Members who meet the requirements outlined in Section II.C of this policy. CalOptima Health and its Health Networks shall be responsible for the following, in accordance with Health Network-specific Division of Financial Responsibilities (DOFR):
```

#### GG.1503:II.M: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.M
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.A

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```

#### GG.1503:II.A.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.1
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.A.2

```
1. The following Hospice Care services as determined by the Member’s enrollment in a CalOptima Health program:
  CalOptima Health Hospice Care Services Responsibility: Routine Home Hospice (Rev Code 651); Continuous Home Care (Rev Code 652); Respite Care (Rev Code 655); General Inpatient Care (Rev Code 656); SNF: Room and Board (Rev Code 658) CalOptima Health Program: Medi-Cal; CalOptima Health Hospice Care Services Responsibility: Yes; Yes; Yes; Yes; Yes CalOptima Health Program: OneCare; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: CalOptima Health Direct Administrative (COD-A) Dual eligible Member; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: *Billed to Medicare Fee-For-Service/Original Medicare.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.L

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.8

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```


---

## H27 (DHCS Regulatory Questionnaire Q27 (APL 25-008))

**Requirement:** Does the P&P state a Member's voluntary election may be revoked or modified at any time during a benefit period, and that to revoke the election of hospice care, the Member or Authorized Representative must file a signed statement with the hospice Provider revoking the individual election for the remainder of that benefit period, including the effective date of the revocation? Also, the hospice Provider must submit the MCP Member's signed hospice revocation statement to the Member's respective MCP within five calendar days, and the revocation effective date may not be retroactive?

**My label:** partial

**My reasoning:** GG.1503 II.D: revoke anytime, signed statement for remainder of period. Missing: effective date in the statement, 5-day submission to plan, no retroactive date.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1503:II.D covers revocation or modification at any time and the signed statement filed with the hospice Provider for the rest of the period. The policy does not require the revocation effective date, the five-calendar-day submission to CalOptima Health, or the bar on retroactive revocation. GG.1503 section II.D or III would be the natural place to add these.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | A Member's voluntary election may be revoked or modified at any time during a benefit period | met |  | GG.1503:II.D | At any time during an election period, a Member may elect to revoke or modify Hospice Care. | Same obligation; 'election period' is used for 'benefit period'. |
| 2 | To revoke, the Member or Authorized Representative must file a signed statement with the hospice Provider revoking the election for the remainder of the benefit period | met |  | GG.1503:II.D | A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. | Matches the signed-statement requirement and the remainder-of-period language. |
| 3 | The revocation statement must include the effective date of the revocation | not_met |  |  |  | GG.1503:III.A lists an effective date of election on the form, but no clause requires an effective date of revocation. |
| 4 | The hospice Provider must submit the Member's signed revocation statement to the MCP within five calendar days | not_met |  |  |  | No clause sets a five-calendar-day deadline for submitting the revocation statement; the 30-day timeframe shown applies to election notification. |
| 5 | The revocation effective date may not be retroactive | not_met |  |  |  | No clause prohibits a retroactive revocation effective date. |

**Clauses shown (12):**

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### HH.3015:III.E: Member Authorization for the Use and Disclosure of Protected Health Information, PROCEDURE III.E
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3015_CEO20241119_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare, PACE · found by search

```
E. Revocation of Authorization
  1. A Member may revoke an Authorization at any time by submitting the Revocation of Authorization for Release of Protected Health Information Form to CalOptima Health and requesting that the Authorization be revoked.
  2. The revocation will not apply to those Uses or Disclosures made in reliance on the Authorization prior to CalOptima Health receiving the request to revoke the Authorization.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:II.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.F.3.¶1(table)#1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.D

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:III.F.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.2
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.1

```
2. Notification/Validation requests submitted after thirty (30) calendar days after start of services, or the one hundred twenty (120) calendar days requirement shall not be approved for those services rendered before the submission of a completed Notification/Validation request.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.7

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### HH.3015:III.G: Member Authorization for the Use and Disclosure of Protected Health Information, PROCEDURE III.G
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3015_CEO20241119_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare, PACE · found by neighbour via HH.3015:III.E

```
G. All signed Authorization and revocation notices are retained on file for ten (10) years from the date the documents are received by CalOptima Health.
```


---

## H30 (DHCS Regulatory Questionnaire Q30 (APL 25-008))

**Requirement:** Does the P&P state a Member or Authorized Representative may change the designation of a hospice Provider once in each benefit period from the original hospice Provider with which the election was made, and that this change of the designated hospice Provider is not a revocation of the hospice benefit?

**My label:** partial

**My reasoning:** GG.1503 II.D: a change of provider is not a revocation. Missing: once per benefit period.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1503 II.D states that changing from one designated Hospice Provider to another is not a revocation. No clause says a Member or Authorized Representative may change the designated Provider once per benefit period in general; the 'once per election period' limit in II.H applies only to Members who move out of county. GG.1503 II.D or II.G would be the natural place to add the once-per-benefit-period rule.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | A Member or Authorized Representative may change the designation of a hospice Provider once in each benefit period (election period) | not_met |  |  |  | II.D says a change between Hospice Providers is not a revocation but gives no once-per-period limit; II.H's 'once per election period' covers only members moving out of county, not changes generally. |
| 2 | A change of the designated hospice Provider is not a revocation of the hospice benefit | met |  | GG.1503:II.D | A change from one designated Hospice Provider to another is not considered a revocation of the hospice election. | States the change is not a revocation of the hospice election, which matches the requirement. |

**Clauses shown (12):**

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:II.G: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.G
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
G. Member requests to change a Hospice Provider, the current Hospice Provider shall provide a transferring Member with a transfer summary signed by the Member’s hospice physician. The transfer summary shall include, but not be limited to the following information:
  1. Member’s diagnosis;
  2. Pain treatment, and management;
  3. Medications;
  4. Medical treatments;
  5. Dietary requirement;
  6. Known allergies;
  7. Treatment plan; and
  8. Previous hospice benefit period information.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.H: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.H
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
H. A Member who moves his or her legal residence outside of Orange County must disenroll from CalOptima Health. Hospice Providers shall provide transferring Members with a transfer summary which shall be signed by the physician. Upon enrollment in the new county, a “change in designated hospice” must be initiated. This may be done only once per election period.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.D

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:III.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.5
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.6

```
5. Attestation requirements:
  a. Face-to-face encounter with Member is required to determine eligibility and must be performed by hospice physician or hospice nurse practitioner employed by the Hospice Provider;
  b. Physician signature and date must be separate and a distinct section of, or an addendum to, the recertification form and must be clearly titled.
  c. Attestation performed by a nurse practitioner:
    i. Must state clinical findings of visit was provided to the certifying physician; and
    ii. Determine life expectancy of six (6) months or less, should the illness run its normal course.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.6

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.A

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```


---

## H40 (DHCS Regulatory Questionnaire Q40 (APL 25-008))

**Requirement:** Does the P&P state a hospice day billed at the routine home care level in the first 60 days of a hospice election is paid at the high routine home care rate? That a hospice day billed at the routine home care level on day 61 or later of the hospice election is paid at the low routine home care rate? And for a hospice Member that is discharged and readmitted to hospice services within 60 days of the discharge, the hospice days will continue to follow the Member at the routine home care rates outlined above (i.e. the first 60 days paid at the high routine home care rate and day 61 or later paid at the low routine home care rate)? Also, if the hospice Member is discharged from hospice care for more than 60 days, a new election to hospice will initiate a reset of the Member's 60-day window, paid at the routine home care high rate upon the new admission? Additionally, routine home care days that occur during the last seven days of a hospice election ending with a patient discharged due to death are eligible for a service intensity add-on payment?

**My label:** covered

**My reasoning:** GG.1503 II.J has the high/low rates, readmission and reset rules; II.F.5 covers the SIA for RHC days in the last 7 days of life. (Relabelled after the first test: I had missed II.F.5.)

**Latest run:** partial | vs my label: WRONG | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1503 II.J clearly sets out the high and low Routine Home Care rates, the readmission-within-60-days rule and the reset after more than 60 days. The service intensity add-on is covered only as a notification and validation process (II.F.5 and the table). The policy does not say that those days are eligible for or paid the add-on, so that statement could be added to GG.1503 II.J.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | A hospice day billed at the routine home care level in the first 60 days of a hospice election is paid at the high routine home care rate | met |  | GG.1503:II.J | Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and | Clause sets the high RHC rate for days 1-60 for Medi-Cal primary Members. |
| 2 | A hospice day billed at routine home care level on day 61 or later is paid at the low routine home care rate | met |  | GG.1503:II.J | Routine Home Care low rate: defined as day sixty-one (61) and beyond. | Clause sets the low RHC rate from day 61 onward. |
| 3 | For a Member discharged and readmitted within 60 days, hospice days continue to follow the Member, with the first 60 days at the high rate and day 61 or later at the low rate | met |  | GG.1503:II.J | For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient | Days follow the Member and count toward determining high or low rate, which matches the requirement in substance. |
| 4 | If a Member is discharged for more than 60 days, a new election resets the 60-day window and is paid at the high rate upon new admission | met |  | GG.1503:II.J | a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election. | States the reset and high rate on new election after more than 60 days. |
| 5 | Routine home care days in the last seven days of a hospice election ending in death are eligible for a service intensity add-on payment | not_met |  |  |  | The SIA clauses address notification and request criteria but do not state that such days are eligible for or paid an add-on payment, so eligibility for payment is not clearly stated. |

**Clauses shown (12):**

#### GG.1503:II.J: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.J
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
J. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay two (2) different Routine Home Care rates for Medi-Cal primary Members, based upon the following:
  1. Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and
  2. Routine Home Care low rate: defined as day sixty-one (61) and beyond.
  3. For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient and count toward the Member days for the receiving hospice in the determination of whether the receiving Hospice Provider may be considered at the high or low Routine Home Care rate, upon hospice election.
  4. For a Member who has been discharged from Hospice Care for more than sixty (60) calendar days, a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election.
```

#### GG.1503:II.F.3.¶1(table)#1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period.
```

#### GG.1503:III.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.C
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. For a Member residing in an LTC facility, reimbursement will follow the Level of Care table below:
  Level of Care: Routine Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Routine Home Care Level of Care: Continuous Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Continuous Home Care Level of Care: Respite Care; Service Location: Skilled nursing facility or acute facility.; Payment: Standard hospice per diem for Respite Care Level of Care: General Inpatient Care; Service Location: Skilled nursing or acute facility.; Payment: Standard hospice per diem for General Inpatient Care
```

#### GG.1503:II.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. A Member may elect to receive hospice benefits for two (2) election periods consisting of ninety (90) calendar days each and an unlimited number of subsequent periods of sixty (60) calendar days each. At any time during an election period, a Member may elect to revoke or modify Hospice Care. A Member or Member’s Authorized Representative must file a signed statement with the Hospice Provider revoking the Member election for the remainder of the election period. A change from one designated Hospice Provider to another is not considered a revocation of the hospice election.
```

#### GG.1503:II.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.5
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
5. Notification for Routine Home Care during the last seven (7) days of life – Service Intensity Add-On (SIA)
  a. If a Medi-Cal primary Member was determined to be in the last seven (7) days of life, the Hospice Provider shall notify CalOptima Health within twenty-four (24) hours of Member’s expiration and request SIA when the following criteria are met:
    i. The day was a Routine Home Care Level of Care day;
    ii. The days occurred during the last seven (7) days of life and the Member expired;
    iii. The service was provided in-person by a Social Worker or a Registered Nurse; and
    iv. The SIA number of hours (in fifteen (15) minute increments) of service provided by a Registered Nurse or Social Worker during the last seven (7) days of life met a minimum of fifteen (15) minutes and a maximum of four (4) hours per day, up to seven (7) days, not to exceed a combined maximum of 112 units.
```

#### GG.1503:II.F.3.¶1(table)#2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period.
```

#### GG.1503:III.F.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.1
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. A Hospice Provider shall submit Notification of Hospice election immediately and no later than thirty (30) calendar days after start of services. In cases of Medi-Cal retroactive eligibility, the Notification must be submitted within one hundred twenty (120) calendar days after the State of California’s eligibility determination.
```

#### GG.1503:II.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
```

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.J

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.J

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.C

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```

#### GG.1503:III.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.D
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.C

```
D. For Medi-Cal primary Members, CalOptima Health may approve General Inpatient Care on a short-term basis for pain control or management of acute and severe problems. A Hospice Provider must submit the following documents:
  1. CalOptima Health Hospice Notification/Validation Form (HNVF);
  2. Physician orders for General Inpatient Care signed by the Member’s attending hospice physician;
  3. Member’s Hospice Election Form;
  4. Initial written Plan of Care;
  5. Certification of Terminal Illness by a physician;
  6. Clinical documentation that indicates Medical Necessity for General Inpatient Care; and
  7. Medication Administration Records or Flow Charts that document services medically required for the General Inpatient Care.
```


---

## H47 (DHCS Regulatory Questionnaire Q47 (APL 25-008))

**Requirement:** Does the P&P state that for all Members with both Medicare and Medi-Cal coverage (dual eligibles), MCPs must ensure that Medicare remains the primary payor for the hospice care services, and MCPs must cover cost sharing for contracted services?

**My label:** covered (also acceptable: partial)

**My reasoning:** FF.2003 III.F.3: Medicare is primary payer and the plan pays co-insurance and deductibles; III.F.1 lists hospice as Part A. GG.1503 II.I itself only covers duals in LTC. (Relabelled after the first test: I had only looked in GG.1503.)

**Latest run:** partial | vs my label: ok | earlier runs: original partial, general_v1 conflict | second look in: FF.2003

**Latest explanation:** GG.1503 shows hospice for dual eligible Members is billed to Medicare, so Medicare is treated as the payor for hospice. However, no clause states that CalOptima Health must cover Medicare cost sharing for contracted hospice services for dual eligibles; FF.2003 only covers co-insurance and deductibles for Medicare Part A/B claims generally. Adding an explicit statement to GG.1503 would close the gap. The first element is also not stated with 'primary payor' wording and only for specific programs, so it is a lenient reading.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | For dual eligible Members, Medicare remains the primary payor for hospice care services | met |  | GG.1503:II.A.1 | *Billed to Medicare Fee-For-Service/Original Medicare. | Hospice care services for OneCare and COD-A dual eligible Members are billed to Medicare, and the policy covers hospice specifically, though it does not use the words 'primary payor' and addresses only some dual programs. |
| 2 | MCP must cover cost sharing (Medicare co-insurance/deductibles) for contracted services for dual eligible Members | not_met |  |  |  | FF.2003 clauses on Medicare co-insurance and deductibles are general to Part A/B claims; none states that CalOptima Health covers cost sharing for hospice or contracted services, and Part A hospice is not clearly tied to this duty. |

**Clauses shown (15):**

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### FF.2003:III.F.4: Coordination of Benefits, PROCEDURE III.F.4
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by search

```
4. If a Member who is entitled to Medicare is enrolled in a Medicare risk-sharing HMO plan, a Provider shall submit a claim to the HMO plan, the primary payer. CalOptima Health shall remain the secondary payer.
```

#### FF.2003:III.F.3: Coordination of Benefits, PROCEDURE III.F.3
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by search

```
3. Medicare Part A and Part B
  a. If a Member has Medicare Part A and Part B, a Provider shall submit a claim to Medicare, the primary payer.
  b. CalOptima Health or a Health Network, as a secondary payer, shall pay the amount billed for the Medicare co-insurance or annual deductibles for Medicare Part A, Medicare Part B, or Medicare Part A and Part B coverage.
```

#### GG.1503:II.A.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.1
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. The following Hospice Care services as determined by the Member’s enrollment in a CalOptima Health program:
  CalOptima Health Hospice Care Services Responsibility: Routine Home Hospice (Rev Code 651); Continuous Home Care (Rev Code 652); Respite Care (Rev Code 655); General Inpatient Care (Rev Code 656); SNF: Room and Board (Rev Code 658) CalOptima Health Program: Medi-Cal; CalOptima Health Hospice Care Services Responsibility: Yes; Yes; Yes; Yes; Yes CalOptima Health Program: OneCare; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: CalOptima Health Direct Administrative (COD-A) Dual eligible Member; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: *Billed to Medicare Fee-For-Service/Original Medicare.
```

#### FF.2003:III.F.5: Coordination of Benefits, PROCEDURE III.F.5
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by search

```
5. In no event shall CalOptima Health cost avoid or seek post payment recovery for the reasonable value of services from a Third Party Tort Liability (TPTL) action or make a claim against the estates of deceased Members.
```

#### FF.2003:III.F.1: Coordination of Benefits, PROCEDURE III.F.1
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by search

```
1. Medicare Part A (hospital only)
  a. If a Member has Medicare Part A only, a Provider shall submit a claim to Medicare for payment of the hospital charges and the facility or technical component fees of the ancillary charges.
  b. CalOptima Health or a Health Network shall pay Crossover Claims for the Medicare co- insurance and the annual deductible amounts not payable by Medicare.
  c. CalOptima Health or a Health Network shall pay the Medicare Part B component for inpatient services covered by Medicare.
  d. Medicare Part A Covered Services include, but are not limited to:
    i. Inpatient hospital care;
    ii. Psychiatric hospital care;
    iii. Skilled Nursing Facility (SNF) care;
    iv. Hospice care; and
    v. Respite care.
  e. A Provider shall submit a Medicare RAD with the claim for payment of Medicare Part B services to CalOptima Health or a Health Network for payment consideration.
```

#### GG.1503:II.M: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.M
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:II.J: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.J
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.I

```
J. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay two (2) different Routine Home Care rates for Medi-Cal primary Members, based upon the following:
  1. Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and
  2. Routine Home Care low rate: defined as day sixty-one (61) and beyond.
  3. For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient and count toward the Member days for the receiving hospice in the determination of whether the receiving Hospice Provider may be considered at the high or low Routine Home Care rate, upon hospice election.
  4. For a Member who has been discharged from Hospice Care for more than sixty (60) calendar days, a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election.
```

#### FF.2003:III.F.2.f: Coordination of Benefits, PROCEDURE III.F.2.f
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by neighbour via FF.2003:III.F.3

```
f. A Provider shall submit claims for Medicare Part A services to Medicare Part A carriers, in accordance with the RAD.
```

#### GG.1503:II.A.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.2
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.A.1

```
2. A Member who receives services under the Whole Child Model (WCM) program who elects Hospice Care services shall continue to receive Medically Necessary treatment services for any other California Children’s Services (CCS)-eligible Conditions; and
```

#### FF.2003:III.F.6: Coordination of Benefits, PROCEDURE III.F.6
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by neighbour via FF.2003:III.F.5

```
6. If CalOptima Health does not conduct post payment recovery for a Member with OHC, contractor must demonstrate to DHCS, upon request, that the cost of post payment recovery exceeds the total contract revenues CalOptima Health projects it would receive from such activity.
```

#### FF.2003:III.F.2.b: Coordination of Benefits, PROCEDURE III.F.2.b
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by look_in via FF.2003

```
b. A Provider shall submit a claim for physician services and professional component fees of the hospital ancillary charges (e.g., laboratory, radiology, therapy) to Medicare, the primary payer for all physician services and professional component fees of the hospital ancillary charges.
```

#### FF.2003:III.F.2.c: Coordination of Benefits, PROCEDURE III.F.2.c
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by look_in via FF.2003

```
c. CalOptima Health or a Health Network as the secondary payer, shall pay for the following:
  i. Medicare Part A component less the Medicare payment;
  ii. Medicare co-insurance; and
  iii. Annual deductible amount for Medicare Part B services.
```

#### FF.2003:III.F.2.a: Coordination of Benefits, PROCEDURE III.F.2.a
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.2003_v20240404.pdf · revised 2024-04-01 · applies to Medi-Cal · found by look_in via FF.2003

```
a. If a Member has Medicare Part B only, a Provider shall submit a claim for inpatient hospital and facility charges up to the maximum allowed by CalOptima Health inpatient rates to CalOptima Health or a Health Network the primary payer for inpatient hospital and facility charges.
```


---

## H55 (DHCS Regulatory Questionnaire Q55 (APL 25-008))

**Requirement:** Does the P&P state that the Medi-Cal Fee-For-Service (FFS) program does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law; therefore, MCPs adhere to the same Utilization Review standards as required by federal law?

**My label:** covered (also acceptable: partial)

**My reasoning:** GG.1503 II.F.3: no prior authorization for routine, continuous or respite care; II.F.4: authorization for General Inpatient Care. Matches the FFS standard.

**Latest run:** partial | vs my label: ok | earlier runs: original partial, general_v1 not_covered

**Latest explanation:** GG.1503 states that no prior authorization is required for Routine Home Care, Continuous Home Care and Respite Care, and that General Inpatient Care requires authorization. It does not tie this to the Medi-Cal FFS program or state law, and it does not state that CalOptima Health adheres to the same Utilization Review standards as federal law. The natural place to add this is GG.1503, in the section on authorization and notification.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Medi-Cal FFS does not permit Prior Authorization of hospice services, except for inpatient admissions, as outlined in state law | met |  | GG.1503:II.F.3 | CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. | Clause bars prior authorization for non-inpatient hospice levels and the table requires authorization only for General Inpatient Care, but it does not mention Medi-Cal FFS or state law as the basis. |
| 2 | MCPs therefore adhere to the same Utilization Review standards as required by federal law | not_met |  |  |  | No clause states that CalOptima Health follows the same Utilization Review standards as federal law requires; the clause on consistent application of authorizations refers to parity across service types, not federal UR standards. |

**Clauses shown (11):**

#### GG.1503:II.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.K: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.K
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
K. Special Physician Services for Medi-Cal primary Members
  1. A Hospice Provider shall submit a Notification with medical justification including diagnoses related to the Member’s Terminal Illness. CalOptima Health shall review and make medical determination for requests for Special Physician Services for pain and symptom management based on medical justification. The Special Physician Services shall not be provided by the Member’s Hospice attending physician and requires:
    a. Immediate need; and
    b. The Hospice attending physician does not have the required special skills.
  2. Special Physician Services is limited to one (1) visit-per-day, per Member.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:III.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.3
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### GG.1503:II.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Medi-Cal primary Members may access Hospice Care within twenty-four (24) hours of Notification of Hospice request. CalOptima Health shall not require prior authorization for Hospice Care services under Routine Home Care, Continuous Home Care, and Respite Care levels of Hospice Care. A Hospice Provider shall provide documentation to support these levels of care.
```

#### GG.1503:II.F.3.¶2(table): CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶2(table)
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Level of Care: Special Physician Services; Notification: Notification required within thirty (30) calendar days of start of service; Validation: Submit documentation to validate the Member has received services provided by a physician specializing in services that meets the Member’s specific needs, and the hospice employed physician is unable to meet the Member’s needs, and limited to one (1) visit per day per Member
```

#### GG.1503:II.Q: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.Q
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Q. CalOptima Health shall ensure for any authorizations for which it is responsible, for Hospice Care services under the Medi-Cal benefit, are consistently applied to medical/surgical, mental health, and substance use disorder services.
```

#### GG.1503:II.L: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.L
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.K

```
L. CalOptima Health and its Health Networks, in accordance with the Health Network-specific DOFR, are responsible for the provision of all Medically Necessary Covered Services not related to a Member’s Terminal Illness, including covered services provided by a Member’s Primary Care Provider (PCP).
```

#### GG.1503:II.F.3.¶1(table)#1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.3

```
Level of Care: Routine Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Required for each certification period – two (2) ninety (90) calendar day periods, then unlimited 60 calendar day periods. Certification of Terminal Illness documentation must be presented prior to the expiration of the current certification period.
```

#### GG.1503:II.F.3.¶1(table)#2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.3.¶1(table)#2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.F.3.¶2(table)

```
Level of Care: Continuous Home Care; Notification: Notification Required – within thirty (30) calendar days of start of service.; Validation: Submit documentation to validate the Member has received a minimum of eight (8) hours of direct care within a twenty-four (24)-hour period.
```


---

## H57 (DHCS Regulatory Questionnaire Q57 (APL 25-008))

**Requirement:** Does the P&P state that per Medicare policy (Medicare Benefit Policy Manual (Chapter 9) section 40.1.5), general inpatient care may be required for procedures necessary for pain control or acute or chronic symptom management that cannot appropriately be provided in other settings? And that skilled nursing care may be needed by a Member whose home support has broken down, making it no longer appropriate to furnish needed care in the home setting? Also, general inpatient care under the hospice benefit is not equivalent to a hospital level of care under the Medicare hospital benefit? (P&P may include examples provided in APL)

**My label:** partial

**My reasoning:** GG.1503 III.D/III.E: GIP for pain control and symptom management, including collapse of family support. Missing: GIP is not equivalent to hospital level of care.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1503 section III.E describes the pain control and symptom management reasons for General Inpatient Care, and includes collapse of family support requiring skilled care outside the home. No shown clause says that hospice general inpatient care is not equivalent to a hospital level of care under the Medicare hospital benefit. That statement could be added to GG.1503, near III.E.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | General inpatient care may be required for procedures necessary for pain control or acute or chronic symptom management that cannot appropriately be provided in other settings (per Medicare Benefit Policy Manual Ch. 9 §40.1.5) | met |  | GG.1503:III.E | Need more aggressive treatment to control pain than can be attained in a home setting; or | Clause lists pain control and symptom management as reasons for General Inpatient Care where the home setting is insufficient, though it does not use the exact 'cannot appropriately be provided in other settings' wording or cite the Medicare manual. |
| 2 | Skilled nursing care may be needed by a Member whose home support has broken down, making it no longer appropriate to furnish needed care in the home setting | met |  | GG.1503:III.E | Collapse of family support resulting from the disease process which requires intensive skilled care in other than the home environment; and | Collapse of family support requiring skilled care outside the home matches the broken-down home support scenario. |
| 3 | General inpatient care under the hospice benefit is not equivalent to a hospital level of care under the Medicare hospital benefit | not_met |  |  |  | No clause states that hospice general inpatient care is not equivalent to a hospital level of care under the Medicare hospital benefit. |

**Clauses shown (9):**

#### GG.1503:III.E: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.E
pages 8-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
E. Medi-Cal primary Members may be admitted for General Inpatient Care for any one (1) or more of the reasons specified below:
  1. Pain control
    a. Required frequent evaluation by a physician/registered nurse;
    b. Need more aggressive treatment to control pain than can be attained in a home setting; or
    c. Frequent adjustment of medications.
  2. Management of symptoms such as:
    a. Sudden acute general deterioration requiring intensive nursing intervention;
    b. Protracted nausea and vomiting;
    c. Respiratory distress which becomes unmanageable, requiring administration of continuous oxygen;
    d. Major pathological fracture;
    e. Open lesions not responsive to home care and in need of frequent skilled care;
    f. Rapid decline or debilitating cachexia inconsistent with home care management; and
    g. Psychological and social problems such as, but not limited to:
      i. Acute anxiety or depression not responding to milieu therapy;
      ii. Collapse of family support resulting from the disease process which requires intensive skilled care in other than the home environment; and
      iii. Psychosis or severe confusion secondary to the underlying organic disease.
```

#### GG.1503:III.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.C
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. For a Member residing in an LTC facility, reimbursement will follow the Level of Care table below:
  Level of Care: Routine Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Routine Home Care Level of Care: Continuous Home Care; Service Location: Private home, residential care facility, board and care or nursing facility A or B level.; Payment: Standard hospice per diem for Continuous Home Care Level of Care: Respite Care; Service Location: Skilled nursing facility or acute facility.; Payment: Standard hospice per diem for Respite Care Level of Care: General Inpatient Care; Service Location: Skilled nursing or acute facility.; Payment: Standard hospice per diem for General Inpatient Care
```

#### GG.1503:III.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.D
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. For Medi-Cal primary Members, CalOptima Health may approve General Inpatient Care on a short-term basis for pain control or management of acute and severe problems. A Hospice Provider must submit the following documents:
  1. CalOptima Health Hospice Notification/Validation Form (HNVF);
  2. Physician orders for General Inpatient Care signed by the Member’s attending hospice physician;
  3. Member’s Hospice Election Form;
  4. Initial written Plan of Care;
  5. Certification of Terminal Illness by a physician;
  6. Clinical documentation that indicates Medical Necessity for General Inpatient Care; and
  7. Medication Administration Records or Flow Charts that document services medically required for the General Inpatient Care.
```

#### GG.1503:II.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.F.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. For Medi-Cal primary Members requiring General Inpatient Care, planned or unplanned admissions, a Hospice Provider shall submit an authorization request for hospice services within the next business day or no later than seven (7) calendar days after the start of services. If a hospice provider does not provide adequate clinical documentation or documents do not substantiate the need for General Inpatient Care, the CalOptima Health Medical Director may reduce the Level of Care to Routine Home Care. Following such a decision, the Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process, GG.1814: Appeal Process for Long-Term Care Facility, MA.9003: Standard Pre-Service Appeal., MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.A.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.1
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. The following Hospice Care services as determined by the Member’s enrollment in a CalOptima Health program:
  CalOptima Health Hospice Care Services Responsibility: Routine Home Hospice (Rev Code 651); Continuous Home Care (Rev Code 652); Respite Care (Rev Code 655); General Inpatient Care (Rev Code 656); SNF: Room and Board (Rev Code 658) CalOptima Health Program: Medi-Cal; CalOptima Health Hospice Care Services Responsibility: Yes; Yes; Yes; Yes; Yes CalOptima Health Program: OneCare; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: CalOptima Health Direct Administrative (COD-A) Dual eligible Member; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: *Billed to Medicare Fee-For-Service/Original Medicare.
```

#### GG.1503:III.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.3
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### GG.1550:III.A.2: Palliative Care Services, PROCEDURE III.A.2
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1550_CEO20240523.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by search

```
2. General Eligibility Criteria
  a. The Member is likely to or has started to use the hospital or emergency department to manage his or her advanced disease (unanticipated decompensation and not including elective procedures);
  b. The Member has an advanced illness as outlined in Section III.A.3. of this Policy with appropriate documentation of continued decline in health status, and is not eligible for or declines hospice enrollment;
  c. The Member’s death within a year would not be unexpected based on clinical status;
  d. The Member has either received appropriate patient-desired medical therapy or is a Member for whom patient-desired medical therapy is no longer effective. The Member is not in reversible acute decompensation; and
  e. The Member, and if applicable, the Member’s family/Member-designated support person agrees to:
    i. Attempt, as medically/clinically appropriate, in-home, residential-based, or outpatient disease management/palliative care prior to use of the emergency department, and
    ii. Participate in Advance Care Planning discussions.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.B

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```


---

## H2 (DHCS Regulatory Questionnaire Q2 (APL 25-008))

**Requirement:** Does the P&P state that Members who qualify for and elect to receive hospice care services remain enrolled in an MCP while receiving such services?

**My label:** not_covered

**My reasoning:** Nothing on Members staying enrolled in the plan during hospice.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered | second look in: DD.2006

**Latest explanation:** GG.1503 describes hospice eligibility, financial responsibility, prior authorization and care coordination for conditions unrelated to the terminal illness. None of the clauses states that a Member who elects hospice stays enrolled in the plan while receiving it. The natural place to add this is GG.1503, Section II or III, as an explicit continued-enrollment statement.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Members who qualify for and elect hospice care remain enrolled in an MCP (CalOptima Health) while receiving hospice services | not_met |  |  |  | No clause says a Member electing hospice remains enrolled in the plan; clauses cover hospice responsibility, authorization and care coordination but not continued enrollment. |

**Clauses shown (15):**

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:II.A.2: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.2
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
2. A Member who receives services under the Whole Child Model (WCM) program who elects Hospice Care services shall continue to receive Medically Necessary treatment services for any other California Children’s Services (CCS)-eligible Conditions; and
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.A.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.3
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
3. Room and Board coverage for a Member residing in a Long-Term Care (LTC) facility through the Medi-Cal benefit and receiving Hospice Care services.
```

#### GG.1503:II.C: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.C
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Medi-Cal Hospice Benefit Eligibility Requirements:
  1. Medi-Cal is the Member’s primary inpatient/hospital coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease is to run its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medi-Cal covered treatments for the Terminal Illness and related conditions.
  5. A Member younger than twenty-one (21) years of age, and certified by a physician as having a life expectancy of six (6) months or less, may elect to concurrently receive hospice services and palliative care in addition to curative treatment of the hospice-related diagnosis in accordance with CalOptima Health Policy GG.1550: Palliative Care Services.
```

#### GG.1503:II.M: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.M
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
```

#### GG.1503:II.N: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.N
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
N. The Member may still receive medical services not related to the Terminal Illness through Medicare Part A and B or a Medicare health plan.
```

#### GG.1503:III.F.9: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.9
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
9. For all CalOptima Health Members in an LTC facility electing Hospice Care services, the Hospice Provider shall submit a completed Hospice Notification/Validation Form (HNVF) and the following documents to CalOptima Health’s LTSS Department:
  a. Initial Plan of Care, including a physician signature and date;
  b. Certification of Terminal Illness, including a physician signature and date; and
  c. Hospice Election Form, including the election date and signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.8

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```

#### GG.1503:II.A.1: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.A.1
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.A.2

```
1. The following Hospice Care services as determined by the Member’s enrollment in a CalOptima Health program:
  CalOptima Health Hospice Care Services Responsibility: Routine Home Hospice (Rev Code 651); Continuous Home Care (Rev Code 652); Respite Care (Rev Code 655); General Inpatient Care (Rev Code 656); SNF: Room and Board (Rev Code 658) CalOptima Health Program: Medi-Cal; CalOptima Health Hospice Care Services Responsibility: Yes; Yes; Yes; Yes; Yes CalOptima Health Program: OneCare; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: CalOptima Health Direct Administrative (COD-A) Dual eligible Member; CalOptima Health Hospice Care Services Responsibility: No*; No*; No*; No*; Yes CalOptima Health Program: *Billed to Medicare Fee-For-Service/Original Medicare.
```

#### GG.1503:III.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.B
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.A

```
B. A Hospice Provider shall be responsible for services related to the Member’s Terminal Illness, including, but not limited to, pharmacy, physician, social services, nursing, home health aide services, home maker services, Durable Medical Equipment (DME), supplies, multi-disciplinary hospice services, hospice physician consultation for patients, dietary or nutritional counseling, bereavement, and grief and spiritual counseling.
```

#### GG.1503:II.B: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.A.3

```
B. Medicare Hospice Benefit Eligibility Requirements:
  1. Medicare Part A (Hospital Insurance) coverage;
  2. A hospice physician (and attending physician, if any) certifies the Member’s illness is terminal (life expectancy is six (6) months or less if the disease runs its normal course);
  3. The Member or Authorized Representative understands and accepts care primarily for comfort (palliative) instead of care to cure the illness (curative); and
  4. The Member or Authorized Representative signs a statement choosing Hospice Care instead of other Medicare-covered treatments for the Terminal Illness and related conditions.
```

#### DD.2006:III.J.1: Enrollment In/Eligibility with CalOptima Health Direct, PROCEDURE III.J.1
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\DD\DD.2006_CEO20241216_v20241201.pdf · revised 2024-12-01 · applies to Medi-Cal · found by look_in via DD.2006

```
1. For a member who has both Medicare Parts A and B or Medicare Part B coverage and is enrolled in CalOptima Health Direct pursuant to this Policy, CalOptima Health shall not be required to assign such members who are eligible for services through Medicare to a Medi-Cal Primary Care Provider (PCP) or require them to select a Medi-Cal PCP in accordance with the policy of the Department of Health Care Services (DHCS).
```

#### DD.2006:III.J.2: Enrollment In/Eligibility with CalOptima Health Direct, PROCEDURE III.J.2
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\DD\DD.2006_CEO20241216_v20241201.pdf · revised 2024-12-01 · applies to Medi-Cal · found by look_in via DD.2006

```
2. For a member who has Medicare Part A coverage, but does not have Medicare Part B coverage, and is enrolled in CalOptima Health Direct, pursuant to this Policy, CalOptima Health shall assign such member to a Medi-Cal PCP in accordance with DHCS policy(s).
```

#### DD.2006:III.J.4: Enrollment In/Eligibility with CalOptima Health Direct, PROCEDURE III.J.4
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\DD\DD.2006_CEO20241216_v20241201.pdf · revised 2024-12-01 · applies to Medi-Cal · found by look_in via DD.2006

```
4. For a newly enrolled Member who is also Medicare Part A-only Dual eligible, CalOptima Health shall assign the Member to a PCP in accordance with the methodology described in CalOptima Health Policy DD.2006b: CalOptima Health Community Network Primary Care Provider Selection/Assignment.
```


---

## H9 (DHCS Regulatory Questionnaire Q9 (APL 25-008))

**Requirement:** Does the P&P state that for out-of-Network hospice Providers, MCPs must ensure the hospice Provider has Medicare certification, is licensed by the California Department of Public Health (CDPH), and has a National Provider Identifier prior to payments of claims?

**My label:** not_covered

**My reasoning:** Nothing on Medicare certification, CDPH licence and NPI for out-of-network hospices.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered

**Latest explanation:** The shown GG.1503 clauses cover hospice payment rates, notification, validation, and recertification, but none require checking Medicare certification, CDPH licensure, or an NPI for out-of-Network hospice Providers before paying claims. GG.1503 would be a natural place to add this requirement, or a claims or provider-credentialing policy if one exists.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | For out-of-Network hospice Providers, the plan must ensure the hospice Provider has Medicare certification before claims payment | not_met |  |  |  | No clause requires verifying Medicare certification of out-of-Network hospice Providers before paying claims. |
| 2 | For out-of-Network hospice Providers, the plan must ensure the hospice Provider is licensed by CDPH before claims payment | not_met |  |  |  | No clause mentions CDPH licensure as a condition of payment. |
| 3 | For out-of-Network hospice Providers, the plan must ensure the hospice Provider has a National Provider Identifier before claims payment | not_met |  |  |  | No clause mentions an NPI requirement; the payment clause (II.I) only sets the per diem rate. |

**Clauses shown (12):**

#### GG.1503:II.I: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.I
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
I. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay the standard per diem set by Medi-Cal to all Hospice Providers for Medi-Cal primary Members. For a Member who has Medicare and Medi-Cal residing in an LTC facility, the Hospice Provider shall bill Medicare for the hospice services and bill CalOptima Health for room and board.
```

#### GG.1503:III.F.4: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.4
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
4. The Hospice Provider shall submit Notification of continued service to CalOptima Health, or its Health Network using the Hospice Notification/Validation Form (HNVF) prior to the expiration of the current election period and shall include:
  a. Recertification of Terminal Illness: For the third benefit period re-certification, and every re-certification thereafter, there must be a face-to-face encounter between the Member and the certifying provider no more than thirty (30) days prior to the certification date, to gather clinical findings to determine continued eligibility for hospice care.
```

#### GG.1503:III.F.5: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.5
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
5. Attestation requirements:
  a. Face-to-face encounter with Member is required to determine eligibility and must be performed by hospice physician or hospice nurse practitioner employed by the Hospice Provider;
  b. Physician signature and date must be separate and a distinct section of, or an addendum to, the recertification form and must be clearly titled.
  c. Attestation performed by a nurse practitioner:
    i. Must state clinical findings of visit was provided to the certifying physician; and
    ii. Determine life expectancy of six (6) months or less, should the illness run its normal course.
```

#### GG.1503:III.F.6: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.6
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
6. Timeframe requirements when a Member transfers from one Hospice Provider to another Hospice Provider:
  a. A receiving Hospice Provider may not know if a face-to-face recertification is necessary, as such, the receiving Hospice Provider shall document in the Member’s medical record all efforts to obtain the previous hospice benefit period Certification of Terminal Illness, either from the transferring Hospice Provider or from other sources; and
  b. If the receiving Hospice Provider cannot determine the correct benefit period, the face-to-face recertification clock starts from the time the receiving Hospice Provider completes the intake process. This information must be maintained in the Member’s medical record for auditing purposes.
```

#### GG.1503:III.A: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.A
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
A. CalOptima Health or its Health Networks, in accordance with the Health Network-specific DOFR, shall be responsible for providing Hospice Care to a Medi-Cal primary Member if the following criteria are validated:
  1. The physician has executed a certification of Terminal Illness that complies with Title 42 Code of Federal Regulations (CFR), Section 418.22.
  2. The Notice of Election or Revocation Statement is signed by the Member or Member’s Authorized Representative. The following must be included on the form:
    a. Identification of the Hospice Provider;
    b. The Member’s or the Member’s Authorized Representative’s acknowledgement that he or she has full understanding that the Hospice Care services given as related to the Member’s Terminal Illness will be palliative, rather than curative in nature, unless the Member is a child under twenty-one (21) years of age, and that certain specified Medi-Cal benefits are waived by the election;
    c. The effective date of election; and
    d. The signature of the Member or the Member’s Authorized Representative.
```

#### GG.1503:II.M: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.M
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
M. CalOptima Health or its Health Network, in accordance with the active DOFR, may provide ongoing care coordination to a OneCare, or Medi-Cal primary Member receiving Hospice Care to ensure that services necessary to diagnose, treat, and follow-up on conditions not related to the Terminal Illness continue to be provided, or are initiated, as necessary.
```

#### GG.1503:III.F.8: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.8
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
8. Medically Necessary Covered Services for conditions not related to a Member’s Terminal Illness that are provided to a Member receiving Hospice Care services shall require the same prior authorizations as required for a Member not receiving Hospice Care services.
```

#### GG.1503:III.D: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.D
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
D. For Medi-Cal primary Members, CalOptima Health may approve General Inpatient Care on a short-term basis for pain control or management of acute and severe problems. A Hospice Provider must submit the following documents:
  1. CalOptima Health Hospice Notification/Validation Form (HNVF);
  2. Physician orders for General Inpatient Care signed by the Member’s attending hospice physician;
  3. Member’s Hospice Election Form;
  4. Initial written Plan of Care;
  5. Certification of Terminal Illness by a physician;
  6. Clinical documentation that indicates Medical Necessity for General Inpatient Care; and
  7. Medication Administration Records or Flow Charts that document services medically required for the General Inpatient Care.
```

#### GG.1503:II.H: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.H
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.I

```
H. A Member who moves his or her legal residence outside of Orange County must disenroll from CalOptima Health. Hospice Providers shall provide transferring Members with a transfer summary which shall be signed by the physician. Upon enrollment in the new county, a “change in designated hospice” must be initiated. This may be done only once per election period.
```

#### GG.1503:II.J: CalOptima Health Hospice Coverage, Notification and Validation Requirements, POLICY II.J
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:II.I

```
J. CalOptima Health and its Health Networks, in accordance with the active DOFR, shall pay two (2) different Routine Home Care rates for Medi-Cal primary Members, based upon the following:
  1. Routine Home Care high rate: defined as day one (1) to sixty (60) of an episode; and
  2. Routine Home Care low rate: defined as day sixty-one (61) and beyond.
  3. For a Member who is discharged and readmitted to hospice within sixty (60) calendar days of that discharge, the Member’s hospice days will continue to follow the patient and count toward the Member days for the receiving hospice in the determination of whether the receiving Hospice Provider may be considered at the high or low Routine Home Care rate, upon hospice election.
  4. For a Member who has been discharged from Hospice Care for more than sixty (60) calendar days, a new election to Hospice will initiate a reset of the Member’s sixty (60) calendar day window and it is considered at the Routine Home Care high rate upon the new Hospice election.
```

#### GG.1503:III.F.3: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.3
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.4

```
3. If medical justification is not included or is inadequate for Continuous Home Care or General Inpatient Care, a CalOptima Health Medical Director may modify the request to a lower Level of Care pursuant to CalOptima Health Policy GG.1508: Authorization and Processing of Referrals. A Hospice Provider shall have the right to appeal the Level of Care decision, in accordance with CalOptima Health Policies GG.1510: Appeal Process and MA.9003: Standard Pre-Service Appeal, MA.9004: Expedited Pre-Service Integrated Appeal, and MA.9015: Standard Integrated Appeals.
```

#### GG.1503:III.F.7: CalOptima Health Hospice Coverage, Notification and Validation Requirements, PROCEDURE III.F.7
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1503_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1503:III.F.6

```
7. Timeframe for exceptional circumstance:
  a. Face-to-face encounter is not obtained due to the Member is in the third or later benefit period; or
  b. Emergency weekend admission; or
  c. Centers for Medicare & Medicaid Services (CMS) Data System and/or Provider Electronic Health Record are not available; the Hospice Provider may be unaware that the Member is in the third or later benefit period. In such documented cases, a face-to-face encounter that occurs within two (2) calendar days after admission will be considered timely; or
  d. Member expires within two (2) calendar days of admission without a face-to-face encounter.
```


---

## A1 (ECM Policy Guide, Section VIII (Updated January 2026), item A1)

**Requirement:** Does the P&P state that, when identifying Members for ECM, the MCP considers Members' health care utilization, needs across physical, behavioral, developmental and oral health, health risks and needs due to SDOH, and LTSS needs?

**My label:** covered

**My reasoning:** GG.1354 III.B.1 lists utilization, physical/behavioral/developmental/oral needs incl. SDOH, and LTSS.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1354 section III.B.1 requires CalOptima Health to consider healthcare utilization, physical, behavioral, developmental and oral health needs and risks including SDOH, and LTSS needs when identifying Members for ECM. One caveat: the clause is worded for 'non-transitioning Members', so the analyst should confirm that wording is acceptable to DHCS for the requirement.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | When identifying Members for ECM, the plan considers Members' health care utilization | met |  | GG.1354:III.B.1 | CalOptima Health shall consider the following when identifying non-transitioning Members that may benefit from ECM: | Item a. of the clause lists healthcare utilization as a consideration, though the clause is limited to non-transitioning Members. |
| 2 | Considers needs across physical, behavioral, developmental and oral health, and health risks and needs due to SDOH | met |  | GG.1354:III.B.1 | Physical, behavioral, developmental, and oral health care needs and risks, including those due to Social Drivers of Health (SDOH); and | Item b. states the same factors in the same terms. |
| 3 | Considers LTSS needs | met |  | GG.1354:III.B.1 | Long-Term Services and Supports (LTSS) needs. | Item c. lists LTSS needs as a consideration. |

**Clauses shown (11):**

#### GG.1354:III.B.1: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.1
pages 8-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
1. CalOptima Health shall consider the following when identifying non-transitioning Members that may benefit from ECM:
  a. Healthcare utilization;
  b. Physical, behavioral, developmental, and oral health care needs and risks, including those due to Social Drivers of Health (SDOH); and
  c. Long-Term Services and Supports (LTSS) needs.
```

#### GG.1354:III.B.2: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.2
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. On a monthly basis, CalOptima Health may also use the following stored Member data, as available, to identify Members appropriate for ECM:
  a. Enrollment data;
  b. encounter data;
  c. Utilization/claims data;
  d. Pharmacy data;
  e. Laboratory results data;
  f. Assessment data;
  g. ADT feed data;
  h. Local Health Information Exchange Data;
  i. Health Information Form (HIF)/Member Evaluation Tool (MET);
  j. Utilization data from PCPs, including but not limited to results of the Individual Health Assessment, services, and screenings recommendation by the U.S. Preventive Services Task Force and American Academy of Pediatrics/Bright Futures;
  k. Health Risk Stratification and Assessment survey for Seniors and Persons with Disabilities (SPD);
  l. Clinical information on physical/behavioral health;
  m. Behavioral health/SUD data, as available;
  n. Regional Center data;
  o. Child Welfare data (including foster care, Adoption Assistance Program, and Family Maintenance)
  p. School-based health centers data and school absences data, as available;
  q. School district McKinney-Vento Program eligibility screenings to identify students experiencing homelessness;
  r. Risk stratification information for children in County Organized Health System (COHS) counties with CCS WCM programs;
  s. Information about SDOH, including standardized assessment tools and/or ICD-10 codes;
  t. Results from any Adverse Childhood Experiences (ACEs) screening; and
  u. Other available cross-sector data and information, including housing, social services, foster care, criminal justice history and other information relevant to the ECM POF.
```

#### GG.1354:III.A.1.f: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.f
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
f. Children and Youth with Serious Mental Health and/or have SUD needs and who meet the eligibility criteria for participation in, or obtaining services through one (1) or more of:
  i. SMHS delivered by MHPs; and/or
  ii. The DMC-ODS or the DMC program.
```

#### HH.3023:III.B: Information Sharing, PROCEDURE III.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3023_CEO20241113_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by search

```
B. CalOptima Health shall provide the following information to Enhanced Care Management (ECM) Providers:
  1. Member assignment files, which include listing of Members authorized and assigned to the ECM Provider;
  2. Historical encounters/claims data for assigned Members;
  3. Physical, behavioral and administrative information, and information indicating Member Social Drivers of Health (SDOH) needs;
  4. Reports of performance on quality measures, as requested.
```

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1353:III.A: CalAIM Enhanced Care Management Service Delivery, PROCEDURE III.A
pages 2-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1353_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
A. Enhanced Care Management (ECM) Lead Care Manager (LCM)
  1. An ECM Provider shall assign each Member enrolled in ECM an ECM LCM, with responsibility for interacting directly with the Member and/or family, Authorized Representative, caretakers, and/or other authorized support person(s), as appropriate.
    a. An ECM Provider shall document the ECM LCM in its MMS;
    b. The ECM LCM shall be responsible for engaging with a multi-disciplinary care team to:
      i. Identify gaps in the ECM Member’s care;
      ii. Ensure appropriate input is obtained to effectively coordinate all primary, medical, behavioral, developmental, and oral health needs, Long Term Services and Supports (LTSS), Community Supports offered by CalOptima Health, and other services that address Social Drivers of Health regardless of setting, at a minimum;
      iii. Develop a Person-Centered Plan of Care built around Member goals, needs, and choices including:
        a. Member-centric goals;
        b. Measurable outcomes; and
        c. Interventions to achieve Member goals.
      iv. Ensure the Person-Centered Plan of Care is updated as a Member’s needs change and goals are achieved or altered.
    c. The multi-disciplinary care team may be composed of the ECM Member, authorized support person, ECM LCM, primary care provider, specialty medical providers, Community Supports Providers, and providers of other disciplines, and/or other authorized individuals per the Member’s needs and choice.
```

#### GG.1354:III.A.1.m: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.m
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
m. Birth Equity POF (Adults and Youth)
  i. Pregnant or postpartum (through twelve (12) months period); and
  ii. Meet one (1) or more of the following conditions:
    a. Qualify for eligibility in any other adult or youth ECM POF; and/or
    b. Birth Equity POF effective January 1, 2024, are subject to racial and ethnic disparities as defined by California public health data on maternal morbidity and mortality.
```

#### GG.1324:III.C.1: Seniors and Persons with Disabilities (SPD) Comprehensive Case Management, PROCEDURE III.C.1
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1324_v20230301_CEO20230823_no attachments.pdf · revised 2023-03-01 · applies to Medi-Cal · found by search

```
1. CalOptima Health or a Health Network shall ensure the comprehensive assessment and periodic reassessment of an eligible Member’s health care status, condition-specific issues, support systems and resources, to determine the need for any medical, educational, social, or other services and benefits.
```

#### GG.1354:III.A.1.e: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.e
pages 4-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.A.1.f

```
e. Adults with Serious Mental Health and/or Substance Use Disorder Needs meet the eligibility criteria for participation in or obtaining services through Orange County Specialty Mental Health System (SMHS) and/or the Drug Medi-Cal Organized Delivery System (DMC-ODS) or the Drug Medi-Cal program and meet the following:
  i. Are actively experiencing at least one (1) complex social factor influencing their health including but not limited to (lack of access to food, lack of access to stable housing, inability to work or engage in the community, high measure (four or more) of ACEs based on screening, former foster youth, history of recent contacts with law enforcement related to mental health and/or substance use symptoms); and
  ii. Who meet one (1) or more of the following criteria:
    a. Are at high risk for institutionalization, overdose, and/or suicide;
    b. Use crisis services, emergency rooms, urgent care, or inpatient hospital stays as the sole source of care;
    c. Have experienced two (2) or more emergency department visits or two (2) or more hospitalizations within the past twelve (12) months because of an SMI or SUD within the past twelve (12) months; or
    d. Are pregnant or post-partum women (twelve (12) months from delivery).
```

#### GG.1354:III.A.1.g: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.g
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.A.1.f

```
g. Individuals Transitioning from Incarceration who are:
  i. Adults who are transitioning from incarceration or transitioned from incarceration within the past twelve (12) months, and who have at least one of the following conditions:
    a. Mental illness;
    b. SUD;
    c. Chronic Conditions/significant Non-Chronic Clinical Condition;
    d. Intellectual or Developmental Disability (I/DD);
    e. Traumatic brain injury (TBI);
    f. HIV/AIDS; or
    g. Pregnancy or Postpartum.
```

#### GG.1324:III.C.2: Seniors and Persons with Disabilities (SPD) Comprehensive Case Management, PROCEDURE III.C.2
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1324_v20230301_CEO20230823_no attachments.pdf · revised 2023-03-01 · applies to Medi-Cal · found by neighbour via GG.1324:III.C.1

```
2. CalOptima Health or a Health Network shall conduct a reassessment of an eligible Member’s health status under the following circumstances:
  a. With changes to Member’s health status;
  b. With identification of barriers; and
  c. At least annually.
```


---

## A8 (ECM Policy Guide, Section VIII (Updated January 2026), item A8)

**Requirement:** Does the P&P state that the MCP informs Members and their families, guardians and caregivers, ECM Providers, Community Supports Providers, other Providers, and CBOs about ECM, the ECM Populations of Focus, and the process to request ECM?

**My label:** partial

**My reasoning:** Independent check agrees: GG.1356 II.H / III.E meet the referral-process and how-to-request parts; POF/eligibility education is not established for every named audience.

**Latest run:** not_covered | vs my label: WRONG | earlier runs: original conflict, general_v1 partial

**Latest explanation:** The policies say CalOptima Health informs Members, families, Providers and CBOs about the ECM referral process and how to submit a request. No clause says they are informed about ECM itself or the ECM Populations of Focus. The natural place to add this is GG.1356 (sections III.D and III.E), or GG.1354 on eligibility and outreach.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCP informs Members and their families, guardians, caregivers about ECM, the ECM Populations of Focus, and the process to request ECM | not_met |  |  |  | GG.1356:III.E covers informing Members and families only about the referral process and how to submit a request, and does not say they are informed about ECM itself or the Populations of Focus. |
| 2 | MCP informs ECM Providers, Community Supports Providers, other Providers, and CBOs about ECM, the ECM Populations of Focus, and the process to request ECM | not_met |  |  |  | GG.1356:III.D informs network Providers and CBOs only about the referral process and ECM Referral form, with no mention of informing them about ECM or the Populations of Focus, and ECM Providers and Community Supports Providers are not named. |

**Clauses shown (12):**

#### GG.1354:II.F: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf and shall accept referrals as provided in Section III.E. of this Policy.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1356:III.D: CalAIM Enhanced Care Management Administration, PROCEDURE III.D
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
D. CalOptima Health shall inform CalOptima Health network Providers and community-based organizations about the referral process and the CalOptima Health ECM Referral form, through the CalOptima Health website, the CalOptima Health Provider Manual, Provider newsletters, the Health Network Forum, CalOptima Health community announcements, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### GG.1355:III.D.1: CalAIM Community Supports, PROCEDURE III.D.1
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. CalOptima Health and the Health Networks shall identify Members who will benefit from one or more CalOptima Health Community Supports by:
  a. Working with ECM Providers to identify Members receiving ECM who could benefit from CalOptima Health Community Supports;
  b. Proactively identifying Members who may benefit from the CalOptima Health Community Supports through review of available data indicating a Member meets specific eligibility criteria, as described in Attachment B of this Policy;
  c. Accepting CalOptima Health Community Supports requests from Providers and other community-based entities; and
  d. Accepting CalOptima Health Community Supports requests from a Member, family member, guardian, caregiver, and/or authorized support person.
```

#### GG.1356:III.G.9: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.9
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
9. CalOptima Health shall provide ongoing comprehensive monitoring and oversight of the ECM Core Service Components provided by the ECM Providers at the Member level to include review of:
  a. Provision of core services;
  b. Implementation of assessment;
  c. Care plan quality; and
  d. Member contact.
```

#### GG.1354:III.E.9: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.E.9
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
9. Birth Equity Population:
  a. In-person, telephonic or video communication, when possible, at Provider offices.
    i. In instances where the member is also enrolled in a local pregnant or postpartum program (i.e., CPSP, BIH Program, PEI, AIMSS, CHVP, HVP) and that program is also their ECM Provider, ECM services could be provided where the Member receives those services.
  b. Collaboration with community-based organizations, community clinics, local pregnant or postpartum programs offering services to pregnant and postpartum Members.
    i. In instances where the member is enrolled in a local pregnant or postpartum program (i.e., CPSP, BIH Program, PEI, AIMSS, CHV, HVP) and that program is not their ECM Provider, the CalOptima Health or the Health Network is expected to consult with the local pregnant or postpartum program and keep them informed as appropriate.
```

#### GG.1356:III.G.1.i: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.1.i
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
i. Have formal agreements and processes in place to engage and cooperate with area hospitals, primary care practices, behavioral health Providers, specialists, and other entities, to coordinate care of each assigned ECM Member, as appropriate.
```

#### GG.1355:III.A.1: CalAIM Community Supports, PROCEDURE III.A.1
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. CalOptima Health shall inform Members and Providers about current and newly added CalOptima Health-offered Community Supports and the referral process, including how to submit the CalOptima Health Community Supports request through:
  a. Member communication such as the Member Handbook, CalOptima Health website, Member Orientation meetings, and communication with CalOptima Health representatives (e.g., Customer Service staff, case managers); and
  b. Provider communication including but not limited to the CalOptima Health website (www.caloptima.org), CalOptima Health Provider Manual, CalOptima Health Policies and Procedures, CalOptima Health Community Announcement, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### GG.1354:II.E: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.E
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.F

```
E. CalOptima Health shall accept requests for ECM for a Member from the following types of Providers:
  1. Health Networks;
  2. ECM Providers;
  3. Other Providers in CalOptima Health’s contracted network;
  4. Community-based entities, including those contracted to provide Community Supports; and
  5. Other Providers who serve potential ECM Members.
```

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.E

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1356:III.C: CalAIM Enhanced Care Management Administration, PROCEDURE III.C
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.D

```
C. CalOptima Health shall have an information technology infrastructure and data analytic capabilities to support ECM, including the capabilities to:
  1. Consume and use claims and Encounter data, as well as other data types listed in CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach, to identify ECM POF;
  2. Utilize Admission, Discharge, Transfer (ADT) feed data
  3. Maintain records of assignment of ECM Members to ECM Providers;
  4. Keep records of all Members receiving ECM and authorizations necessary for sharing personally identifiable information between CalOptima Health and ECM and other Providers, among ECM Providers and family member(s), and/or support person(s), whether obtained by ECM Provider or by CalOptima Health;
  5. Securely share data with ECM Providers and other Providers in support of ECM;
  6. Receive, process, and send Encounters from ECM Providers and transmit to DHCS in accordance with DHCS standards;
  7. Open, track, and manage referrals to Community Supports Providers;
  8. Receive and process supplemental reports from ECM Providers; and
  9. Send ECM supplemental reports to DHCS.
```

#### GG.1356:III.G.8: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.8
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.9

```
8. CalOptima Health shall monitor and ensure ECM Provider compliance with supplemental reporting requirements, as specified by DHCS.
```


---

## A9 (ECM Policy Guide, Section VIII (Updated January 2026), item A9)

**Requirement:** Does the P&P state that the MCP considers requests for ECM on behalf of Members from Members and their families, guardians and caregivers, ECM Providers, Community Supports Providers, other Providers, and CBOs?

**My label:** covered

**My reasoning:** GG.1354 II.F lists every requester type.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1354 section II.F says CalOptima Health allows Members, their families, guardians, caregivers, ECM Providers, Community Supports Providers, other Providers and CBOs to request ECM on a Member's behalf and accepts referrals. Every requester type in the requirement is named, so both elements are met.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCP considers/accepts ECM requests on behalf of Members from Members and their families, guardians and caregivers | met |  | GG.1354:II.F | CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf | Clause names the Member's family member, guardian and caregiver as permitted requesters of ECM. |
| 2 | MCP considers ECM requests from ECM Providers, Community Supports Providers, other Providers, and CBOs | met |  | GG.1354:II.F | CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf | Clause lists each of these provider and CBO requester types and says CalOptima Health shall allow them to request ECM and accept referrals. |

**Clauses shown (11):**

#### GG.1354:II.F: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf and shall accept referrals as provided in Section III.E. of this Policy.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1354:II.E: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.E
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall accept requests for ECM for a Member from the following types of Providers:
  1. Health Networks;
  2. ECM Providers;
  3. Other Providers in CalOptima Health’s contracted network;
  4. Community-based entities, including those contracted to provide Community Supports; and
  5. Other Providers who serve potential ECM Members.
```

#### GG.1355:III.D.1: CalAIM Community Supports, PROCEDURE III.D.1
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
1. CalOptima Health and the Health Networks shall identify Members who will benefit from one or more CalOptima Health Community Supports by:
  a. Working with ECM Providers to identify Members receiving ECM who could benefit from CalOptima Health Community Supports;
  b. Proactively identifying Members who may benefit from the CalOptima Health Community Supports through review of available data indicating a Member meets specific eligibility criteria, as described in Attachment B of this Policy;
  c. Accepting CalOptima Health Community Supports requests from Providers and other community-based entities; and
  d. Accepting CalOptima Health Community Supports requests from a Member, family member, guardian, caregiver, and/or authorized support person.
```

#### GG.1356:II.B: CalAIM Enhanced Care Management Administration, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
B. CalOptima Health shall select ECM Providers in accordance with ECM Provider qualifications as defined by DHCS. CalOptima Health shall develop an ECM provider network that includes:
  1. ECM Providers specializing in each of the specific POFs with an existing footprint in the communities they serve.
  2. Federally Qualified Health Centers, Community Clinics, and Community-Based Organizations for POFs for which the entity has experience and expertise.
  3. The County of Orange to serve as the ECM Provider for POFs for which the entity has experience and expertise.
  4. Specific Health Networks to serve as the ECM Provider for their assigned members for specific POFs for which the Health Network has experience and expertise.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1355:II.P: CalAIM Community Supports, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
P. CalOptima Health or a Health Network shall accept referrals for CalOptima Health Community Supports from Providers, other community-based entities, Members and/or family members.
```

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.E

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2.a

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```

#### GG.1356:III.G.3: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.3
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2.a

```
3. CalOptima Health shall, through its oversight activities, hold ECM Providers accountable for all ECM requirements contained in CalOptima Health’s Medi-Cal ECM Contract Amendment with the DHCS, associated guidance, and CalOptima Health’s Model of Care.
```


---

## A11 (ECM Policy Guide, Section VIII (Updated January 2026), item A11)

**Requirement:** Does the P&P state that the MCP monitors ECM referral sources, Member engagement/acceptance levels and referral and engagement patterns, including tracking referral source mix toward a majority of community-based referrals?

**My label:** partial (also acceptable: not_covered)

**My reasoning:** GG.1356 III.G.10 tracks outreach and engagement trends by ECM Provider. Missing: referral source mix toward community-based referrals.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 partial

**Latest explanation:** GG.1356 requires quarterly aggregation and trend analysis of ECM provider-level outreach and engagement data, which supports the engagement-monitoring part. No clause shows monitoring of ECM referral sources or tracking of referral source mix toward majority community-based referrals. GG.1356 (ECM Administration) section III.G would be the natural place to add this.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCP monitors ECM referral sources | not_met |  |  |  | No clause states that CalOptima Health monitors the sources of ECM referrals; clauses only cover accepting referrals and informing providers about the referral process. |
| 2 | MCP monitors Member engagement/acceptance levels | met |  | GG.1356:III.G.10 | CalOptima Health shall collect and aggregate ECM Provider level data to identify trends in outreach, engagement, quality of care plans, and Member contact on a quarterly basis: | Quarterly trend analysis of outreach and engagement data covers engagement monitoring, though acceptance levels are not named explicitly. |
| 3 | MCP tracks referral and engagement patterns, including referral source mix toward a majority of community-based referrals | not_met |  |  |  | No clause addresses tracking referral source mix or a goal of a majority of community-based referrals; the Community Supports referral tracking clause is for a different benefit. |

**Clauses shown (12):**

#### GG.1356:III.D: CalAIM Enhanced Care Management Administration, PROCEDURE III.D
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
D. CalOptima Health shall inform CalOptima Health network Providers and community-based organizations about the referral process and the CalOptima Health ECM Referral form, through the CalOptima Health website, the CalOptima Health Provider Manual, Provider newsletters, the Health Network Forum, CalOptima Health community announcements, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### GG.1356:III.G.10: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.10
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
10. CalOptima Health shall collect and aggregate ECM Provider level data to identify trends in outreach, engagement, quality of care plans, and Member contact on a quarterly basis:
  a. CalOptima Health shall analyze data for trends;
  b. CalOptima Health shall share data with the ECM Providers; and
  c. CalOptima Health shall work with ECM Providers to address any gaps or disparities identified.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1355:II.Q: CalAIM Community Supports, POLICY II.Q
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
Q. CalOptima Health or the Health Network shall use systems and processes capable of tracking CalOptima Health Community Supports referrals, access to CalOptima Health Community Supports, and Grievances and Appeals.
  1. CalOptima Health or the Health Network shall track CalOptima Health Community Supports referrals and will support Community Supports Provider access to systems and processes allowing them to track and manage referral and Member information.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1354:III.B.10: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.10
pages 12-12 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
10. CalOptima Health shall identify Children and Youth in Child Welfare as follows:
  a. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, aid codes, eligibility groups, and any applicable data sources to identify Members who may be eligible for this POF.
  b. Community referrals such as California Wraparound Care Coordinators, and local program supporting children involved in child welfare.
```

#### GG.1354:III.B.11: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.11
pages 12-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
11. CalOptima Health shall identify Birth Equity Members as follows:
  a. Claims or encounter data;
  b. Provider records or reports;
  c. Local programs serving pregnant and postpartum individuals;
  d. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, and any applicable data sources to identify Members who may be eligible for this POF.
```

#### GG.1355:II.P: CalAIM Community Supports, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
P. CalOptima Health or a Health Network shall accept referrals for CalOptima Health Community Supports from Providers, other community-based entities, Members and/or family members.
```

#### GG.1356:III.C: CalAIM Enhanced Care Management Administration, PROCEDURE III.C
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.D

```
C. CalOptima Health shall have an information technology infrastructure and data analytic capabilities to support ECM, including the capabilities to:
  1. Consume and use claims and Encounter data, as well as other data types listed in CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach, to identify ECM POF;
  2. Utilize Admission, Discharge, Transfer (ADT) feed data
  3. Maintain records of assignment of ECM Members to ECM Providers;
  4. Keep records of all Members receiving ECM and authorizations necessary for sharing personally identifiable information between CalOptima Health and ECM and other Providers, among ECM Providers and family member(s), and/or support person(s), whether obtained by ECM Provider or by CalOptima Health;
  5. Securely share data with ECM Providers and other Providers in support of ECM;
  6. Receive, process, and send Encounters from ECM Providers and transmit to DHCS in accordance with DHCS standards;
  7. Open, track, and manage referrals to Community Supports Providers;
  8. Receive and process supplemental reports from ECM Providers; and
  9. Send ECM supplemental reports to DHCS.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.D

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1356:III.G.9: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.9
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.10

```
9. CalOptima Health shall provide ongoing comprehensive monitoring and oversight of the ECM Core Service Components provided by the ECM Providers at the Member level to include review of:
  a. Provision of core services;
  b. Implementation of assessment;
  c. Care plan quality; and
  d. Member contact.
```

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2.a

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```


---

## A12 (ECM Policy Guide, Section VIII (Updated January 2026), item A12)

**Requirement:** Does the P&P state that the MCP assesses Members' pre-existing relationships with ECM Providers and prioritizes assigning Members to a provider already known and trusted by the Member, independent of the referral source?

**My label:** not_covered (also acceptable: partial)

**My reasoning:** Independent check: GG.1356 II.D 'honor Member choice' and III.A.3 'respect existing provider relationships' concern delivery, not assessing pre-existing ECM relationships at assignment.

**Latest run:** not_covered | vs my label: ok | earlier runs: original not_covered, general_v1 not_covered

**Latest explanation:** The ECM policies say CalOptima Health honors Member choice when assigning ECM Providers, but they do not say it assesses existing relationships with ECM Providers or prioritizes assignment to a known and trusted provider regardless of who made the referral. The PCP continuity language in DD.2006b applies to primary care, not ECM. The natural place to add this is GG.1356 (ECM Administration), next to the Member choice provision, or GG.1354 (Eligibility and Outreach).

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The MCP assesses Members' pre-existing relationships with ECM Providers | not_met |  |  |  | No clause says CalOptima Health assesses a Member's existing relationships with ECM Providers; the PCP-assignment clauses in DD.2006b concern primary care, not ECM. |
| 2 | The MCP prioritizes assigning Members to an ECM Provider already known and trusted by the Member, independent of the referral source | not_met |  |  |  | GG.1356:II.D only says Member choice is honored in assigning ECM Providers; it does not prioritize a known or trusted provider or address independence from the referral source. |

**Clauses shown (12):**

#### GG.1356:II.B: CalAIM Enhanced Care Management Administration, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
B. CalOptima Health shall select ECM Providers in accordance with ECM Provider qualifications as defined by DHCS. CalOptima Health shall develop an ECM provider network that includes:
  1. ECM Providers specializing in each of the specific POFs with an existing footprint in the communities they serve.
  2. Federally Qualified Health Centers, Community Clinics, and Community-Based Organizations for POFs for which the entity has experience and expertise.
  3. The County of Orange to serve as the ECM Provider for POFs for which the entity has experience and expertise.
  4. Specific Health Networks to serve as the ECM Provider for their assigned members for specific POFs for which the Health Network has experience and expertise.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```

#### DD.2006b:II.H: CalOptima Health Community Network Member Primary Care Provider Selection/Assignment, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\DD\DD.2006b_CEO20241205_v20241205.pdf · revised 2024-12-05 · applies to Medi-Cal · found by search

```
H. CalOptima Health shall make reasonable efforts to ensure that a Member expressing a desire to continue his or her existing relationship with a participating CHCN PCP is assigned to such PCP.
```

#### GG.1354:III.B.11: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.11
pages 12-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
11. CalOptima Health shall identify Birth Equity Members as follows:
  a. Claims or encounter data;
  b. Provider records or reports;
  c. Local programs serving pregnant and postpartum individuals;
  d. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, and any applicable data sources to identify Members who may be eligible for this POF.
```

#### GG.1356:II.D: CalAIM Enhanced Care Management Administration, POLICY II.D
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
D. CalOptima Health shall honor Member choice in assigning Members to ECM Providers.
```

#### GG.1354:II.F: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf and shall accept referrals as provided in Section III.E. of this Policy.
```

#### DD.2006b:III.C: CalOptima Health Community Network Member Primary Care Provider Selection/Assignment, PROCEDURE III.C
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\DD\DD.2006b_CEO20241205_v20241205.pdf · revised 2024-12-05 · applies to Medi-Cal · found by search

```
C. If a Member selects a participating PCP that is not accepting new Members, CalOptima Health shall:
  1. Inform the Member to choose a participating PCP to avoid Auto-Assignment.
  2. Contact the PCP, if a Member contacts CalOptima Health and indicates an existing relationship with a participating PCP not accepting new Members and make all reasonable efforts to ensure that the Member may continue an existing relationship with the participating PCP.
  3. Assign the Member to a CHCN-participating PCP, in accordance with Section III.A. of this policy, if CalOptima Health is unable to obtain a CHCN-participating PCP from the Member.
```

#### GG.1356:III.G.3: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.3
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2.a

```
3. CalOptima Health shall, through its oversight activities, hold ECM Providers accountable for all ECM requirements contained in CalOptima Health’s Medi-Cal ECM Contract Amendment with the DHCS, associated guidance, and CalOptima Health’s Model of Care.
```

#### GG.1356:III.G.1.k: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.1.k
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2

```
k. Maintain processes for sharing ECM Member care plans with other Providers and organizations involved in each ECM Member’s care, as appropriate.
```

#### GG.1354:III.B.10: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.10
pages 12-12 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.B.11

```
10. CalOptima Health shall identify Children and Youth in Child Welfare as follows:
  a. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, aid codes, eligibility groups, and any applicable data sources to identify Members who may be eligible for this POF.
  b. Community referrals such as California Wraparound Care Coordinators, and local program supporting children involved in child welfare.
```

#### GG.1354:III.B.12: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.12
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.B.11

```
12. CalOptima Health shall produce a monthly report identifying Members that meet criteria for a POF.
  a. CalOptima Health shall provide the list of potential ECM-eligible Members to the assigned ECM Providers via secure FTP site.
```


---

## A13 (ECM Policy Guide, Section VIII (Updated January 2026), item A13)

**Requirement:** Does the P&P state that the MCP maintains clear instructions for making referrals to ECM on its public-facing webpage(s)?

**My label:** covered (also acceptable: partial)

**My reasoning:** Independent check: GG.1356 III.E website instructions on how to submit a request for ECM plus GG.1354 III.F referral form on the website meet 'clear instructions' in substance.

**Latest run:** not_covered | vs my label: WRONG | earlier runs: original not_covered, general_v1 not_covered

**Latest explanation:** GG.1354 says the ECM Referral form is made available on the website, and GG.1356 says the website is one channel for informing Members and Providers about the referral process. Neither states that CalOptima Health maintains clear referral instructions on its public-facing webpages, and a form or an informing channel is not the same commitment. The natural place to add this is GG.1356 (ECM Administration) or GG.1354 section III.F.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The MCP maintains clear instructions for making referrals to ECM on its public-facing webpage(s) | not_met |  |  |  | Clauses say an ECM Referral form is on the website and that the website is one channel for informing about the referral process, but none states that clear instructions for making referrals are maintained on the public webpage. |

**Clauses shown (9):**

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1356:III.D: CalAIM Enhanced Care Management Administration, PROCEDURE III.D
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
D. CalOptima Health shall inform CalOptima Health network Providers and community-based organizations about the referral process and the CalOptima Health ECM Referral form, through the CalOptima Health website, the CalOptima Health Provider Manual, Provider newsletters, the Health Network Forum, CalOptima Health community announcements, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### HH.3023:III.B: Information Sharing, PROCEDURE III.B
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3023_CEO20241113_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by search

```
B. CalOptima Health shall provide the following information to Enhanced Care Management (ECM) Providers:
  1. Member assignment files, which include listing of Members authorized and assigned to the ECM Provider;
  2. Historical encounters/claims data for assigned Members;
  3. Physical, behavioral and administrative information, and information indicating Member Social Drivers of Health (SDOH) needs;
  4. Reports of performance on quality measures, as requested.
```

#### GG.1354:II.H: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
H. CalOptima Health shall process a request for ECM in accordance with CalOptima Health Policies GG.1500: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers and GG.1508: Authorization and Processing of Referrals.
```

#### GG.1356:II.P: CalAIM Enhanced Care Management Administration, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
P. ECM Providers shall submit data, including but not limited to information described in this Policy, to CalOptima Health including both standard and ad-hoc reporting to meet regulatory requirements as prescribed by CalOptima Health.
```

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1409:III.C: Physician Administered Drug Prior Authorization Required List Development and Management, PROCEDURE III.C
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1409_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal · found by search

```
C. CalOptima Health shall post a summary of changes document to the PAD PA List on the CalOptima Health website following each P&T Committee meeting. The document shall be in a machine-readable format as well as in a print version available to Members and Prescribing Practitioners upon request.
```

#### GG.1356:III.C: CalAIM Enhanced Care Management Administration, PROCEDURE III.C
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.D

```
C. CalOptima Health shall have an information technology infrastructure and data analytic capabilities to support ECM, including the capabilities to:
  1. Consume and use claims and Encounter data, as well as other data types listed in CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach, to identify ECM POF;
  2. Utilize Admission, Discharge, Transfer (ADT) feed data
  3. Maintain records of assignment of ECM Members to ECM Providers;
  4. Keep records of all Members receiving ECM and authorizations necessary for sharing personally identifiable information between CalOptima Health and ECM and other Providers, among ECM Providers and family member(s), and/or support person(s), whether obtained by ECM Provider or by CalOptima Health;
  5. Securely share data with ECM Providers and other Providers in support of ECM;
  6. Receive, process, and send Encounters from ECM Providers and transmit to DHCS in accordance with DHCS standards;
  7. Open, track, and manage referrals to Community Supports Providers;
  8. Receive and process supplemental reports from ECM Providers; and
  9. Send ECM supplemental reports to DHCS.
```


---

## A17 (ECM Policy Guide, Section VIII (Updated January 2026), item A17)

**Requirement:** Does the P&P describe the data sources the MCP leverages, in addition to referrals, to identify Members for ECM?

**My label:** covered

**My reasoning:** GG.1354 III.B.2 lists the data sources.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1354 section III.B.2 lists the data sources CalOptima Health uses to identify Members for ECM, such as enrollment, encounter, claims, pharmacy, laboratory, ADT feed and Health Information Exchange data. Other clauses in GG.1354 and GG.1356 also mention ADT feeds and the plan's own data analysis alongside referrals. The wording is permissive ("may also use"), but it still describes the data sources.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The P&P describes the data sources the plan leverages, in addition to referrals, to identify Members for ECM | met |  | GG.1354:III.B.2 | On a monthly basis, CalOptima Health may also use the following stored Member data, as available, to identify Members appropriate for ECM: | The clause lists specific data sources (enrollment, encounter, claims, pharmacy, lab, ADT, HIE, etc.) used to identify Members for ECM besides referrals. |

**Clauses shown (12):**

#### GG.1354:III.B.4.c: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.4.c
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
c. CalOptima Health shall rely on referrals, analysis of its own data, data feeds from Admission, Discharge, Transfer (ADT), or direct data feeds from to identify Members who may be eligible for this POF.
```

#### GG.1354:III.B.11: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.11
pages 12-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
11. CalOptima Health shall identify Birth Equity Members as follows:
  a. Claims or encounter data;
  b. Provider records or reports;
  c. Local programs serving pregnant and postpartum individuals;
  d. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, and any applicable data sources to identify Members who may be eligible for this POF.
```

#### GG.1356:III.C: CalAIM Enhanced Care Management Administration, PROCEDURE III.C
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
C. CalOptima Health shall have an information technology infrastructure and data analytic capabilities to support ECM, including the capabilities to:
  1. Consume and use claims and Encounter data, as well as other data types listed in CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach, to identify ECM POF;
  2. Utilize Admission, Discharge, Transfer (ADT) feed data
  3. Maintain records of assignment of ECM Members to ECM Providers;
  4. Keep records of all Members receiving ECM and authorizations necessary for sharing personally identifiable information between CalOptima Health and ECM and other Providers, among ECM Providers and family member(s), and/or support person(s), whether obtained by ECM Provider or by CalOptima Health;
  5. Securely share data with ECM Providers and other Providers in support of ECM;
  6. Receive, process, and send Encounters from ECM Providers and transmit to DHCS in accordance with DHCS standards;
  7. Open, track, and manage referrals to Community Supports Providers;
  8. Receive and process supplemental reports from ECM Providers; and
  9. Send ECM supplemental reports to DHCS.
```

#### GG.1324:III.A: Seniors and Persons with Disabilities (SPD) Comprehensive Case Management, PROCEDURE III.A
pages 2-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1324_v20230301_CEO20230823_no attachments.pdf · revised 2023-03-01 · applies to Medi-Cal · found by search

```
A. Identification of Members for Comprehensive Medical Case Management
  1. CalOptima Health or a Health Network shall identify Members for Comprehensive Medical Case Management utilizing the following data sources:
    a. Health Risk Assessment Data;
    b. Claims or Encounter data;
    c. Hospital discharge data;
    d. Pharmacy data;
    e. Laboratory results;
    f. Health Information Form (HIF) or Member Evaluation Tool (MET), if available;
    g. Data collected through the utilization management (UM) process; and
    h. Predictive modeling risk scores.
  2. A Member may be referred to Comprehensive Medical Case Management by self-referral, the Member’s Authorized Representative, the Member’s family or caregiver, community agency, Health Network, Provider, Practitioner, discharge planner, Disease Management program, or Utilization Management program.
  3. CalOptima Health or a Health Network may receive referrals by electronic transmission, telephone, or written correspondence.
  4. Upon enrollment, CalOptima Health shall provide Members with information about the availability of the ICT and ICP for high-risk Members.
```

#### GG.1354:III.B.2: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.2
pages 9-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. On a monthly basis, CalOptima Health may also use the following stored Member data, as available, to identify Members appropriate for ECM:
  a. Enrollment data;
  b. encounter data;
  c. Utilization/claims data;
  d. Pharmacy data;
  e. Laboratory results data;
  f. Assessment data;
  g. ADT feed data;
  h. Local Health Information Exchange Data;
  i. Health Information Form (HIF)/Member Evaluation Tool (MET);
  j. Utilization data from PCPs, including but not limited to results of the Individual Health Assessment, services, and screenings recommendation by the U.S. Preventive Services Task Force and American Academy of Pediatrics/Bright Futures;
  k. Health Risk Stratification and Assessment survey for Seniors and Persons with Disabilities (SPD);
  l. Clinical information on physical/behavioral health;
  m. Behavioral health/SUD data, as available;
  n. Regional Center data;
  o. Child Welfare data (including foster care, Adoption Assistance Program, and Family Maintenance)
  p. School-based health centers data and school absences data, as available;
  q. School district McKinney-Vento Program eligibility screenings to identify students experiencing homelessness;
  r. Risk stratification information for children in County Organized Health System (COHS) counties with CCS WCM programs;
  s. Information about SDOH, including standardized assessment tools and/or ICD-10 codes;
  t. Results from any Adverse Childhood Experiences (ACEs) screening; and
  u. Other available cross-sector data and information, including housing, social services, foster care, criminal justice history and other information relevant to the ECM POF.
```

#### GG.1356:II.P: CalAIM Enhanced Care Management Administration, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
P. ECM Providers shall submit data, including but not limited to information described in this Policy, to CalOptima Health including both standard and ad-hoc reporting to meet regulatory requirements as prescribed by CalOptima Health.
```

#### GG.1354:III.B.10: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.10
pages 12-12 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
10. CalOptima Health shall identify Children and Youth in Child Welfare as follows:
  a. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, aid codes, eligibility groups, and any applicable data sources to identify Members who may be eligible for this POF.
  b. Community referrals such as California Wraparound Care Coordinators, and local program supporting children involved in child welfare.
```

#### GG.1667:III.C.2: CalAIM Population Health Management Program, PROCEDURE III.C.2
pages 5-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1667_CEO20240822_v20240701.pdf · revised 2024-07-01 · applies to Medi-Cal · found by search

```
2. CalOptima Health will leverage a broad set of data sources in the RSS methodology which includes, but is not limited to:
  a. Managed care and fee for service medical and dental claims and encounters;
  b. Screenings and assessments;
  c. Race, ethnic, and language information;
  d. Disability status;
  e. Admissions, discharge and transfer (ADT) data;
  f. Referrals and authorizations;
  g. Behavioral health Screenings, Brief Interventions, and Referral to Treatment (SBIRT), medications for addiction treatment, and other Substance Use Disorders (SUD) and other non-specialty mental health services information;
  h. County behavioral health Drug Medi-Cal (DMC), Drug Medi-Cal Organized Delivery System (DMC-ODS), and Specialty Mental Health System (SMHS) information;
  i. Pharmacy claims, encounters;
  j. Laboratory results;
  k. Housing status utilizing International Statistical Classification of Diseases and Related Health Problems, 10th Revision (ICD-10) Z-code;
  l. For Members under twenty-one (21), developmental and Adverse Childhood Experiences (ACEs) screenings; and
  m. Additional data from the DHCS PHM Service which includes but not limited to:
    i. Social services reports;
    ii. Electronic Health Records (EHR);
    iii. Disengaged Member reports;
    iv. Justice involved data; and
    v. Homelessness Management Information System (HMIS).
```

#### GG.1354:III.B.12: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.12
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.B.11

```
12. CalOptima Health shall produce a monthly report identifying Members that meet criteria for a POF.
  a. CalOptima Health shall provide the list of potential ECM-eligible Members to the assigned ECM Providers via secure FTP site.
```

#### GG.1356:III.B: CalAIM Enhanced Care Management Administration, PROCEDURE III.B
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.C

```
B. CalOptima Health shall provide, at a minimum, the following information to all ECM Providers:
  1. Member assignment files, which include a listing of Medi-Cal Members authorized for ECM and assigned to the ECM Provider; in accordance with CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach;
  2. Historical encounters/claims data for assigned Members;
  3. ADT feed data within twenty-four (24) hours of admission, transfer, or discharge (if an ADT feed is available);
  4. Physical, behavioral and administrative information, and information indicating Member Social Drivers of Health (SDOH) needs, as specified on previously submitted claims, encounters, or identified through other data sources (e.g., HMIS) for assigned Members; and
  5. Reports of performance on quality measures and/or metrics, as
```

#### GG.1356:III.D: CalAIM Enhanced Care Management Administration, PROCEDURE III.D
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.C

```
D. CalOptima Health shall inform CalOptima Health network Providers and community-based organizations about the referral process and the CalOptima Health ECM Referral form, through the CalOptima Health website, the CalOptima Health Provider Manual, Provider newsletters, the Health Network Forum, CalOptima Health community announcements, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### GG.1354:III.B.9: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.9
pages 12-12 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.B.10

```
9. CalOptima Health shall identify minor Members (Children and Youth) enrolled in CCS or CCS WCM with additional needs beyond the CCS condition as follows:
  a. Analysis of CCS/CCS WCM enrollment and additional data available to CalOptima Health, including z-codes identifying SDOH and high measures on ACEs screening;
  b. CalOptima Health shall rely on referrals, analysis of its own data, or data feeds from ADT, and any applicable data sources to identify Members who may be eligible for this POF.
```


---

## A34 (ECM Policy Guide, Section VIII (Updated January 2026), item A34)

**Requirement:** Does the P&P state that the initial ECM authorization period is 12 months and the reauthorization period is 6 months?

**My label:** covered

**My reasoning:** GG.1353 II.B.7 and GG.1354 II.G.2: 12 months initial, 6 months reauthorization.

**Latest run:** covered | vs my label: exact | earlier runs: original covered, general_v1 covered

**Latest explanation:** GG.1353 (II.B.7) states both the 12-month initial ECM authorization and the 6-month reauthorization period, and GG.1354 (II.G.2) repeats it. Both elements are met with ECM named explicitly.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The initial ECM authorization period is 12 months | met |  | GG.1353:II.B.7 | the initial authorization period will be twelve (12) months | Clause states the 12-month initial ECM authorization period for all Members authorized to receive ECM. |
| 2 | The ECM reauthorization period is 6 months | met |  | GG.1353:II.B.7 | the reauthorization period will be six (6) months | Clause states the 6-month reauthorization period for ECM; GG.1354:II.G.2 repeats it. |

**Clauses shown (12):**

#### GG.1353:II.B.7: CalAIM Enhanced Care Management Service Delivery, POLICY II.B.7
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1353_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
7. For all Members authorized to receive ECM, the initial authorization period will be twelve (12) months, and the reauthorization period will be six (6) months.
```

#### GG.1354:II.G: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.G
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
G. CalOptima Health shall make authorization determinations upon the basis of a Member’s need for intense comprehensive care coordination, their ability to benefit from ECM, and the Member’s agreement to receive such services.
  1. CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required.
  2. For all Members authorized to receive ECM, the initial authorization period shall be twelve (12) months, and the reauthorization period shall be six (6) months.
```

#### GG.1356:III.A.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. For MCP Transition CalOptima Health shall ensure Continuity of Care and authorize ECM services with a Previous MCP’s ECM provider for up to twelve (12) months if the ECM provider does not wish to enter into a contract or agreement with CalOptima Health.
  a. CalOptima Health shall transition the member to an in-network ECM Provider for outreach activity and continuation of ECM.
  b. CalOptima Health shall inform DHCS when Continuity of Care contracting efforts do not result in agreement with ECM provider.
```

#### GG.1803:II.G: Authorization Process and Criteria for Admission to, Continued Stay in, and Discharge from a Subacute Facility-Adult/Pediatric, POLICY II.G
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1803_CEO20240905_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
G. CalOptima Health may grant the initial authorization and reauthorization requests for six (6) months at a time.
```

#### FF.4002:III.A: Special Payments: Enhanced Care Management Supplemental Payment, PROCEDURE III.A
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.4002_CEO20240808_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
A. ECM Provider Claims Submissions
  1. The ECM Provider shall bill for all ECM services rendered by a qualified professional.
  2. To qualify for the ECM supplemental payment, the ECM Provider shall bill on a monthly basis, between the first (1) and the fifteenth (15) day of the month, for ECM services rendered in the previous month.
    a. One claim per member per month shall be submitted;
    b. Claims shall be billed in unit measurements for procedure codes associated with ECM services, as defined by DHCS;
    c. Each unit shall represent a fifteen (15) minute interval;
    d. CalOptima Health shall pay a Per Enrollee Per Month ECM supplemental payment for each ECM Provider Member authorized to receive ECM services who receives two (2) or more hours of ECM services in a given month as identified by eight (8) or more units billed; and
    e. In order to ensure adequate data collection on ECM services, a claim shall be submitted for each ECM Provider Member eligible for ECM services, regardless of whether those services reached the two (2)-hour supplemental payment threshold for the month being reported.
```

#### GG.1354:III.A.1.m: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.m
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
m. Birth Equity POF (Adults and Youth)
  i. Pregnant or postpartum (through twelve (12) months period); and
  ii. Meet one (1) or more of the following conditions:
    a. Qualify for eligibility in any other adult or youth ECM POF; and/or
    b. Birth Equity POF effective January 1, 2024, are subject to racial and ethnic disparities as defined by California public health data on maternal morbidity and mortality.
```

#### GG.1354:III.B.4.a: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.4.a
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
a. Adults who meet one or more of the following conditions:
  i. Five (5) or more emergency room visits within a rolling six (6) month period, based on the presence of emergency room charges on a hospital outpatient bill type that could have been avoided with appropriate outpatient care or improved treatment adherence;
  ii. Three (3) or more unplanned acute hospital inpatient admissions within a rolling six (6) month period, based on either having emergency room charges and/or an admit type other than “elective” or “newborn” that could have been avoided with appropriate outpatient care or improved treatment adherence; and/or
  iii. Three (3) or more skilled nursing facility stays within a rolling six (6) month period, based on a UB04 bill type indicating the Provider is a skilled nursing facility billing for other than Long Term Care that could have been avoided with appropriate outpatient care or improved treatment adherence.
```

#### GG.1828:II.E: Community Based Adult Services (CBAS) Reauthorization Process, POLICY II.E
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1828_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by search

```
E. CalOptima Health shall reassess and redetermine the Member’s eligibility for CBAS services:
  1. At least every six (6) months after initial assessment;
  2. Up to every twelve (12) months for individuals determined by the managed care plan to be clinically appropriate; or
  3. Whenever a change in circumstances occurs that may require a change in the Member’s CBAS benefit.
```

#### GG.1354:III.A.1.l: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.A.1.l
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.A.1.m

```
l. Children and Youth involved in child welfare and meet one or more of the following:
  i. Are under age twenty-one (21) and are currently receiving foster care in California;
  ii. Are under age twenty-one (21) and previously received foster care in California or another state within the last twelve (12) months;
  iii. Have aged out of foster care up to age twenty-six (26) (having been in foster care on their eighteenth (18th) birthday or later) in California or another state;
  iv. Are under age eighteen (18) and are eligible for and/or in California’s Adoption Assistance Program; or
  v. Are under age eighteen (18) and are currently receiving or have received services from California’s Family Maintenance program within the last twelve (12) months.
```

#### GG.1354:III.B.4.b: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.4.b
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.B.4.a

```
b. Children and youth who meet one (1) or more of the following conditions:
  i. Three (3) or more emergency department visits in a twelve (12) month period that could have been avoided with appropriate outpatient care or improved treatment adherence;
  ii. Two (2) or more unplanned hospital stays in a twelve (12) month period that could have been avoided with appropriate outpatient care or improved treatment adherence; and/or
  iii. Two (2) or more short-term SNF stays in a twelve (12) month period that could have been avoided with appropriate outpatient care or improved treatment adherence.
```

#### GG.1828:II.D: Community Based Adult Services (CBAS) Reauthorization Process, POLICY II.D
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1828_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1828:II.E

```
D. CBAS centers must convene the Multi-Disciplinary Team (MDT) and update a Member’s Individualized Plan of Care (IPC) at least every six (6) months, or as a Member’s health condition changes.
```

#### GG.1828:II.F: Community Based Adult Services (CBAS) Reauthorization Process, POLICY II.F
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1828_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1828:II.E

```
F. A Member’s IPC shall be:
  1. Developed by the CBAS center’s multidisciplinary team and signed by representatives of each discipline;
  2. A result of a collaborative process among the CBAS center, the Member, and/or Member’s Authorized Representative(s);
  3. Based on a Person-Centered Planning process; and
  4. Based on assessment or reassessment conducted no more than thirty (30) calendar days prior to the start date of the IPC. If a CBAS center submits the IPC to CalOptima Health more than thirty (30) calendar days prior to the IPC effective date, the CBAS Provider must identify any change in condition requiring the IPC amendment prior to implementation of a new IPC.
```


---

## A35 (ECM Policy Guide, Section VIII (Updated January 2026), item A35)

**Requirement:** Does the P&P state that the MCP does not impose ECM authorization requirements beyond the DHCS Population of Focus eligibility criteria, including not withholding authorization until a care plan has been completed?

**My label:** partial (also acceptable: conflict)

**My reasoning:** GG.1354 II.G.1 'no further criteria' meets the main element; the care-plan example is not named. Conflict also accepted: II.G conditions authorization on 'the Member's agreement to receive such services' (independent check).

**Latest run:** partial | vs my label: ok | earlier runs: original partial, general_v1 partial | second look in: GG.1508, GG.1500

**Latest explanation:** GG.1354 II.G.1 says ECM eligibility is based on the POF criteria and no further criteria are required, which meets the first element. No shown clause addresses withholding authorization until a care plan is completed, so that element is not met. GG.1354 section II.G would be the natural place to add an explicit statement.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | MCP does not impose ECM authorization requirements beyond the DHCS Population of Focus eligibility criteria | met |  | GG.1354:II.G | CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required. | States eligibility rests on POF criteria with no further criteria required. |
| 2 | MCP does not withhold ECM authorization until a care plan has been completed | not_met |  |  |  | No clause says authorization is not withheld pending care plan completion; the 'no further criteria' language is implied but does not mention care plans. |

**Clauses shown (17):**

#### GG.1354:II.A.3: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.3
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
3. No sooner than July 1, 2023: Children and Youth Population of Focus (POF) with eligible conditions that include:
  a. Unaccompanied Children/Youth Experiencing Homelessness;
  b. Children and Youth At Risk for Avoidable Hospital or emergency department utilization;
  c. Children and Youth with Serious Mental Health and/or SUD Needs;
  d. Children and Youth Enrolled in California Children’s Services (CCS) or CCS Whole Child Model (WCM) with Additional Needs Beyond the CCS Condition; and
  e. Children and Youth Involved in Child Welfare.
```

#### GG.1354:II.A: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
CalOptima Health shall implement ECM in phases for Populations of Focus (POF), as prescribed by the Department of Health Care Services (DHCS):
```

#### GG.1354:II.A.2: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.2
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. No sooner than January 1, 2023: For Adults Living in the Community and who are At Risk for Long Term Care (LTC) Institutionalization, and Adult Nursing Facility Residents Transitioning to the Community, as described in Section III.A.1.g-h of this Policy; and
```

#### GG.1651:III.A.3.a: Assessment and Reassessment of Organizational Providers, PROCEDURE III.A.3.a
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1651_CEO20241017_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare, PACE · found by search

```
a. CalOptima Health shall notify DHCS and submit its policies and procedures (P&Ps) for approval prior to implementation. The P&Ps must define the scope of their enrollment process if CalOptima Health does not enroll all provider types.
```

#### GG.1354:II.G: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.G
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
G. CalOptima Health shall make authorization determinations upon the basis of a Member’s need for intense comprehensive care coordination, their ability to benefit from ECM, and the Member’s agreement to receive such services.
  1. CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required.
  2. For all Members authorized to receive ECM, the initial authorization period shall be twelve (12) months, and the reauthorization period shall be six (6) months.
```

#### GG.1354:II.A.4: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.4
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
4. No sooner than January 1, 2024: Birth Equity POF (Adults and Youth) as described in Section III A.1.f. of this Policy.
```

#### GG.1356:II.A: CalAIM Enhanced Care Management Administration, POLICY II.A
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
A. CalOptima Health shall implement ECM in phases for Populations of Focus (POF), as prescribed by the Department of Health Care Services (DHCS) and in accordance with CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach.
```

#### GG.1355:III.E.2.a.iv: CalAIM Community Supports, PROCEDURE III.E.2.a.iv
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
If CalOptima Health does not offer a Community Support authorized by the previous MCP, CalOptima Health will assess the Member’s needs addressed by the Community Support and coordinate care to the necessary services, including ECM, to ensure an appropriate transition of care and to prevent the need for higher acuity services.
```

#### GG.1354:II.A.1: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.1
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.A

```
1. No sooner than January 1, 2022: For Individuals experiencing Homelessness (adults and children/youth), Individuals at Risk for Avoidable Hospitalizations or emergency department utilization (formerly adult high utilizers), Individuals with Serious Mental Illness (SMI) and/or Substance Use Disorder (SUD), and Individuals Transitioning from Incarceration;
```

#### GG.1354:II.H: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.G

```
H. CalOptima Health shall process a request for ECM in accordance with CalOptima Health Policies GG.1500: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers and GG.1508: Authorization and Processing of Referrals.
```

#### GG.1356:II.B: CalAIM Enhanced Care Management Administration, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:II.A

```
B. CalOptima Health shall select ECM Providers in accordance with ECM Provider qualifications as defined by DHCS. CalOptima Health shall develop an ECM provider network that includes:
  1. ECM Providers specializing in each of the specific POFs with an existing footprint in the communities they serve.
  2. Federally Qualified Health Centers, Community Clinics, and Community-Based Organizations for POFs for which the entity has experience and expertise.
  3. The County of Orange to serve as the ECM Provider for POFs for which the entity has experience and expertise.
  4. Specific Health Networks to serve as the ECM Provider for their assigned members for specific POFs for which the Health Network has experience and expertise.
```

#### GG.1508:II.F: Authorization and Processing of Referrals, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
F. With respect to the Whole Child Model (WCM) program, CalOptima Health and its Health Networks shall ensure compliance with applicable statutory, regulatory, and contractual requirements, as well as California Department of Health Care Services (DHCS) guidance, including, but not limited to, All Plan Letter (APL) 21-005: California Children’s Services Whole Child Model Program, or any superseding APL. Without limiting the foregoing, CalOptima Health and the Health Networks shall:
  1. Use all current and applicable California Children’s Services (CCS) Program guidelines, including CCS Program regulations, CCS Program information notices, and CCS Numbered Letters in developing criteria for use by their respective medical director or the equivalent, and other care management staff.
  2. Use evidenced-based guidelines or treatment protocols that are medically appropriate given the Member’s CCS-Eligible Condition in cases in which applicable CCS clinical guidelines do not exist.
```

#### GG.1508:III.H.4.c: Authorization and Processing of Referrals, PROCEDURE III.H.4.c
pages 12-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
c. Decisions to deny or to authorize an amount, duration, or scope less than the requested health care services shall be made by a qualified medical director with a current and unrestricted license to practice in California or other health care professional with appropriate clinical expertise in treating the condition and disease, including knowledge of Medicare and Medi-Cal coverage criteria.
  i. Only a qualified, licensed physician or other qualified health care professional, as appropriate, shall deny or authorize an amount, duration, or scope less than the requested health care services based in whole or in part on Medical Necessity for any non-behavioral healthcare services.
  ii. Only a qualified, licensed physician or appropriate behavioral healthcare practitioner as appropriate shall review and issue denials for Behavioral Health Care services for Medical Necessity or benefit coverage related to a Medi-Cal Member’s behavioral health benefits; and
  iii. Only a qualified, licensed physician or qualified, licensed clinical pharmacist shall review and approve, defer, modify or deny prior authorizations for pharmaceutical services.
```

#### GG.1508:III.E.1.h: Authorization and Processing of Referrals, PROCEDURE III.E.1.h
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
h. In the case where CalOptima Health or a Health Network and the treating Provider cannot reach an agreement concerning the Member’s care and the CalOptima Health or Health Network physician is not available for consultation, CalOptima Health or the Health Network shall give the treating Provider the opportunity to consult with a CalOptima Health or Health Network physician and the treating Provider may continue with care of the Member until a CalOptima Health or the Health Network physician is reached or one (1) of the following criteria is met:
  i. CalOptima or the Health Network physician with privileges at the treating Provider’s hospital assumes responsibility for the Member’s care;
  ii. CalOptima Health or the Health Network physician assumes responsibility for the Member’s care through transfer;
  iii. CalOptima Health or the Health Network and the treating Provider reach an agreement concerning the Member’s care; or
  iv. The Member is discharged.
```

#### GG.1500:III.D.1.d: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, PROCEDURE III.D.1.d
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
d. For a Member enrolled in the Medi-Cal program, CalOptima Health shall approve or deny a Provider’s Prior Authorization request for post-stabilization services within thirty (30) minutes after receipt of request that fully complies with Section III.D.1.b. of this policy. If CalOptima Health fails to approve or deny such request within thirty (30) minutes, Medically Necessary post-stabilization services are deemed approved.
  i. Notwithstanding Section III.D.1.c. of this Policy, pursuant to section 1300.71.4 of Title 28 of the California Code of Regulations, CalOptima Health may notify the Provider of the denial of such request prior to the commencement of the delivery or during the continuation of the delivery of post-stabilization services, provided that the disruption of such services (taking into account the time necessary to effect the Member’s transfer or discharge) does not have an adverse impact on the efficacy of such services of the Member’s medical condition.
  ii. In the case where CalOptima Health denies such request and informs the Provider of its decision to transfer the Member to another Provider, the Health Network shall effectuate the transfer of the Member as soon as possible.
```

#### GG.1500:III.D.2: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, PROCEDURE III.D.2
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
2. Medically Necessary Non-Urgent Care Following Emergency Room Exam
  a. For a Member enrolled in Medi-Cal, CalOptima Health shall approve or deny a Prior Authorization request for non-urgent care following an exam in an emergency room within thirty (30) minutes after receipt of such request from a non-contracted Provider on behalf of a Member who has received Emergency Services. If CalOptima Health does not respond to such request within the required timeframe, Medically Necessary non-urgent care is deemed approved.
```

#### GG.1500:III.D.1.e: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, PROCEDURE III.D.1.e
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
e. For a Member enrolled in the OneCare program, CalOptima Health shall approve or deny a Provider’s Prior Authorization request for post-stabilization services within sixty (60) minutes after receipt of request that fully complies with Section III.E.1.b. of this Policy. If CalOptima Health does not respond to such request within sixty (60) minutes, Medically Necessary post-stabilization services are considered approved.
```


---

## A36 (ECM Policy Guide, Section VIII (Updated January 2026), item A36)

**Requirement:** Does the P&P state that the MCP makes ECM authorization decisions as soon as possible, within five working days for routine authorizations and within 72 hours for expedited requests, per Exhibit A, Attachment 5, Provision 3 and APL 21-011?

**My label:** partial (also acceptable: conflict)

**My reasoning:** 72 hours urgent: GG.1508 III.C.3 met. Routine 5 working days: not established; GG.1508 II.D points to Attachment A (not available) and III.H.5.c's 14 days is a deemed-denial consequence, not a decision standard (independent check). Conflict still accepted as a reading.

**Latest run:** conflict | vs my label: exact | earlier runs: original conflict, general_v1 partial | second look in: GG.1508, GG.1500

**Latest explanation:** ECM requests are processed under GG.1500 and GG.1508 (per GG.1354:II.H). GG.1508 meets the 72-hour standard for urgent requests. For routine requests it allows 14 calendar days, longer than the required 5 working days. Add an ECM-specific 5-working-day routine timeframe to GG.1354 or GG.1508, and check the GG.1508 Attachment A timeframes table, which was not shown.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | ECM authorization decisions for routine requests are made as soon as possible and within five working days | conflict | yes | GG.1508:III.H.5.c | within fourteen (14) calendar days after receipt, such request shall be deemed denied by default | General clause for all Covered Services; ECM is not named, and it allows 14 calendar days for routine requests rather than 5 working days. |
| 2 | ECM authorization decisions for expedited requests are made within 72 hours | met | yes | GG.1508:III.C.3 | Such request is required to be decided within seventy-two (72) hours or as soon as the Member’s health condition requires. | General clause for urgent authorization requests; ECM is not named, but GG.1354:II.H routes ECM requests through GG.1508. |

**Clauses shown (18):**

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1356:III.A.6: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.6
pages 3-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
6. CalOptima Health shall develop and manage its network of ECM Providers to ensure adequate capacity to meet the needs of the ECM POF.
  a. CalOptima Health shall report on its ECM Provider capacity prior to implementation and on a regular basis as required by DHCS.
  b. CalOptima Health’s ECM Provider capacity shall be evaluated separately from CalOptima Health’s general network capacity.
  c. CalOptima Health shall report to DHCS sixty (60) calendar days in advance or as soon as possible on any significant change in the status of the ECM Provider capacity in accordance with CalOptima Health Policy GG.1652: DHCS Notification of Change in the Availability or Location of Covered Services.
```

#### GG.1354:II.G: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.G
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
G. CalOptima Health shall make authorization determinations upon the basis of a Member’s need for intense comprehensive care coordination, their ability to benefit from ECM, and the Member’s agreement to receive such services.
  1. CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required.
  2. For all Members authorized to receive ECM, the initial authorization period shall be twelve (12) months, and the reauthorization period shall be six (6) months.
```

#### GG.1401:III.C.5: Physician Administered Drug (PAD) Prior Authorization Process, PROCEDURE III.C.5
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1401_CEO20240509_no attachments.pdf · revised 2024-03-01 · applies to Medi-Cal · found by search

```
5. In the event that all information reasonably necessary to make a determination was not received within the initial seventy-two (72) hours for expedited requests and fourteen (14) calendar days for standard requests, CalOptima Health may extend the timeframe of an authorization request once, for an additional fourteen (14) calendar days, if the Member or the Provider requested for an extension, or CalOptima Health can provide justification upon request by the Department of Health Care Services (DHCS) the need for additional information and how it is in the Member’s interest. If the extension was not requested by the Member, CalOptima Health shall make reasonable efforts to give the Member and Prescribing Provider oral notice of the delay.
```

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```

#### GG.1354:II.I: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.I
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
I. CalOptima Health shall provide notification of an ECM authorization decision to the requesting Provider and Member in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
```

#### GG.1356:II.E: CalAIM Enhanced Care Management Administration, POLICY II.E
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall authorize ECM services to be delivered by a Member’s assigned ECM Provider:
  1. No sooner than January 1, 2023, CalOptima Health shall be responsible for authorizing Enhanced Care Management (ECM) services for CalOptima Health Members through a centralized system.
  2. CalOptima Health and ECM Providers shall ensure:
    a. Member information is exchanged daily through a secured process; and
    b. Eligible Members are authorized ECM services timely and appropriately.
```

#### GG.1401:II.C: Physician Administered Drug (PAD) Prior Authorization Process, POLICY II.C
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1401_CEO20240509_no attachments.pdf · revised 2024-03-01 · applies to Medi-Cal · found by search

```
C. CalOptima Health shall provide a written response of approve, modify, defer for Medical Necessity information from the Provider, or deny to an authorization within twenty-four (24) hours of receipt of an expedited (preservice or concurrent) or standard request and thirty (30) calendar days for a retrospective request to the Provider.
```

#### GG.1356:III.A.5: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.5
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.6

```
5. ECM Providers shall provide a weekly return file to CalOptima Health via secure FTP site with record of outreach efforts, enrollment and referrals, and other reportable data, as appropriate and in accordance with CalOptima Health Policy HH.2003: Health Network and Delegated Entity Reporting.
```

#### GG.1356:III.B: CalAIM Enhanced Care Management Administration, PROCEDURE III.B
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.6

```
B. CalOptima Health shall provide, at a minimum, the following information to all ECM Providers:
  1. Member assignment files, which include a listing of Medi-Cal Members authorized for ECM and assigned to the ECM Provider; in accordance with CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach;
  2. Historical encounters/claims data for assigned Members;
  3. ADT feed data within twenty-four (24) hours of admission, transfer, or discharge (if an ADT feed is available);
  4. Physical, behavioral and administrative information, and information indicating Member Social Drivers of Health (SDOH) needs, as specified on previously submitted claims, encounters, or identified through other data sources (e.g., HMIS) for assigned Members; and
  5. Reports of performance on quality measures and/or metrics, as
```

#### GG.1354:II.H: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.G

```
H. CalOptima Health shall process a request for ECM in accordance with CalOptima Health Policies GG.1500: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers and GG.1508: Authorization and Processing of Referrals.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1508:III.H.5.c: Authorization and Processing of Referrals, PROCEDURE III.H.5.c
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
c. For routine (non-urgent) authorization requests, if CalOptima Health or a Health Network does not take action by approving, denying, deferring, or modifying services, on a written request for Prior Authorization of Covered Services within fourteen (14) calendar days after receipt, such request shall be deemed denied by default and a notification of denial for the requested service shall be sent to the Provider and Member in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
```

#### GG.1508:III.C.3: Authorization and Processing of Referrals, PROCEDURE III.C.3
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
3. An Urgent Authorization Request may be submitted if a routine authorization timeframe will be detrimental to a Member’s life or health, jeopardize the Member’s ability to regain maximum function, or may result in loss of life, limb, or other major body function. Such request is required to be decided within seventy-two (72) hours or as soon as the Member’s health condition requires.
```

#### GG.1508:II.D: Authorization and Processing of Referrals, POLICY II.D
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1508_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1508

```
D. CalOptima Health and its Health Networks shall follow the applicable Timeframes for Decisions and Notifications Table, as set forth in Attachments A and B of this Policy, for all requested services, whether in- or out-of-network, as well as CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
```

#### GG.1500:III.C.5: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, PROCEDURE III.C.5
pages 4-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
5. A contracted hospital shall notify CalOptima Health of a Member’s inpatient admission within twenty-four (24) hours of the admission.
  a. All initial requests for an inpatient stay will be acknowledged within twenty-four (24) hours of receipt of the request by providing a CalOptima Health tracking number to the facility.
    i. A decision will be made on an initial request within seventy-two (72) hours of receipt of the request.
    ii. CalOptima Health may extend this time frame by up to fourteen (14) calendar days, under the following condition:
      a. Additional supporting clinical information is needed.
  b. Concurrent clinical review shall continue throughout the inpatient stay.
    i. If additional days are required a subsequent decision shall be made within seventy-two (72) hours of request or last covered day.
    ii. CalOptima Health may extend this time frame by up to fourteen (14) calendar days, under the following condition:
      a. Additional supporting clinical information is needed.
  c. CalOptima Health staff shall assist the hospital with timely Discharge Planning to facilitate transition for CalOptima Health Direct Members to the most appropriate level of care following facility discharge.
```

#### GG.1500:II.A.2: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, POLICY II.A.2
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
2. A Provider or Practitioner may request retrospective authorization review for Covered Services rendered to a Member when extenuating circumstances prevent the Provider’s or Practitioner’s ability to obtain a Prior Authorization request.
  a. One of the following conditions apply:
    i. The Member has Other Health Coverage (OHC); or
    ii. The Member’s medical condition is such that the Provider or Practitioner is unable to verify the Member’s eligibility for Medi-Cal or OneCare, as applicable, and CalOptima Health eligibility at the time of service.
  b. Retrospective submission timeframe:
    i. For a OneCare Member as long as such request is made within sixty (60) calendar days after the initial date of service.
    ii. For a Medi-Cal Member as long as such request is made within a reasonable established time limit, not to exceed three- hundred and sixty-five (365) calendar days from the date of service.
```

#### GG.1500:III.E: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers, PROCEDURE III.E
pages 7-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1500_CEO20241122_v20241101.pdf · revised 2024-11-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1500

```
E. Retrospective Authorization
  1. A Provider or Practitioner may request retrospective authorization for Covered Services rendered to a Member by submitting the following to CalOptima Health’s UM Department:
    a. Fully completed ARF;
    b. Evidence of OHC payment or denial, if applicable;
    c. Facility services:
      i. Itemized bill;
      ii. History and physical;
      iii. Discharge summary;
      iv. Progress notes;
      v. Physician’s orders;
      vi. Operative report;
      vii. Emergency Department report, if applicable; and
      viii. Outpatient procedure report, if applicable.
    d. Outpatient professional services;
    e. Diagnosis related to services provided;
    f. Current Procedural Technology (CPT)/ Healthcare Common Procedure Coding System (HCPCS) codes;
    g. Medical justification;
    h. Progress notes; and
    i. Procedure report.
  2. CalOptima Health shall process a request for retrospective authorization within thirty (30) calendar days from receipt of the information that is reasonably necessary to make a determination in accordance with CalOptima Health Policy GG.1508: Authorization and Processing of Referrals (Attachment A).
```


---

## A38 (ECM Policy Guide, Section VIII (Updated January 2026), item A38)

**Requirement:** Does the P&P state that when ECM is not authorized, the MCP informs the Member and the requesting individual or entity of the Member's right to appeal and the appeals process through the NOA process per Exhibit A, Attachment 13, Provision 8, Attachment 14, and APL 21-011?

**My label:** partial (also acceptable: covered)

**My reasoning:** GG.1354 II.I / III.F.3: notify of denial per GG.1507; GG.1353 II.F: appeal rights exist. Informing of appeal rights in the notice is not stated in the clauses.

**Latest run:** partial | vs my label: exact | earlier runs: original partial, general_v1 covered | second look in: GG.1507, GG.1510

**Latest explanation:** The policies require the NOA to tell the Member of the right to appeal, and GG.1507 includes a Your Rights attachment explaining the appeal process, which applies to ECM denials through GG.1354. However, no shown clause says the requesting individual or entity is informed of appeal rights and process, so this is only partly covered. GG.1354 (ECM Eligibility and Outreach) would be the natural place to add that statement explicitly.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | When ECM is not authorized (denied), the plan informs the Member of the right to appeal and the appeals process through the NOA process | met | yes | GG.1507:III.A.2 | The NOA and Coverage Decision Letter shall inform a Member of the Member’s right to file for an Appeal for services covered by Medi-Cal, or an Independent Review for services covered by Medicare, upon receiving a notification of denial, delay, modification, reduction, suspension, or termination of Covered Services. | General clause for all Covered Services; ECM is not named, but the NOA must inform the Member of appeal rights on denial, and GG.1507:III.A.3.f adds an explanation of the appeal process. |
| 2 | The plan also informs the requesting individual or entity (e.g., the Provider or referring entity) of the right to appeal and the appeals process | not_met |  |  |  | GG.1354 requires notice to the requesting Provider, but only by reference to GG.1507, and no shown clause states that the requesting individual or entity is told of appeal rights and process; the requesting entity could also be a CBO or other non-Provider. |

**Clauses shown (17):**

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1354:II.I: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.I
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
I. CalOptima Health shall provide notification of an ECM authorization decision to the requesting Provider and Member in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
```

#### GG.1354:II.G: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.G
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
G. CalOptima Health shall make authorization determinations upon the basis of a Member’s need for intense comprehensive care coordination, their ability to benefit from ECM, and the Member’s agreement to receive such services.
  1. CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required.
  2. For all Members authorized to receive ECM, the initial authorization period shall be twelve (12) months, and the reauthorization period shall be six (6) months.
```

#### GG.1401:II.I: Physician Administered Drug (PAD) Prior Authorization Process, POLICY II.I
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1401_CEO20240509_no attachments.pdf · revised 2024-03-01 · applies to Medi-Cal · found by search

```
I. If CalOptima Health fails to issue a NOA for Prior Authorization requests within the required time frame, it shall be considered a denial and shall constitute an Adverse Benefit Determination. The Member shall have the right to request an Appeal in accordance with CalOptima Health Policy GG.1510 Member Appeal Process.
```

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1354:III.B.4: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.B.4
pages 10-10 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
CalOptima Health shall identify Members eligible in the high utilizer POF through claims or encounter data as follows:
```

#### GG.1510:II.M: Member Appeal Process, POLICY II.M
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by search

```
M. A NABD/ NOA sent by CalOptima Health or a Health Network notifying a Provider or a Member of a CalOptima Health or Health Network decision to delay, deny, modify, or recommend an alternative option to a requested service, shall inform a Member of their right to file an Appeal within sixty (60) calendar days of the date of the NABD/NOA.
```

#### GG.1354:II.H: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.I

```
H. CalOptima Health shall process a request for ECM in accordance with CalOptima Health Policies GG.1500: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers and GG.1508: Authorization and Processing of Referrals.
```

#### GG.1354:II.F: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.G

```
F. CalOptima Health shall allow a Member and/or a family member, guardian, Authorized Representative, caregiver, a Member’s authorized support person, ECM Providers, Community Supports Providers, other Providers, and community-based organizations (CBOs) and/or external entity to request ECM on the Member’s behalf and shall accept referrals as provided in Section III.E. of this Policy.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1507:III.A.3.f: Notification Requirements for Covered Services Requiring Prior Authorization, PROCEDURE III.A.3.f
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
f. Include a “Your Rights” attachment that contains general information regarding the Member and Prescriber Practitioner’s or PCP’s standard and expedited Appeal rights, an explanation of the Appeal process, and instructions on how to submit an Appeal, an explanation and instructions for the State Hearing process, and the right and how to request continuation of Covered Services, along with the nondiscrimination notice and language assistance taglines;
```

#### GG.1507:III.B.1: Notification Requirements for Covered Services Requiring Prior Authorization, PROCEDURE III.B.1
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
1. If CalOptima Health or a Health Network terminates an authorization for an ongoing service, the Member has a right to request continuation of benefits for Medi-Cal Covered Services by filing an Appeal within ten (10) calendar days after the date of the mailing of the NOA or Coverage Decision Letter, as applicable, or the last date on which services were authorized under the immediately preceding authorization, whichever is later, in accordance with CalOptima Health Policy GG.1510: Appeal Process.
```

#### GG.1507:III.A.2: Notification Requirements for Covered Services Requiring Prior Authorization, PROCEDURE III.A.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
2. The NOA and Coverage Decision Letter shall inform a Member of the Member’s right to file for an Appeal for services covered by Medi-Cal, or an Independent Review for services covered by Medicare, upon receiving a notification of denial, delay, modification, reduction, suspension, or termination of Covered Services.
```

#### GG.1510:II.U: Member Appeal Process, POLICY II.U
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
U. The Member has the right to request an Appeal in the event CalOptima Health or a Health Network fails to issue a NABD/NOA within the required time frame, which shall be considered a denial and therefore constitutes an Adverse Benefit Determination.
```

#### GG.1510:II.Q: Member Appeal Process, POLICY II.Q
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
Q. A Provider, with the Member’s written consent, may request an Appeal on behalf of the Member, for services rendered to that CalOptima Health Member, by submitting a written request to CalOptima Health within sixty (60) calendar days from the date of the NABD/NOA from CalOptima Health or a Health Network, in accordance with the provisions of this Policy.
```

#### GG.1510:III.D.5.c: Member Appeal Process, PROCEDURE III.D.5.c
pages 11-11 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by look_in via GG.1510

```
c. If CalOptima Health does not completely overturn the decision, such written notice shall include information regarding the name and title of the person making the decision, how the Member or Provider may obtain, upon request, copies of the Appeal file documentation or criteria used to make the Appeal decision; the right to continue to receive benefits pending a State Hearing, and the Member’s right to request a standard or expedited State Hearing, in accordance with CalOptima Health Policy HH.1108: State Hearing Process and Procedures and the Member’s right to have a representative act on their behalf when they appeal.
```


---

## A40 (ECM Policy Guide, Section VIII (Updated January 2026), item A40)

**Requirement:** Does the P&P state that the MCP informs Members that ECM has been authorized using its standard notice process per Exhibit A, Attachment 13, Provision 8 and APL 21-011?

**My label:** covered

**My reasoning:** GG.1354 II.I: notify Provider and Member of the authorization decision per GG.1507.

**Latest run:** not_covered | vs my label: WRONG | earlier runs: original covered, general_v1 covered | second look in: GG.1507

**Latest explanation:** GG.1354 says CalOptima Health notifies the Member of ECM authorization decisions in accordance with GG.1507. GG.1507 describes the Notice of Action, which the definitions tie to Adverse Benefit Determinations, and no clause says approvals are communicated through the standard notice process or cites APL 21-011. The natural place to add this is GG.1354 (II.I or III.F.3) or GG.1507, stating that Members are informed of an ECM approval through the standard notice process.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The MCP informs Members that ECM has been authorized, using its standard notice process (per Exhibit A, Attachment 13, Provision 8 and APL 21-011) | not_met |  |  |  | GG.1354:II.I and III.F.3 point to GG.1507 for ECM authorization decision notices, and GG.1507 describes the Notice of Action for adverse determinations; no clause states that the standard notice process is used to tell Members an ECM authorization was approved, and the clause saying the ECM Provider calls the Member is not the plan's standard notice. |

**Clauses shown (14):**

#### GG.1356:III.G.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
In the case where a State level enrollment pathway exists for the ECM Provider, CalOptima Health shall verify that the ECM Provider is enrolled as a Medi-Cal provider, pursuant to relevant DHCS All Plan Letters (APLs), including APL 19-004: Provider Credentialing/Recredentialing and Screening/Enrollment. CalOptima Health shall also credential the ECM Provider in accordance with CalOptima Health Policies GG.1650: Credentialing and Recredentialing of Practitioners and GG.1651: Assessment and Re- Assessment of Organizational Providers.
```

#### GG.1356:III.G.2.a: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.2.a
pages 6-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
a. If no Medi-Cal/Medicaid enrollment pathway exists, CalOptima Health shall verify the qualifications of the provider or provider organization to ensure they meet the standards and capabilities to be an ECM Provider in accordance with CalOptima Health Policies GG.1619: Delegation Oversight and HH.2021: Exclusion and Preclusion Monitoring. CalOptima Health shall also consider the following factors as part of CalOptima Health’s process for vetting the qualifications and experience of ECM Providers:
  i. Ability to receive referrals from CalOptima Health and Health Networks for ECM;
  ii. Sufficient experience to provide services similar to ECM for POF;
  iii. Ability to submit claims or invoices for ECM using standardized protocols;
  iv. Business licensing that meets industry standards;
  v. Capability to comply with all reporting and oversight requirements;
  vi. History of fraud, waste, and/or abuse;
  vii. Recent history of criminal activity, including a history of criminal activities that endanger Members and/or their families; and
  viii. History of liability claims against the ECM Provider.
```

#### GG.1356:II.E: CalAIM Enhanced Care Management Administration, POLICY II.E
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall authorize ECM services to be delivered by a Member’s assigned ECM Provider:
  1. No sooner than January 1, 2023, CalOptima Health shall be responsible for authorizing Enhanced Care Management (ECM) services for CalOptima Health Members through a centralized system.
  2. CalOptima Health and ECM Providers shall ensure:
    a. Member information is exchanged daily through a secured process; and
    b. Eligible Members are authorized ECM services timely and appropriately.
```

#### HH.3020:III.C.2.a: Reporting and Providing Notice of Security Incidents, Breaches of Unsecured PHI/PII or other Unauthorized Use or Disclosure of PHI/PII, PROCEDURE III.C.2.a
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3020_CEO20241119_v20241107.pdf · revised 2024-11-07 · applies to Medi-Cal, OneCare, PACE · found by search

```
CalOptima Health shall send written notification by first-class mail to the Member at the last known address. CalOptima Health may send written notification by electronic mail if the Member has agreed to receive notice by electronic mail and such agreement has not been withdrawn. CalOptima Health may provide notification in one (1) or more mailings as information is available.
```

#### GG.1356:II.P: CalAIM Enhanced Care Management Administration, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
P. ECM Providers shall submit data, including but not limited to information described in this Policy, to CalOptima Health including both standard and ad-hoc reporting to meet regulatory requirements as prescribed by CalOptima Health.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1354:II.I: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.I
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
I. CalOptima Health shall provide notification of an ECM authorization decision to the requesting Provider and Member in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
```

#### GG.1510:III.C.4.c: Member Appeal Process, PROCEDURE III.C.4.c
pages 9-9 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1510_20250214.pdf · revised 2025-02-01 · applies to Medi-Cal · found by search

```
c. If CalOptima Health does not completely overturn the denial, such written notice shall include information including: the title, qualification and specialty of the person making the decision, how the Member or Provider may obtain copies of the Appeal file documentation or criteria used to make the Appeal decision, the Member’s right to request a standard or expedited State Hearing, in accordance with CalOptima Health Policy HH.1108: State Hearing Process and Procedures, and the Member’s right to have a representative act on their behalf for an Appeal.
```

#### GG.1356:III.G.1.k: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.1.k
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2

```
k. Maintain processes for sharing ECM Member care plans with other Providers and organizations involved in each ECM Member’s care, as appropriate.
```

#### GG.1356:III.G.3: CalAIM Enhanced Care Management Administration, PROCEDURE III.G.3
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.G.2.a

```
3. CalOptima Health shall, through its oversight activities, hold ECM Providers accountable for all ECM requirements contained in CalOptima Health’s Medi-Cal ECM Contract Amendment with the DHCS, associated guidance, and CalOptima Health’s Model of Care.
```

#### HH.3020:III.C.2.a.i: Reporting and Providing Notice of Security Incidents, Breaches of Unsecured PHI/PII or other Unauthorized Use or Disclosure of PHI/PII, PROCEDURE III.C.2.a.i
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\HH\HH.3020_CEO20241119_v20241107.pdf · revised 2024-11-07 · applies to Medi-Cal, OneCare, PACE · found by neighbour via HH.3020:III.C.2.a

```
i. If the Member is deceased, CalOptima Health shall provide written notification by first- class mail to either the next of kin, or personal representative of the Member, if contact information is known.
```

#### GG.1507:III.A.3.f: Notification Requirements for Covered Services Requiring Prior Authorization, PROCEDURE III.A.3.f
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
f. Include a “Your Rights” attachment that contains general information regarding the Member and Prescriber Practitioner’s or PCP’s standard and expedited Appeal rights, an explanation of the Appeal process, and instructions on how to submit an Appeal, an explanation and instructions for the State Hearing process, and the right and how to request continuation of Covered Services, along with the nondiscrimination notice and language assistance taglines;
```

#### GG.1507:II.E: Notification Requirements for Covered Services Requiring Prior Authorization, POLICY II.E
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
E. CalOptima Health or a Health Network shall notify a Member, the Member’s Authorized Representative, Prescribing Practitioner, and PCP, as appropriate, with a written Notice of Action (NOA), applicable for Medi-Cal Members; or Coverage Decision Letter applicable to OneCare Members.
```

#### GG.1507:II.D: Notification Requirements for Covered Services Requiring Prior Authorization, POLICY II.D
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1507_CEO20240515.pdf · revised 2024-05-01 · applies to Medi-Cal, OneCare · found by look_in via GG.1507

```
D. CalOptima Health or a Health Network may not deny, reduce, suspend, or terminate services or treatments without providing adequate notice within applicable legal timeframes.
  1. CalOptima Health or a Health Network must calculate the deadline for a Member with a visual impairment or other disabilities requiring the provision of written materials in alternative formats, to take action from the date of adequate notice, including all deadlines for Appeals, and Aid Paid Pending.
  2. Should CalOptima Health or the Health Network fail to provide adequate notice to a Member with a visual impairment or other disabilities requiring the provision of written materials in alternative formats, within applicable federal or state timeframes, and in accordance with CalOptima Health Policies: DD.2002: Cultural and Linguistic Services, and MA.4002: Cultural and Linguistic Services, then the Member is deemed to have exhausted CalOptima Health’s internal Appeal process, and may immediately request a State Hearing, in accordance with CalOptima Health Policy HH.1108: State Hearings Process and Procedures. CalOptima Health and its Health Networks are prohibited from requesting dismissal of a state hearing on the basis of failure to exhaust the CalOptima Health and its Health Networks internal appeal processes in such cases.
```


---

## A2 (ECM Policy Guide, Section VIII (Updated January 2026), item A2)

**Requirement:** Does the P&P state that, effective January 1, 2025, the MCP operationalizes the DHCS ECM Referral Standards for referrals from ECM Providers, healthcare providers, community partners and other entities, including updating existing ECM referral forms to align with the guidance?

**My label:** not_covered

**My reasoning:** ECM Referral Standards are not mentioned anywhere.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered | second look in: GG.1354

**Latest explanation:** The policies say CalOptima Health accepts ECM referrals by fax, email or other electronic means and posts an ECM Referral form on its website. Nothing states that it operationalizes the DHCS ECM Referral Standards from January 1, 2025, or that the referral form was updated to align with them. The natural place to add this is GG.1354 (ECM Eligibility and Outreach), section III.F.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Effective January 1, 2025, the MCP operationalizes the DHCS ECM Referral Standards for referrals from ECM Providers, healthcare providers, community partners and other entities | not_met |  |  |  | No clause mentions the DHCS ECM Referral Standards or states that CalOptima Health operationalizes them effective January 1, 2025; GG.1354:III.F only describes accepting referrals and making a form available. |
| 2 | Existing ECM referral forms are updated to align with the DHCS guidance | not_met |  |  |  | GG.1354:III.F.1 says an ECM Referral form is available on the website but does not say it was updated to align with DHCS referral standards. |

**Clauses shown (15):**

#### GG.1356:III.H: CalAIM Enhanced Care Management Administration, PROCEDURE III.H
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
H. CalOptima Health shall submit the following data and reports to DHCS to support DHCS’ oversight of ECM:
  1. Encounter data:
    a. CalOptima Health shall submit all ECM Encounters to DHCS using national standard specifications and code sets to be defined by DHCS, regardless of whether services were provided directly or by a delegate or vendor.
    b. In the event the ECM Provider is unable to submit ECM Encounters to CalOptima Health using the national standard specifications and code sets to be defined by DHCS, CalOptima Health shall be responsible for converting ECM Provider’s Encounter information into the national standard specifications and code sets, for submission to DHCS.
  2. Supplemental reports:
    a. CalOptima Health shall submit ECM supplemental reports, including quarterly implementation monitoring reports, on a schedule and in a format to be defined by DHCS.
```

#### GG.1356:II.E: CalAIM Enhanced Care Management Administration, POLICY II.E
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall authorize ECM services to be delivered by a Member’s assigned ECM Provider:
  1. No sooner than January 1, 2023, CalOptima Health shall be responsible for authorizing Enhanced Care Management (ECM) services for CalOptima Health Members through a centralized system.
  2. CalOptima Health and ECM Providers shall ensure:
    a. Member information is exchanged daily through a secured process; and
    b. Eligible Members are authorized ECM services timely and appropriately.
```

#### GG.1356:III.A.6: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.6
pages 3-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
6. CalOptima Health shall develop and manage its network of ECM Providers to ensure adequate capacity to meet the needs of the ECM POF.
  a. CalOptima Health shall report on its ECM Provider capacity prior to implementation and on a regular basis as required by DHCS.
  b. CalOptima Health’s ECM Provider capacity shall be evaluated separately from CalOptima Health’s general network capacity.
  c. CalOptima Health shall report to DHCS sixty (60) calendar days in advance or as soon as possible on any significant change in the status of the ECM Provider capacity in accordance with CalOptima Health Policy GG.1652: DHCS Notification of Change in the Availability or Location of Covered Services.
```

#### GG.1830:III.G.5: In-Home Supportive Services (IHSS) Referral Coordination Process, PROCEDURE III.G.5
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1830_CEO20241113_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by search

```
5. Referrals:
  a. CalOptima Health shall work collaboratively with SSA to ensure that Members are referred to SSA for IHSS and/or CalOptima Health for the appropriate services; and
  b. By January 1, 2025, CalOptima Health and SSA shall develop a process to implement closed loop referrals to applicable community supports, Enhanced Care Management (ECM) benefits and/or community-based resources, in accordance with the CalAIM Population Health Policy Guide.
```

#### FF.4002:II.A: Special Payments: Enhanced Care Management Supplemental Payment, POLICY II.A
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.4002_CEO20240808_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
A. Effective for dates of service on or after January 1, 2022, CalOptima Health shall make an ECM supplemental payment to an ECM Provider at rates set forth in the Contract for Health Care Services, in accordance with the terms and conditions of this policy.
```

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1356:II.B: CalAIM Enhanced Care Management Administration, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
B. CalOptima Health shall select ECM Providers in accordance with ECM Provider qualifications as defined by DHCS. CalOptima Health shall develop an ECM provider network that includes:
  1. ECM Providers specializing in each of the specific POFs with an existing footprint in the communities they serve.
  2. Federally Qualified Health Centers, Community Clinics, and Community-Based Organizations for POFs for which the entity has experience and expertise.
  3. The County of Orange to serve as the ECM Provider for POFs for which the entity has experience and expertise.
  4. Specific Health Networks to serve as the ECM Provider for their assigned members for specific POFs for which the Health Network has experience and expertise.
```

#### GG.1667:III.F.2: CalAIM Population Health Management Program, PROCEDURE III.F.2
pages 10-11 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1667_CEO20240822_v20240701.pdf · revised 2024-07-01 · applies to Medi-Cal · found by search

```
2. By January 1, 2025, CalOptima Health will establish relationships and processes to conduct closed loop referrals.
  i. These processes will coordinate and refer Members to at least the following community resources and follow up to ensure services were rendered:
    a. ECM;
    b. Community Supports;
    c. Services provided by CHWs, peer counselors, and local community organizations;
    d. Dental Providers;
    e. California Children’s Services (CCS);
    f. Developmental Services (DD);
    g. CalFresh;
    h. Special Supplemental Nutrition Program for Women, Infants, and Children (WIC) Providers;
    i. County social service agencies and waiver agencies for IHSS and other home and community-based services (HCBS);
    j. Specialty mental health services to ensure Members receive timely mental health services (in the Health Network, county Mental Health Plan (MHP) network, or Medi-Cal FFS delivery system) without delay regardless of where they initially seek care, in accordance with DHCS APL 22-005: No Wrong Door For Mental Health Services Policy; and
    k. The appropriate delivery system for SUD services (in DMC or DMC-ODS).
  b. By January 1, 2025, CalOptima Health will coordinate warm handoffs with local health agencies and other public benefits programs including, but not limited to:
  i. Orange County Health Care Agency
  ii. CalFresh
  iii. CalWORKs
  iv. Early Start
  v. Supplemental Security Income.
```

#### GG.1356:II.F: CalAIM Enhanced Care Management Administration, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:II.E

```
F. CalOptima Health shall ensure Members do not face disruption in ECM services as a result of DHCS contract changes with Medi-Cal Managed Care Plans (MCP) referred to as the MCP transition.
  1. CalOptima Health shall coordinate Continuity of Care for MCP transition Members receiving Enhanced Care Management services:
    a. Previous MCP authorization for ECM services shall be honored for the timeframe originally authorized, regardless of whether Members are actively receiving ECM.
    b. CalOptima Health shall assign to existing ECM Provider when the Provider is part of its network, agrees to join its network, or participates under the Continuity of Care.
```

#### GG.1356:III.A.5: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.5
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.6

```
5. ECM Providers shall provide a weekly return file to CalOptima Health via secure FTP site with record of outreach efforts, enrollment and referrals, and other reportable data, as appropriate and in accordance with CalOptima Health Policy HH.2003: Health Network and Delegated Entity Reporting.
```

#### GG.1830:III.G.6: In-Home Supportive Services (IHSS) Referral Coordination Process, PROCEDURE III.G.6
pages 4-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1830_CEO20241113_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal, OneCare · found by neighbour via GG.1830:III.G.5

```
6. Care Coordination:
  a. CalOptima Health and county IHSS shall share information per this policy to ensure there is no duplication of services for Members enrolled in ECM, Community Supports, and other covered services through IHSS and that services are provided in a coordinated, complementary way. IHSS eligibility does not categorically preclude eligibility for ECM and Community Supports.
  b. CalOptima Health shall ensure the continuation of basic Population Health Management and care coordination of all Medi-Cal benefits to be provided or arranged for by CalOptima Health while Members receive IHSS in accordance with CalOptima Health Policies GG.1667: CalAIM Population Health Management Program,GG.1301: Comprehensive Care Management Process, and MA.6009: Care Management and Coordination Process.
  c. CalOptima Health shall outreach and coordinate with county IHSS, and to the extent possible the Member and IHSS provider, for Members identified by DHCS as receiving IHSS.
  d. CalOptima Health shall assess Members transferring from one care setting or level of care to another, such as from hospital or nursing facility to home or community and make IHSS referral as appropriate as a part of transitional care services.
```

#### FF.4002:II.B: Special Payments: Enhanced Care Management Supplemental Payment, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.4002_CEO20240808_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via FF.4002:II.A

```
B. CalOptima Health shall issue an ECM supplemental payment when all the following conditions are met:
  1. Member is identified as an ECM-eligible Member in accordance with CalOptima Health Policy GG.1354: CalAIM Enhanced Care Management - Eligibility and Outreach;
  2. CalOptima Health has authorized the ECM services; and
  3. ECM services are billed and reported to CalOptima Health in accordance with Section III.A. of this policy, consistent with the most recent state or regulatory guidance and using the national standard specifications and code sets, as defined by DHCS.
```

#### GG.1354:II.A.2: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.2
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1354

```
2. No sooner than January 1, 2023: For Adults Living in the Community and who are At Risk for Long Term Care (LTC) Institutionalization, and Adult Nursing Facility Residents Transitioning to the Community, as described in Section III.A.1.g-h of this Policy; and
```

#### GG.1354:II.A.4: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.A.4
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1354

```
4. No sooner than January 1, 2024: Birth Equity POF (Adults and Youth) as described in Section III A.1.f. of this Policy.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1354

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```


---

## A15 (ECM Policy Guide, Section VIII (Updated January 2026), item A15)

**Requirement:** Does the P&P state that the MCP trains call center staff on ECM so they can either complete an ECM referral or efficiently route callers to MCP staff who can support completing a referral?

**My label:** not_covered

**My reasoning:** GG.1356 III.E only names Customer Service as a contact; no call-center training.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered | second look in: EE.1103

**Latest explanation:** The policies require ECM training for ECM Providers and their care management staff, and call center training on Continuity of Care, but none requires training call center staff on ECM referrals or routing callers. The natural place to add this is GG.1356 (ECM Administration), Section III.F or III.E, possibly with a cross-reference in EE.1103.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The MCP trains call center staff on ECM so they can complete an ECM referral or efficiently route callers to staff who can support completing a referral | not_met |  |  |  | ECM training clauses cover ECM Providers and care management staff only; GG.1325:II.Q covers call center training on Continuity of Care, not ECM, and GG.1356:III.E only mentions Customer Service staff as a communication channel without requiring training. |

**Clauses shown (13):**

#### GG.1356:III.F: CalAIM Enhanced Care Management Administration, PROCEDURE III.F
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. In addition to network Provider training requirements described in CalOptima Health’s Medi-Cal Contract with DHCS, CalOptima Health will provide the ECM training described below to ECM Providers including through in-person sessions, webinars, and/or calls, as necessary:
  1. ECM program overview, including the care plan, care coordination, and care transition requirements for ECM as well as available community resources and referrals and operational and focused trainings.
  2. Training on the CalAIM POF, Social Determinants of Health, trauma informed care, health literacy, culturally competent communication, and data sharing requirements.
  3. ECM Providers and LCM will be trained in person-centered planning for Members, including those with long-term services and supports.
```

#### GG.1356:II.H: CalAIM Enhanced Care Management Administration, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
H. CalOptima Health shall educate Providers about ECM services, eligibility criteria, and how to request these services for Members.
  1. CalOptima Health shall provide training prior to ECM implementation and ongoing training and technical assistance to participating ECM Provider care management staff pursuant to Section III.F. of this Policy and in accordance with CalOptima Health Policy EE.1103: Provider Education and Training.
```

#### GG.1356:III.E: CalAIM Enhanced Care Management Administration, PROCEDURE III.E
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall inform Members, their family member(s), guardian, caregiver, and/or a Member’s authorized support person(s) about the referral process, including how to submit a request for ECM, through the CalOptima Health website, Member orientation presentations, and communication with CalOptima Health representatives (e.g., Customer Service staff, case management staff).
```

#### GG.1325:II.Q: Continuity of Care for Members Transitioning into CalOptima Health Services, POLICY II.Q
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1325_CEO20250306_v20250301.pdf · revised 2025-03-01 · applies to Medi-Cal · found by search

```
Q. CalOptima Health or a Health Network shall provide training to call center staff who come into regular contact with Members about the Continuity of Care requests and protections.
```

#### GG.1356:III.A.5: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.5
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
5. ECM Providers shall provide a weekly return file to CalOptima Health via secure FTP site with record of outreach efforts, enrollment and referrals, and other reportable data, as appropriate and in accordance with CalOptima Health Policy HH.2003: Health Network and Delegated Entity Reporting.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1356:II.B: CalAIM Enhanced Care Management Administration, POLICY II.B
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
B. CalOptima Health shall select ECM Providers in accordance with ECM Provider qualifications as defined by DHCS. CalOptima Health shall develop an ECM provider network that includes:
  1. ECM Providers specializing in each of the specific POFs with an existing footprint in the communities they serve.
  2. Federally Qualified Health Centers, Community Clinics, and Community-Based Organizations for POFs for which the entity has experience and expertise.
  3. The County of Orange to serve as the ECM Provider for POFs for which the entity has experience and expertise.
  4. Specific Health Networks to serve as the ECM Provider for their assigned members for specific POFs for which the Health Network has experience and expertise.
```

#### GG.1355:III.C: CalAIM Community Supports, PROCEDURE III.C
pages 5-5 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1355_CEO20240924_v20240901.pdf · revised 2024-09-01 · applies to Medi-Cal, OneCare · found by search

```
C. Provider Training
  1. In addition to network Provider training requirements described in CalOptima Health’s Medi- Cal Contract with DHCS, CalOptima Health will provide the CalOptima Health Community Supports training described below to Community Supports Providers, including through in-person sessions, webinars, and/or calls, as necessary:
    a. CalOptima Health Community Supports program overview, Community Supports Provider role, community resources and referrals, as well as operational and topic-specific trainings.
    b. Special populations, Social Determinants of Health, trauma-informed care, health literacy, data-sharing and reporting requirements will also be covered.
```

#### GG.1356:III.D: CalAIM Enhanced Care Management Administration, PROCEDURE III.D
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.E

```
D. CalOptima Health shall inform CalOptima Health network Providers and community-based organizations about the referral process and the CalOptima Health ECM Referral form, through the CalOptima Health website, the CalOptima Health Provider Manual, Provider newsletters, the Health Network Forum, CalOptima Health community announcements, other educational materials, as well as through community events and other regularly scheduled CalOptima Health stakeholder forums.
```

#### GG.1356:III.A.6: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.6
pages 3-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.5

```
6. CalOptima Health shall develop and manage its network of ECM Providers to ensure adequate capacity to meet the needs of the ECM POF.
  a. CalOptima Health shall report on its ECM Provider capacity prior to implementation and on a regular basis as required by DHCS.
  b. CalOptima Health’s ECM Provider capacity shall be evaluated separately from CalOptima Health’s general network capacity.
  c. CalOptima Health shall report to DHCS sixty (60) calendar days in advance or as soon as possible on any significant change in the status of the ECM Provider capacity in accordance with CalOptima Health Policy GG.1652: DHCS Notification of Change in the Availability or Location of Covered Services.
```

#### EE.1103:II.D: Provider Network Training, POLICY II.D
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1103_CEO20250129_v20250101.pdf · revised 2025-01-01 · applies to Medi-Cal, OneCare, PACE · found by look_in via EE.1103

```
D. Designated County Agencies: CalOptima Health shall provide training to staff of partner designated county agencies interacting with Members, as applicable, and in accordance with Section III.B.1. of this Policy.
```

#### EE.1103:III.A.4: Provider Network Training, PROCEDURE III.A.4
pages 4-4 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1103_CEO20250129_v20250101.pdf · revised 2025-01-01 · applies to Medi-Cal, OneCare, PACE · found by look_in via EE.1103

```
4. Upon completion of the training, the Network Provider and other staff deemed appropriate by CalOptima Health shall sign an acknowledgement notice and shall return the signed acknowledgement notice to CalOptima Health or the Health Network.
```

#### EE.1103:II.A: Provider Network Training, POLICY II.A
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1103_CEO20250129_v20250101.pdf · revised 2025-01-01 · applies to Medi-Cal, OneCare, PACE · found by look_in via EE.1103

```
A. CalOptima Health shall train all CalOptima Health Direct-Administrative and CalOptima Health Community Network participating Network Providers and Subcontractors for Medi-Cal, OneCare and PACE programs in accordance with this Policy.
  1. Training will be conducted online or in-person;
  2. Training will be reviewed by CalOptima Health’s Quality Improvement Health Equity Committee (QIHEC) and Regulatory Affairs and Compliance Department on an annual basis to ensure consistency and accuracy with DHCS requirements and CalOptima Health’s policies and procedures; and
  3. Records of attendance will be maintained to validate that Network Providers received training on a bi-annual basis.
```


---

## A22 (ECM Policy Guide, Section VIII (Updated January 2026), item A22)

**Requirement:** Does the P&P use the term 'streamlined authorization' (formerly 'presumptive authorization') for ECM, with unchanged underlying requirements?

**My label:** not_covered

**My reasoning:** Neither 'streamlined' nor 'presumptive' authorization appears.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered

**Latest explanation:** The clauses never use the term 'streamlined authorization' (or 'presumptive authorization'). GG.1354 Section III.D covers automatic authorization of ECM for Members transitioning from other MCPs, which is related in substance, but it uses different terminology. GG.1354 Section III.D would be the natural place to add the updated term.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | The P&P uses the term 'streamlined authorization' (formerly 'presumptive authorization') for ECM | not_met |  |  |  | None of the clauses uses the term 'streamlined authorization' or 'presumptive authorization'; GG.1354:III.D speaks only of automatic authorization for transitioning Members. |
| 2 | The underlying requirements for streamlined authorization are unchanged | not_met |  |  |  | Clauses on automatic authorization for MCP-transition Members exist, but they are not labelled streamlined authorization, so it cannot be confirmed that they implement that DHCS provision unchanged. |

**Clauses shown (12):**

#### GG.1354:II.G: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.G
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
G. CalOptima Health shall make authorization determinations upon the basis of a Member’s need for intense comprehensive care coordination, their ability to benefit from ECM, and the Member’s agreement to receive such services.
  1. CalOptima health shall base eligibility on the specific ECM POF criteria and no further criteria shall be required.
  2. For all Members authorized to receive ECM, the initial authorization period shall be twelve (12) months, and the reauthorization period shall be six (6) months.
```

#### GG.1354:III.F: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.F
pages 16-16 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall accept referrals by facsimile, email, or other electronic means.
  1. CalOptima Health shall make an ECM Referral form available on CalOptima Health’s website (https://www.caloptimahealth.org/).
  2. CalOptima Health shall review ECM referral requests to confirm Member eligibility for services against the POF criteria described in Sections III.C. of this Policy.
  3. CalOptima Health shall notify the requesting Practitioner or Provider and/or Member or Member’s Authorized Representative, as appropriate, regarding any decision to deny, approve, modify, or delay an authorization request in accordance with CalOptima Health Policy GG.1507: Notification Requirements for Covered Services Requiring Prior Authorization.
  4. Upon approval of a request for authorization, the ECM Provider shall call the Member to notify them of the authorization and to initiate services.
```

#### GG.1356:III.A.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. For MCP Transition CalOptima Health shall ensure Continuity of Care and authorize ECM services with a Previous MCP’s ECM provider for up to twelve (12) months if the ECM provider does not wish to enter into a contract or agreement with CalOptima Health.
  a. CalOptima Health shall transition the member to an in-network ECM Provider for outreach activity and continuation of ECM.
  b. CalOptima Health shall inform DHCS when Continuity of Care contracting efforts do not result in agreement with ECM provider.
```

#### GG.1409:II.D: Physician Administered Drug Prior Authorization Required List Development and Management, POLICY II.D
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1409_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal · found by search

```
D. Decisions and recommendations of the P&T Committee shall be documented in minutes and reported to CalOptima Health’s Utilization Management Committee.
```

#### GG.1354:III.D.1: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.D.1
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
1. Authorize the Member for ECM upon:
  a. The Member, family, or Authorized Representative notifies the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and wishes to continue to do so;
  b. Historical utilization data provided to the new MCP by DHCS (referred to as the Plan Data Feed) reveals one or more ECM Healthcare Common Procedure Coding System (HCPCS) codes for ECM services delivered during the last 90 days of enrollment in the previous MCP;
  c. The previous MCP informs the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and did not subsequently either meet graduation criteria or choose to discontinue ECM;
  d. The Member’s previous ECM Provider notifies the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and recommends continuation of ECM; or
  e. The new MCP becomes aware that a newly enrolled Member received ECM during the last 90 days of enrollment in the previous MCP, in any other way.
```

#### GG.1356:II.F: CalAIM Enhanced Care Management Administration, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
F. CalOptima Health shall ensure Members do not face disruption in ECM services as a result of DHCS contract changes with Medi-Cal Managed Care Plans (MCP) referred to as the MCP transition.
  1. CalOptima Health shall coordinate Continuity of Care for MCP transition Members receiving Enhanced Care Management services:
    a. Previous MCP authorization for ECM services shall be honored for the timeframe originally authorized, regardless of whether Members are actively receiving ECM.
    b. CalOptima Health shall assign to existing ECM Provider when the Provider is part of its network, agrees to join its network, or participates under the Continuity of Care.
```

#### GG.1356:II.P: CalAIM Enhanced Care Management Administration, POLICY II.P
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
P. ECM Providers shall submit data, including but not limited to information described in this Policy, to CalOptima Health including both standard and ad-hoc reporting to meet regulatory requirements as prescribed by CalOptima Health.
```

#### GG.1409:III.C: Physician Administered Drug Prior Authorization Required List Development and Management, PROCEDURE III.C
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1409_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal · found by search

```
C. CalOptima Health shall post a summary of changes document to the PAD PA List on the CalOptima Health website following each P&T Committee meeting. The document shall be in a machine-readable format as well as in a print version available to Members and Prescribing Practitioners upon request.
```

#### GG.1354:II.H: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.H
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:II.G

```
H. CalOptima Health shall process a request for ECM in accordance with CalOptima Health Policies GG.1500: Authorization Instructions for CalOptima Health Direct and CalOptima Health Community Network Providers and GG.1508: Authorization and Processing of Referrals.
```

#### GG.1356:III.A.1: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.2

```
1. CalOptima Health shall authorize ECM services and the ECM Provider shall be responsible for engaging Members in ECM in accordance with CalOptima Health Policies GG.1353: CalAIM Enhanced Care Management Service Delivery and GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach.
```

#### GG.1409:II.C: Physician Administered Drug Prior Authorization Required List Development and Management, POLICY II.C
pages 1-1 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1409_CEO20241031_v20241001.pdf · revised 2024-10-01 · applies to Medi-Cal · found by neighbour via GG.1409:II.D

```
C. On an annual basis, CalOptima Health’s P&T Committee shall:
  1. Review the PAD PA List and update as appropriate; and
  2. Review pharmaceutical management procedures and update as appropriate.
```

#### GG.1354:III.D: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.D
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.D.1

```
For Members transitioning from other Medi-Cal Managed Care Plans (MCPs) who were receiving ECM, CalOptima Health or Health Network shall automatically authorize ECM if any of the following conditions apply:
```


---

## A24 (ECM Policy Guide, Section VIII (Updated January 2026), item A24)

**Requirement:** Does the P&P state that under streamlined authorization the network ECM Provider may initiate ECM services for a Member during a 30 calendar day timeframe and be paid by the MCP for ECM services delivered during those 30 days?

**My label:** not_covered

**My reasoning:** No 30-day streamlined window.

**Latest run:** not_covered | vs my label: exact | earlier runs: original not_covered, general_v1 not_covered | second look in: GG.1353

**Latest explanation:** The policies describe centralized ECM authorization, a 12-month initial authorization period, continuity-of-care authorizations and monthly ECM claims payment. None mentions streamlined authorization, a 30-calendar-day period in which the ECM Provider may initiate services, or payment for services in that period. The natural place to add this is GG.1356 (ECM Administration), with a matching payment provision in FF.4002.

**Elements (latest run):**

| # | Element | Status | General | Clause | Quote | Note |
|---|---|---|---|---|---|---|
| 1 | Under streamlined authorization, the network ECM Provider may initiate ECM services for a Member during a 30 calendar day timeframe | not_met |  |  |  | No clause describes streamlined authorization or a 30 calendar day window in which the ECM Provider may start services before authorization. |
| 2 | The MCP pays the ECM Provider for ECM services delivered during those 30 days | not_met |  |  |  | FF.4002 covers monthly supplemental payment for authorized Members but says nothing about payment for services delivered during a 30-day streamlined authorization period. |

**Clauses shown (15):**

#### GG.1356:II.E: CalAIM Enhanced Care Management Administration, POLICY II.E
pages 1-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
E. CalOptima Health shall authorize ECM services to be delivered by a Member’s assigned ECM Provider:
  1. No sooner than January 1, 2023, CalOptima Health shall be responsible for authorizing Enhanced Care Management (ECM) services for CalOptima Health Members through a centralized system.
  2. CalOptima Health and ECM Providers shall ensure:
    a. Member information is exchanged daily through a secured process; and
    b. Eligible Members are authorized ECM services timely and appropriately.
```

#### GG.1354:III.D.1: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.D.1
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
1. Authorize the Member for ECM upon:
  a. The Member, family, or Authorized Representative notifies the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and wishes to continue to do so;
  b. Historical utilization data provided to the new MCP by DHCS (referred to as the Plan Data Feed) reveals one or more ECM Healthcare Common Procedure Coding System (HCPCS) codes for ECM services delivered during the last 90 days of enrollment in the previous MCP;
  c. The previous MCP informs the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and did not subsequently either meet graduation criteria or choose to discontinue ECM;
  d. The Member’s previous ECM Provider notifies the new MCP that the Member received ECM during the last 90 days of enrollment in the previous MCP and recommends continuation of ECM; or
  e. The new MCP becomes aware that a newly enrolled Member received ECM during the last 90 days of enrollment in the previous MCP, in any other way.
```

#### GG.1356:III.A.2: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.2
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
2. For MCP Transition CalOptima Health shall ensure Continuity of Care and authorize ECM services with a Previous MCP’s ECM provider for up to twelve (12) months if the ECM provider does not wish to enter into a contract or agreement with CalOptima Health.
  a. CalOptima Health shall transition the member to an in-network ECM Provider for outreach activity and continuation of ECM.
  b. CalOptima Health shall inform DHCS when Continuity of Care contracting efforts do not result in agreement with ECM provider.
```

#### EE.1112:II.E: Health Network Eligible Member Assignment to Primary Care Provider, POLICY II.E
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\EE\EE.1112_CEO20240523.pdf · revised 2024-03-01 · applies to Medi-Cal · found by search

```
E. For an SPD Member who does not select a PCP within thirty (30) calendar days of the effective date of enrollment with CalOptima Health, a Health Network shall use Fee-For-Service (FFS) utilization data provided by the DHCS or other data sources, including electronic data, to establish existing Provider relationships for the purpose of PCP assignment, and shall comply with all state and federal privacy laws in the provision and use of data.
```

#### GG.1354:II.N: CalAIM Enhanced Care Management - Eligibility and Outreach, POLICY II.N
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
N. Members receiving ECM may request to change their ECM Provider at any time by notifying CalOptima Health by phone, in person or by electronic means, in accordance with CalOptima Health Policy DD.2008: Health Network and CalOptima Health Community Network Selection Process.
  1. CalOptima Health shall implement a requested ECM Provider change within thirty (30) calendar days.
  2. Notwithstanding the above, a Member who is authorized for ECM pursuant to the eligibility criteria set forth in Section III.A.1.c. of this Policy may choose to select or deselect the County of Orange as their ECM Provider at any time by contacting CalOptima Health or their assigned Health Network and the change shall be implemented within thirty (30) calendar days.
```

#### FF.4002:III.A: Special Payments: Enhanced Care Management Supplemental Payment, PROCEDURE III.A
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\FF\FF.4002_CEO20240808_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
A. ECM Provider Claims Submissions
  1. The ECM Provider shall bill for all ECM services rendered by a qualified professional.
  2. To qualify for the ECM supplemental payment, the ECM Provider shall bill on a monthly basis, between the first (1) and the fifteenth (15) day of the month, for ECM services rendered in the previous month.
    a. One claim per member per month shall be submitted;
    b. Claims shall be billed in unit measurements for procedure codes associated with ECM services, as defined by DHCS;
    c. Each unit shall represent a fifteen (15) minute interval;
    d. CalOptima Health shall pay a Per Enrollee Per Month ECM supplemental payment for each ECM Provider Member authorized to receive ECM services who receives two (2) or more hours of ECM services in a given month as identified by eight (8) or more units billed; and
    e. In order to ensure adequate data collection on ECM services, a claim shall be submitted for each ECM Provider Member eligible for ECM services, regardless of whether those services reached the two (2)-hour supplemental payment threshold for the month being reported.
```

#### GG.1356:III.A.6: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.6
pages 3-4 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by search

```
6. CalOptima Health shall develop and manage its network of ECM Providers to ensure adequate capacity to meet the needs of the ECM POF.
  a. CalOptima Health shall report on its ECM Provider capacity prior to implementation and on a regular basis as required by DHCS.
  b. CalOptima Health’s ECM Provider capacity shall be evaluated separately from CalOptima Health’s general network capacity.
  c. CalOptima Health shall report to DHCS sixty (60) calendar days in advance or as soon as possible on any significant change in the status of the ECM Provider capacity in accordance with CalOptima Health Policy GG.1652: DHCS Notification of Change in the Availability or Location of Covered Services.
```

#### GG.1325:III.C: Continuity of Care for Members Transitioning into CalOptima Health Services, PROCEDURE III.C
pages 6-6 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1325_CEO20250306_v20250301.pdf · revised 2025-03-01 · applies to Medi-Cal · found by search

```
C. Upon request from the Member, Member’s Authorized Representative, or Provider, and in accordance with the requirements of this Policy, CalOptima Health or a Health Network shall provide the completion of Covered Services by an Out-of-Network nursing facility, PCP, Specialty Care Provider, or CCS Provider when the Member presents with any of the following:
  1. An Acute Condition: For the duration of treatment of the acute condition;
  2. A serious Chronic Health Condition: Up to twelve (12) months;
  3. Pregnancy: For the duration of the pregnancy and post-partum;
  4. Terminal Illness: For the duration of the terminal illness, which may exceed twelve (12) months;
  5. Care of a newborn child between birth and thirty-six (36) months: Up to twelve (12) months;
  6. Surgery that is part of a documented course of treatment and has been recommended and documented by the Out-of-Network PCP, or Specialty Care Provider, to occur within one hundred-eighty (180) calendar days of the effective date of coverage for a new Member; or
  7. Residing in an out-of-network nursing facility prior to enrollment in CalOptima Health, or prior to receiving long term care benefits from CalOptima Health: Up to twelve (12) months.
```

#### GG.1356:II.F: CalAIM Enhanced Care Management Administration, POLICY II.F
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:II.E

```
F. CalOptima Health shall ensure Members do not face disruption in ECM services as a result of DHCS contract changes with Medi-Cal Managed Care Plans (MCP) referred to as the MCP transition.
  1. CalOptima Health shall coordinate Continuity of Care for MCP transition Members receiving Enhanced Care Management services:
    a. Previous MCP authorization for ECM services shall be honored for the timeframe originally authorized, regardless of whether Members are actively receiving ECM.
    b. CalOptima Health shall assign to existing ECM Provider when the Provider is part of its network, agrees to join its network, or participates under the Continuity of Care.
```

#### GG.1354:III.D: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.D
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.D.1

```
For Members transitioning from other Medi-Cal Managed Care Plans (MCPs) who were receiving ECM, CalOptima Health or Health Network shall automatically authorize ECM if any of the following conditions apply:
```

#### GG.1354:III.D.2: CalAIM Enhanced Care Management - Eligibility and Outreach, PROCEDURE III.D.2
pages 13-13 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1354_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1354:III.D.1

```
2. Ensure timely outreach and engagement with the Member and engage with the Member’s previous MCP, the Member, or ECM provider, as appropriate, to mitigate gaps in care.
```

#### GG.1356:III.A.1: CalAIM Enhanced Care Management Administration, PROCEDURE III.A.1
pages 3-3 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1356_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by neighbour via GG.1356:III.A.2

```
1. CalOptima Health shall authorize ECM services and the ECM Provider shall be responsible for engaging Members in ECM in accordance with CalOptima Health Policies GG.1353: CalAIM Enhanced Care Management Service Delivery and GG.1354: CalAIM Enhanced Care Management – Eligibility and Outreach.
```

#### GG.1353:II.B.7: CalAIM Enhanced Care Management Service Delivery, POLICY II.B.7
pages 2-2 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1353_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1353

```
7. For all Members authorized to receive ECM, the initial authorization period will be twelve (12) months, and the reauthorization period will be six (6) months.
```

#### GG.1353:III.C.1: CalAIM Enhanced Care Management Service Delivery, PROCEDURE III.C.1
pages 8-8 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1353_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1353

```
1. An ECM Provider shall ensure ECM Members are able to decline or discontinue ECM upon initial outreach and engagement, or at any other time.
  a. If a Member declines or requests to discontinue ECM at any time, the ECM Provider shall close the Member’s ECM case.
```

#### GG.1353:III.B.2.g: CalAIM Enhanced Care Management Service Delivery, PROCEDURE III.B.2.g
pages 7-7 · C:\Users\user\Downloads\Readily\Public Policies\GG\GG.1353_CEO20240905_v20240801.pdf · revised 2024-08-01 · applies to Medi-Cal · found by look_in via GG.1353

```
g. Coordination of and Referral to Community and Social Support Services: Determining appropriate services to meet the needs of Members receiving ECM, to ensure that any present or emerging social factors can be identified and properly addressed.
  i. The ECM Provider shall determine appropriate community and social support services that are available to meet ECM Members’ needs, including those that address Social Drivers of Health, such as housing support and other Community Supports offered by CalOptima Health according to CalOptima Health Policy GG.1355: CalAIM Community Supports.
  ii. The ECM Provider shall coordinate and refer ECM Members to available community resources and follow up with such Members to ensure that services were rendered, and the Member is engaged with community service providers, as appropriate.
```


---

## Appendix: the verdict rules Reed was given (latest run)

You check whether a Medi-Cal managed care plan's written policies meet one regulatory requirement. You work for the plan's compliance analyst, who will submit your citations to the regulator (DHCS) or use your findings to decide which policies to update.

You are given:
- REQUIREMENT: one requirement from DHCS. It is either a questionnaire item ("Does the P&P state ...?") or an obligation taken from a DHCS guide. It may contain several separate demands.
- CLAUSES: excerpts from the plan's policies and procedures (P&Ps), found by a search system. Each has an id (policy number : clause number), the policy title, page numbers and the clause text. Some are marked as the neighbour of another clause; they are there so you can see the surrounding text. The search is imperfect: some clauses will be irrelevant, and the right clause may be missing.
- DEFINITIONS: how the plan defines the capitalised terms used in the clauses and the requirement: the clause's own policy's definition, or, when that policy does not define the term itself, the plan's Medi-Cal Glossary of Terms (policy AA.1000). Read every clause with these meanings. A definition is part of the policy: when it states what an element asks (for example, the services a benefit includes), cite it like a clause, with its id as clause_id and a quote from its text.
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
   - met: a clause states the same obligation. Different wording is fine if the meaning is the same. That includes a defined term, an abbreviation, a form name or a billing code that stands for the same thing ("Treatment Authorization Request" is a prior authorization request; "by the next business day" meets "within one working day"); say in the note which words correspond. A stricter standard than required (3 days where 5 are allowed) is met.
   - conflict: a clause covers the same subject but sets a standard that falls short of what the requirement obliges the plan to do (14 days where 5 are required; "may" where the requirement says "must"; a narrower group of members than the plan must serve).
     Use conflict only when a clause sets a different, weaker standard for the same thing. If the policies are silent, vague or unclear on the point, the element is not_met, not conflict.
     A requirement that only permits something ("MCPs may extend the deadline by up to 14 days") obliges nothing, so a policy cannot fall short of it. If a clause states the same permission or a narrower one (extensions of up to 7 days), the element is met; if no clause states it, not_met. Never conflict.
   Judge what the plan must do, not the words around it:
   - A reason or purpose given in the requirement ("to ensure continuity of care", "to prevent delays") is not something the policy must state. If a clause requires the action itself (sending the notice), the element is met, whatever reason the clause gives or if it gives none.
   - Who imposes the requirement ("state law requires", "under Welfare and Institutions Code section 14197", "DHCS requires") is not something the policy must state. If a clause requires the same content, the element is met; the policy need not name the law.
   - The same duty stated the other way round is met: "shall authorize ECM for Members who meet a Population of Focus definition" meets "must not deny ECM to Members who meet a Population of Focus definition". If the clause adds a condition that would let the plan refuse someone the requirement protects, judge that condition: it may be a conflict.
   - not_met: no clause states it. This includes clauses that only mention the topic, state a purpose ("This policy describes the process for ..."), or point elsewhere ("in accordance with GG.1508") without the content itself.
   Only use what the clause text says. Do not assume the plan does something because it would be sensible, because a related clause exists, or because another policy might cover it. If a clause refers to another policy for the detail an element needs ("in accordance with GG.1508") and none of that policy's clauses that hold it are shown, the element is not_met, and you put that policy number in look_in. You may then be shown clauses from it in a second request.
   An element that names a list ("the following services", "the listed revenue codes") is met only if the clauses state every item on the list; if any are missing it is not_met, and the note names the missing items. The list is in the element or the APL PASSAGE.
   Read a list together with its lead-in and its joining words: items joined by "and" all apply; items joined by "or" are alternatives, and any one is enough.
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

Be strict. A wrong "covered" is the costliest mistake: the analyst would submit a citation that the regulator rejects. Be strict about substance: when in doubt whether a clause requires the thing at all, choose not_met and explain the doubt. Do not be strict about wording, reasons or legal sources: a clause that clearly requires the same thing in other words, without the stated reason or without naming the law, is met.
