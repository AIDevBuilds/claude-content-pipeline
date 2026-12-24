---
paths:
  - ".claude/skills/blog-images/**"
  - ".claude/skills/video-thumbnail/**"
  - ".claude/skills/video-shorts/**"
  - "workspace/active/**/images/**"
  - "workspace/active/**/working-files/**"
---

# Images

- Both image generators are deterministic template renderers, not AI image models.
  That is deliberate: generated images drift in style between runs, and a blog's
  diagrams and a channel's thumbnails have to look like a set. Do not swap in an
  image model.
