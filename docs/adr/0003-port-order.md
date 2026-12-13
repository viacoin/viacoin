# Port directly to Bitcoin Core v32.1 before moving code

Use option C for Viacoin 32. Regroup the existing patches (08), capture 30.2.1 behavior alongside historical 0.16 vectors (09), collect complete auxpow cases (10) and audit upstream assumptions (12) in parallel. Finish regrouping and the audit before the port (13).

Capture the baseline before changing behavior. Require the matching comparison and proof cases before accepting each consensus or storage patch. Run the full suites for release qualification. Defer extraction into Viacoin-owned files (11) until after a verified Viacoin 32 release.

An intermediate 31 release would add another qualification cycle. Moving code first would mix structural changes into the baseline comparison, and the difficulty implementation already merges cleanly in the whole-tree trial.
