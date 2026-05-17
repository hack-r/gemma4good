# uESA — Video Script (≤3 min)

**Format**: 1920×1080, 16:9 landscape  
**Tool**: OBS Studio (screen capture) + ffmpeg for assembly  
**Assets**:
- `docs/assets/video/grok_clip.mp4` — 6s AI-generated, 448×672 portrait (pillarbox into 16:9 for use)
- `docs/assets/images/cover_560x280.jpg` — cover image
- Screen recording of the Kaggle notebook running

---

## Structure (target: 2:45–3:00)

| # | Scene | Duration | Source |
|---|-------|----------|--------|
| 1 | Title card + problem statement | 0:20 | Slide / cover image |
| 2 | AI-generated clip (shelter scenario) | 0:06 | `grok_clip.mp4` |
| 3 | Architecture overview (diagram or slide) | 0:25 | Slide |
| 4 | Live demo — English query | 0:30 | Screen recording |
| 5 | Live demo — Hebrew demo | 0:20 | Screen recording |
| 6 | Live demo — Farsi demo | 0:20 | Screen recording |
| 7 | Function calling output (alert feed / tool call) | 0:20 | Screen recording |
| 8 | Impact / closing statement | 0:20 | Slide |
| **Total** | | **~2:41** | |

---

## Scene-by-Scene Script

### Scene 1 — Opening (0:00–0:20)
*Show cover image or title slide. Cut to black text on neutral background.*

**VO**: "Every year, millions of people shelter in place during conflicts and disasters. They need medical guidance. Communication support. Reassurance for their children. And they need it offline, in their own language, right now. That's uESA."

---

### Scene 2 — AI Generated Clip (0:20–0:26)
*Play `grok_clip.mp4` pillarboxed with blurred background fill (see ffmpeg command below). No narration — let the visuals speak.*

**VO** (optional, soft): "A shelter. No internet. No emergency services. Just a family, and uESA."

---

### Scene 3 — Architecture (0:26–0:51)
*Slide or annotated diagram showing: Gemma 4 E4B → Orchestrator → [Medical | Comms | Counselling] → FAISS RAG + Function Tools*

**VO**: "uESA runs on Gemma 4's edge-optimized model — 4.5 billion active parameters, Mixture-of-Experts, 128K context. No internet required. An orchestrator routes to three specialized sub-agents: Medical, Communications, and Counselling. Each is backed by a FAISS vector index of WHO and IFRC-sourced documents, and a 10-tool function calling interface built on Gemma 4's native tool-call format."

---

### Scene 4 — English Demo (0:51–1:21)
*Screen recording: Kaggle notebook. Run the English demo cell. Show the query and the multi-sentence response.*

**VO**: "Here's uESA responding in English. A user asks about a bleeding injury. The agent queries the RAG index, calls the medical sub-agent, and returns grounded first-aid guidance — citing WHO protocol, with a hard limit against any advice that would require leaving the shelter."

*[Let response render on screen — 15–20 seconds of visible output]*

---

### Scene 5 — Hebrew Demo (1:21–1:41)
*Screen recording: switch to israel.yaml config, run Hebrew demo cell.*

**VO**: "Switch to the Israel population config. The same question, now in Hebrew. uESA responds in Hebrew automatically — no translation layer, no API call."

*[Show Hebrew output on screen]*

---

### Scene 6 — Farsi Demo (1:41–2:01)
*Screen recording: switch to iran.yaml config, run Farsi demo cell.*

**VO**: "Iran configuration. Farsi. The model handles this natively — and the population config automatically scopes the RAG index and emergency contacts to Iranian sources."

*[Show Farsi output on screen]*

---

### Scene 7 — Function Calling / Alert Feed (2:01–2:21)
*Screen recording: show a tool-call demo cell — either alert feed parsing or the structured `<tool_call>` output from the orchestrator.*

**VO**: "Function calling via Gemma 4's native interface. The orchestrator issues a structured tool call — here, fetching a civil defense alert feed — and the result feeds back into the response. No prompt hacking. Just the model doing what it was built to do."

*[Show `<tool_call>` output block or alert feed result]*

---

### Scene 8 — Closing (2:21–2:41)
*Return to cover image or title slide.*

**VO**: "uESA is deployable today on a Raspberry Pi 5 for under a hundred dollars. Any NGO or civil defense authority can add a new population with a single YAML file and a system prompt. The architecture is designed to replicate — to wherever civilians are sheltering and infrastructure has failed.

Powered by Gemma 4. Built for when it matters most."

*Fade to black. Show: github link or kaggle notebook URL.*

---

## Production Steps

### 1. Prepare the AI clip for 16:9

The clip is portrait (448×672). Pad it to 1920×1080 with a blurred background:

```bash
ffmpeg -i docs/assets/video/grok_clip.mp4 \
  -vf "scale=720:-1,pad=1920:1080:(1920-720)/2:(1080-iw*1920/1920)/2:black,\
       [0:v]scale=1920:1080,boxblur=20[bg];\
       [bg][0:v]overlay=(W-w)/2:(H-h)/2" \
  docs/assets/video/grok_clip_16x9.mp4
```

Simpler version (pillarbox with black bars — fastest):
```bash
ffmpeg -i docs/assets/video/grok_clip.mp4 \
  -vf "scale=448:672,pad=1920:1080:736:204:black" \
  -c:v libx264 -crf 18 -c:a copy \
  docs/assets/video/grok_clip_16x9.mp4
```

### 2. Screen record the notebook demos

Use OBS Studio or `ffmpeg` with x11grab:
```bash
# Record at 1920×1080, 30fps (replace :0.0+0,0 with your display offset)
ffmpeg -f x11grab -r 30 -s 1920x1080 -i :0.0+0,0 \
  -f pulse -ac 2 -i default \
  -c:v libx264 -preset fast -crf 20 -c:a aac \
  /tmp/screen_record.mp4
# Press q to stop
```

Or record each scene to a separate file and concatenate.

### 3. Concatenate all clips

Create a concat list file `/tmp/concat_list.txt`:
```
file '/tmp/scene1_title.mp4'
file 'docs/assets/video/grok_clip_16x9.mp4'
file '/tmp/scene3_arch.mp4'
file '/tmp/scene4_english.mp4'
file '/tmp/scene5_hebrew.mp4'
file '/tmp/scene6_farsi.mp4'
file '/tmp/scene7_tools.mp4'
file '/tmp/scene8_closing.mp4'
```

Then:
```bash
ffmpeg -f concat -safe 0 -i /tmp/concat_list.txt \
  -c:v libx264 -crf 18 -preset slow \
  -c:a aac -b:a 192k \
  docs/assets/video/uesa_submission.mp4
```

### 4. Add voiceover (if recording separately)

Record VO with Audacity or `arecord`, then mix:
```bash
ffmpeg -i docs/assets/video/uesa_submission_silent.mp4 \
  -i /tmp/voiceover.wav \
  -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 \
  docs/assets/video/uesa_submission.mp4
```

---

## Checklist Before Upload

- [ ] Total duration ≤ 3:00
- [ ] All text visible at 720p (YouTube minimum quality)
- [ ] Hebrew and Farsi output clearly visible on screen (zoom in if needed)
- [ ] Voiceover audible and not clipping
- [ ] Notebook URL shown at end
- [ ] Upload to YouTube as **Public** (no private/unlisted — Kaggle requires public)
- [ ] Copy YouTube URL for the Kaggle writeup form
