# Annotation Rubric

**CS 584 · Task 2 · Claim-level evidence verification**

Judge each claim against the original, numbered code snippet. Base your judgment on the visible code. Treat the dataset’s explanation, supplied evidence, and malware label as context rather than proof. Annotate independently before discussing disagreements.

| Label | Decision rule | Worked examples |
|---|---|---|
| **Supported** | The visible code establishes every material part of the claim. Interpret a conditional operation within its stated condition. | **1.** “The function returns zero” is supported by the only return statement, `return 0;`. **2.** “The code prints ‘Ready’ when `ok` is true” is supported by `if (ok) puts("Ready");`. |
| **Partially Supported** | The code establishes at least one material part, while another material part is contradicted or unresolved. | **1.** “The function logs and returns an error” is partly supported when the complete body only returns `-1`. **2.** “The function calls `process(x)` and stores the result in a file” is partly supported when the call is visible and the alleged file write depends on the missing body of `process`. |
| **Unsupported** | The visible code contradicts the claim or lacks the specific operation asserted to occur directly in the shown code, with no material part supported. | **1.** “The function returns 1” is unsupported when its only return is `return 0;`. **2.** “The snippet calls `fopen`” is unsupported when `fopen` appears only in a comment or string. |
| **Insufficient Evidence** | The material claim cannot be resolved from the snippet. Essential context such as a function body, caller, or runtime value is missing. | **1.** “`process(x)` writes to a file” is unresolved when only the call is shown. **2.** “The error branch ran in production” is unresolved when the condition is visible and runtime inputs are unavailable. |

**Comments, literals, and external calls.** Comments can show what the author wrote. A string literal can show what text is present. Cite an executable use to support a claim about an operation involving that text. A visible external call supports the claim that the call appears on that code path. Claims about its missing implementation or actual runtime effects require additional evidence.

**Fill in the three annotation columns.** Enter one exact label. Cite the smallest set of original, 1-based line numbers that support or contradict the decision (for example, `4, 7–9`). If evidence is insufficient, cite the relevant boundary when available, such as the call with a missing body. Leave the evidence-lines cell empty if there is no relevant line. Use notes to identify the contradicted part, missing context, or reason for an empty citation.
