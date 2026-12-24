# Short

**Read by:** the Lead only, after [common.md](common.md), which has the roles, the rules for every piece, the review loop and the filing.

Two stops: before voice credits are spent, and before the upload. At both, `scripts/pipeline/approve.py ask` before the question and `grant` after
the answer; the voice hook and the upload script refuse without it.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Pick the idea: not used, not close to the last ones, the topic ratio and `positioning.youtubeMix`. Check its sources, as for a post | Lead, script | Idea and its sources |
| 2 | Script: the owner's point, 4 hook options, about 90 words, a look | Writer | `drafts/<slug>.script.md` |
| 3 | Review loop on the script; before it also `check_short.py same`: not too close to the last 10 | Script, Reviewer | Record |
| 4 | Hand over the script and the hook options. **Stop: script,** because the next step costs credits: `approve.py ask voice` | Lead | Approved script |
| 5 | Voice settings, one take, a transcript made by listening, then `check_short.py voice` | Editor, then script or chat | The take, `working-files/<slug>.words.json` |
| 6 | Voice check. The owner listens too: an agent can't hear | Voice Reviewer, **owner** | Record |
| 7 | Sound: a short silence at the end, about -15 LUFS; then `check_short.py voice --final` | Script | `working-files/<slug>.mp3` |
| 8 | Shot table and spec; then `check_short.py same` and `frames`, test frames, the video, `frames` once more. Errors go back to the Editor | Editor; scripts check and render | `working-files/<slug>.json`, `artifacts/<slug>.mp4` |
| 9 | Thumbnail, from the spec | Editor; a script renders | `artifacts/<slug>-thumb.png` |
| 10 | Check frames and thumbnail | Visual Reviewer | Record |
| 11 | Upload text, then its review | Writer, Reviewer | `artifacts/<slug>.upload.md` |
| 12 | Set the 7-day target on "stayed to watch". **Hand over. Stop: publish,** `approve.py ask upload` | Script, Lead | Message to the owner |
| 13 | Upload: a dry run first, then once with the approval. No upload script: the owner does it | Script or **owner** | Live address |
| 14 | In Studio: pin the comment, set the related video | **Owner** | |
| 15 | File it: row in `shorts-log.md`, idea used, and see "After the owner says done" in `common.md` | Script, else Lead | Records |

Never several at once, and never delete a weak Short to upload it again. The planned day decides, not how fast one can be made.

## Upload checklist (YouTube Studio)

The hand-over shows this to the owner.

- [ ] Tick **"Altered or synthetic content"** when the voice is generated.
- [ ] No disclaimer in the description: the channel description carries it.
- [ ] Newsletter link in the description, with no schedule promised.
- [ ] Credit any source that isn't yours.
- [ ] Add to the **Shorts** playlist and its series playlist.
- [ ] Set the related video and post the pinned comment.
- [ ] Upload the thumbnail `<slug>-thumb.png`.
- [ ] Publish on the planned day. Never delete and re-upload a Short that underperforms.
- [ ] After 7 days, add its numbers to `workspace/tracking/shorts-log.md`.

One take is about 700 ElevenLabs credits for a 40-second Short. After a wrong or dropped word, redo only that take.
