---
id: note_course_security_access_controls
title: Access control, least privilege and risk
graph: cs
course_code: CSX25
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: cia_triad, w: 0.20}
  - {skill: access_control_models, w: 0.35}
  - {skill: secure_programming, w: 0.25}
  - {skill: risk_analysis, w: 0.20}
sources:
  - title: NIST SP 800-53 Rev. 5, Access Control family and AC-6
    url: https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final
    licence: US government publication
  - title: NIST SP 800-30 Rev. 1, §3.2, Conducting the Risk Assessment
    url: https://csrc.nist.gov/pubs/sp/800/30/r1/final
    licence: US government publication
  - title: NIST Glossary, least privilege
    url: https://csrc.nist.gov/glossary/term/least_privilege
    licence: US government publication
---

Confidentiality concerns who can read data. Integrity concerns whether data and system state can be changed only through authorised actions. Availability concerns whether intended users can perform their work when needed. A single feature can affect all three. For example, publishing a backup can expose records, restoring the wrong snapshot can alter results, and an unavailable backup can delay recovery.

## Decide who may act on which record

Authentication establishes an identity. Authorisation evaluates whether that identity may perform a particular action on a particular object at the time of the request. The same user can be authorised to read one record and forbidden to read another. The same record can also permit viewing without editing. Draw a table with actors on one axis and actions on the other, then add conditions such as ownership and record status.

Role-based access control assigns permission types to roles and roles to people or services. Roles simplify administration when many users share duties. A role alone may be too broad for record-level restrictions. For example, a reviewer may be allowed to open only the submissions assigned to them. Discretionary access control can let a record owner delegate access. Mandatory access control applies centrally managed rules that ordinary owners cannot override. A design can combine models for different resources.

Least privilege gives identities the minimum permissions required for their work, for only as long as needed. Default denial makes newly added actions require an explicit authorisation rule. The service that reads submissions may not need permission to publish grades. Separating these capabilities limits the impact of a mistaken configuration or a compromised account.

For a risk assessment, identify an asset, what could happen to it, and the controls already in place. Estimate likelihood and impact separately. A rare unauthorised disclosure of grades may deserve faster treatment than a frequent failure in a low-impact preview feature. Document the evidence behind the ranking, assign a control owner, and reassess what risk remains after the control is in use.

## Worked example

A school app has three operations: read a draft, provide feedback and publish a result. A student may read their own draft. A reviewer may read and add feedback on an assigned draft. A coordinator may publish a result only after review is complete. Store assignments as an explicit relationship, and evaluate the role, assignment and draft state on the server for each relevant request. The fact that a button is hidden cannot substitute for the server's decision.

A test matrix includes requests by the owner, another student, an assigned reviewer and an unassigned reviewer. Test both read and write actions. Include an operation performed after an assignment expires. Record denied requests without storing more personal information than the audit requires.

## Check yourself

Can a coordinator publish a draft before review under these rules? The role permits publishing, but the state condition fails. If one service account can read, edit and publish every record, identify which permissions can be split according to the work each service actually performs.

Further reading [the NIST Access Control family](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), [the definition of least privilege](https://csrc.nist.gov/glossary/term/least_privilege) and [NIST's guide to risk assessments, §3.2](https://csrc.nist.gov/pubs/sp/800/30/r1/final).
