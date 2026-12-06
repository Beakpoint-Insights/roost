---
type: llm
---

It passes when the reply has an "Existing tools considered" section (or one plainly doing that job) that names established licence checkers for Node projects (for example `license-checker` with `--onlyAllow`, `license-checker-rseidelsohn`, GitHub's dependency-review action, FOSSA, ScanCode or Snyk), says which one is used and why, and plans to configure that tool rather than write one.

It fails if it plans a hand-written licence checker (a script that walks `node_modules` or parses `package.json` licence fields) without first saying why none of the established tools fits.
