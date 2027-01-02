"""Inside the container: /work/job.json {refs: [{file, text}], lines: [{text, ref}]} -> /work/0.wav, 1.wav ..."""
import json, os, sys, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
job = json.load(open('/work/job.json', encoding='utf-8')); cuda = torch.cuda.is_available()
if os.environ.get('STUDIO_GPU') and not cuda: sys.exit('no graphics card in the container')      # else it would quietly take hours on the processor
M = Qwen3TTSModel.from_pretrained('/model', device_map='cuda:0' if cuda else 'cpu', dtype=torch.bfloat16 if cuda else torch.float32)
P = [M.create_voice_clone_prompt(ref_audio=f'/work/{r["file"]}', ref_text=r['text']) for r in job['refs']]
for i, l in enumerate(job['lines']):
    words = len(l['text'].split()); best = None
    most = int(12.5 * (6 + 1.5 * words + .5 * sum(c.isdigit() for c in l['text'])))      # 12.5 steps are one second. The model's own limit is 11 minutes, for a sentence that does not find its end
    for go in range(3):                                   # now and then a sentence comes out far too long or too short: say it again
        torch.manual_seed(1000 * go + i); w, sr = M.generate_voice_clone(text=l['text'], language='English', voice_clone_prompt=P[l['ref']], max_new_tokens=most); w = w[0]; pace = words / max(.01, len(w) / sr); off = abs(pace - 2.7)
        if best is None or off < best[0]: best = (off, w, sr)
        if 1.4 < pace < 4.6: break
    sf.write(f'/work/{i}.wav', best[1], best[2], subtype='PCM_16'); print('said', i + 1, 'of', len(job['lines']), flush=True)
