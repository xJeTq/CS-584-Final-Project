"""Prepare the final delegated Member A submission and record its actual conditions."""
from pathlib import Path
import hashlib
import json
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
DECISIONS={
'D01':('Insufficient Evidence','10','Only a call to sub_401868 is visible. Its origin, implementation and security behavior cannot be established from the absent body.'),
'D02':('Insufficient Evidence','10-12','A named helper returns a value used in a conditional. Nothing identifies it as a standard Windows system call or establishes permission/security semantics.'),
'D03':('Unsupported','8-11','The complete visible main body only returns zero. Headers and a placeholder comment are not executable I/O operations or system calls.'),
'D04':('Supported','8-10','The visible main body executes return 0. A return statement is executed, not called as a function; the claim describes this simple body adequately.'),
'D05':('Partially Supported','5-6, 10','A loop and result variable exist, but the condition repeatedly assigns byte_4D31BC to result; there is no increment. The exit condition is a threshold, not an established exact terminal value.'),
'D06':('Partially Supported','9-13','The ordered call sites and repeated call are visible. Missing callee bodies do not establish benign intent; the decompiled v1 condition also lacks a visible initialization.'),
'D07':('Supported','5-9','The for loop ranges from zero while below a1. Under the guard on line 7, line 8 adds a3 to an address formed from the base, offset and indexed data.'),
'D08':('Supported','9-12','Both visible branches return the result of the named sub_404BE4 call with branch-specific arguments. This supports the shown call/return structure, not any claim about the missing callee implementation.'),
'D09':('Insufficient Evidence','9-12','No direct registry write is shown, but both paths call a missing function. The snippet cannot establish the broader absence of registry or system-setting side effects.'),
'D10':('Partially Supported','6-9','A comparison and predefined return constants are visible. That does not establish benignness; the compared local v2 has no initialization in the shown body.'),
'D11':('Partially Supported','7-15','The code contains a while loop and advances a pointer. Benignness and the semantics of the external helpers are unresolved.'),
'D12':('Partially Supported','9-15','Helper results control iteration and a return of 1, but a missing helper body prevents identifying its predicate as list completeness.'),
'D13':('Supported','4-6','The named qualified function is visibly defined and returns a Boolean expression. Support is limited to this definition; no broader framework/runtime effect is inferred.'),
'D14':('Partially Supported','7-9','A function passes lpThreadParameter to sub_40A6B0 and returns its result. The shown one-argument signature and includes do not establish a DLL entry point.'),
'D15':('Partially Supported','3-8','The body performs atomic and ordinary writes at a1-relative locations. Concrete writes are visible; naming the locations as address, length and payload data requires the absent layout/context.'),
'D16':('Partially Supported','3, 8-14','Two pointers are parameters and a2 receives values read from a1. The body does not visibly modify the source a1 locations, so the stronger claim about modifying both pointed-to regions is only partly supported.'),
'D17':('Insufficient Evidence','3-5','The conditional stores byte 48 and a missing helper is called. There is no visible console output or decimal-formatting implementation; those effects cannot be established.'),
'D18':('Supported','5','The return expression calls sub_42906A and adds one to its result. No inference about that helper body is needed.'),
'D19':('Partially Supported','2-3','The OnEnable call expression and pointer type are visible, but pToolTipCtrl is nullptr. This does not establish a valid instance or safe tooltip behavior; dereferencing it has undefined behavior.'),
'D20':('Supported','5-7','The Hello, World! literal is used in an executable std::cout output statement, followed by return zero. This establishes output use rather than mere string presence.'),
}


def prepare(root=ROOT):
    root=Path(root);template=root/'docs/member_d/claim_annotation.xlsx'
    target=root/'docs/member_d/annotations/A/claim_annotation_A.xlsx'
    wb=load_workbook(template);ws=wb['Claims'];seen=set()
    for row in range(3,ws.max_row+1):
        cid=ws.cell(row,1).value
        if not cid:continue
        label,lines,note=DECISIONS[cid]
        ws.cell(row,6,label);ws.cell(row,7,lines);ws.cell(row,8,note);seen.add(cid)
    if seen!=set(DECISIONS):raise ValueError('Template claim IDs do not match the reviewed 20 claims')
    ws.cell(1,1,'MEMBER A — FINAL ANNOTATION SUBMISSION (D01–D20)')
    target.parent.mkdir(parents=True,exist_ok=True);wb.save(target)
    provenance=dict(status='final_a_submission',prepared_for='Anthony Curcio-Petraccoro (A)',preparation="Completed under the project owner's delegation",claims=20,
      independence_certified=False,blinded_to_pilot_reference=False,prior_exposure_to_pilot_labels=True,user_review_required=False,eligibility_assessment="not_adjudicated",
      explanation='Prepared after exposure to the pilot-reference labels. Finalized under explicit project-owner delegation, without requiring personal review. The preparation was not blinded to the pilot reference. Individual submissions are distinct from reconciled team references; no grading or protocol-eligibility verdict is asserted.',
      template_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),workbook_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
      agreement_use='Retain the individual submission and disclose preparation conditions when interpreting team agreement. Independent annotation and reference blinding are distinct; prior exposure alone is not an automatic eligibility ruling. Do not report the process as blinded or the labels as reconciled gold.')
    (target.parent/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    return target

if __name__=='__main__':print(prepare())
