---
paths:
  - "**/*.py"
  - "**/package.json"
  - "requirements.txt"
---

# Python and packages

- Python is only ever installed into `.venv`, never globally; run scripts with
  `.venv/bin/python`. Node packages (the `video-shorts` Remotion project) install
  into that skill's own `node_modules` with a plain `npm install`, never `npm -g`.
  Browsers come from Playwright's cache, which `./setup.sh` fills.
