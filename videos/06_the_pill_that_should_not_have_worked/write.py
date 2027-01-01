"""Writes story.json and the scripts of all scenes. Text and shots live here, so a change is one edit."""
import json, pathlib
D = pathlib.Path(__file__).parent
def s(name, see, size, cut=None, sound='', at=None, why='', music=None, move='push', text=None):
    d = dict(name=name, see=see, size=size, move=move)
    for k, v in dict(cut=cut, sound=sound, at=at, why=why, music=music, text=text).items():
        if v not in (None, ''): d[k] = v
    return d
def l(text, pause, *shots, beat=None):
    x = {}
    if beat: x['beat'] = beat
    if shots: x['shots'] = list(shots)
    return [text, pause, x] if x else [text, pause]
S = {
's01': ('The tiny chromosome', [
  l('', 3.8, s('scope', 'The chromosomes of one cell fall into their rows, pair by pair. One in the last row is red and far too small', 'wide', sound='hum soft, tick 1.9', music='low'), beat='thing'),
  l('Philadelphia, 1960. Peter Nowell and David Hungerford look at cells from people with chronic myeloid leukemia, a cancer of the blood.', .5, s('lab', 'A laboratory at night: wooden bench, lamp, two white coats on their hooks, notes by Nowell and Hungerford, a steaming mug. Beside it sits the narrator, a drop of water with a face. The camera moves in on the microscope, into the light on the slide and through it: chromosomes lie scattered, one is far too small', 'medium', move='push', sound='room, clink .6, whoosh 7.7')),
  l('Chromosomes carry the instructions for the body. And in these patients, one was far too small.', .9, s('pairs', 'The scattered chromosomes sort themselves into pairs. In the last pair one partner is only a stump', 'medium', sound='blip 1.2', move='pan')),
  l('Normally, nobody could have seen that. Inside a cell, they lie tangled up like a ball of wool.', .4, s('wool', 'A cell like a glass ball, inside it a tangle of pale threads', 'close', sound='hum soft')),
  l('But a few years earlier, Nowell had rinsed his cells with tap water. The water made them swell, and the chromosomes drifted apart. Now they could be counted.', .7, s('tap', 'A tap in a tiled sink, under it a small glass slide. Drops fall on it', 'close', sound='squeak .2, drop 1.2'), s('tap_2', 'Close: the drops hit the glass slide in its dish', 'detail', at=1.85, cut='action', why='The falling drop leads down to the slide', sound='drop .25, drop 1.15'), s('swell', 'The cell swells up. The tangle comes apart into single chromosomes', 'close', at='The water made', cut='match', why='The falling drop becomes the round cell', sound='water soft, pop 2.2')),
  l('The small one turned up in patient after patient. So was it the cause of the disease, or only damage it had left behind?', 1.6, s('small', 'The small chromosome next to a normal one, in the dark. The drop looks from one to the other', 'detail', sound='sub .1, tick 3')),
]),
's02': ('The missing piece', [
  l('For more than ten years, it looked as if a piece had simply been lost.', .5, s('lost', 'The end of a chromosome breaks off and drifts away into the dark', 'medium', sound='snap 1.8', move='drift'), beat='story'),
  l('In Chicago, Janet Rowley studied photographs of the chromosomes at home, in her dining room.', .5, s('dining', 'Evening, a dining table under a lamp, on it a chart of cut-out chromosomes. Two of them leave their places, 9 and 22, and slide side by side', 'wide', sound='crickets soft, swish 2')),
  l('A new dye gave every chromosome its own stripes, like a barcode. So she could see which piece belonged where.', .5, s('stripes', 'In the dark: grey chromosomes light up in stripes, every pair in a pattern of its own', 'detail', sound='blip .8, blip 1.5, blip 2.2', move='pan')),
  l('Number twenty-two had lost its end. But number nine was too long, and its last stripes were wrong.', 1.0, s('compare', 'Number 22 is short, number 9 is too long. Its last piece has the colours of 22', 'medium', sound='tick 1, blip 3')),
  l('Nothing was lost. Two chromosomes had broken, and swapped their ends.', 1.8, s('swap', 'Both chromosomes whole again', 'medium', cut='action'), s('swap_2', 'Close: number 9 snaps', 'detail', at=1.75, cut='action', sound='snap .25'), s('swap_3', 'The ends cross over and click into the wrong place', 'medium', at=2.5, cut='action', sound='swish .1, clunk 1.2')),
]),
's03': ('The switch', [
  l('Why would that cause cancer? Because each break went through a gene. And two halves that never belonged together became one new gene.', .6, s('gene', 'A red and a blue strand of DNA are joined. Out of the seam comes a thread, and it folds into a machine', 'detail', sound='hum soft, clunk 5.5')),
  l('One half came from a switch. It tells the cell to divide. Then it goes off again.', .5, s('divide', 'A cell with a small machine inside. Its lamp goes on, the cell becomes two, the lamp goes off', 'medium', sound='click 2.2, pop 4, click 5.4')),
  l('Its brake is a short tail. It tucks into a pocket at the back, and holds the switch off.', .5, s('brake', 'The machine close: a yellow tail bends round and slips into a pocket at its back. The lamp goes out', 'close', sound='creak 1.6, click 3.9')),
  l('But the tail sits at the very beginning. And the beginning was cut away in the swap.', .9, s('cut', 'The yellow tail is cut off and falls. A red block takes its place. The lamp goes on and stays on', 'close', cut='action', sound='snap 3.4, clunk 4.3, click 4.8')),
  l('So the switch is stuck on. The cell divides, and divides, and the order to stop never comes.', 1.0, s('flood', 'One red cell becomes two, four, eight, until they fill the picture', 'wide', sound='pop .8, pop 1.6', move='pull'), s('flood_2', 'Closer: the cells burst into two, and again', 'detail', at=2.25, cut='action', sound='pop .05, pop .55, pop .95'), s('flood_3', 'Far away: the picture is full of them', 'wide', at=3.45, cut='action', sound='pop .05, riser 1.9', move='pull')),
  l('In 1990, researchers put this one new gene into mice, and the mice got leukemia. It was the cause.', 1.8, s('mouse', 'Two mice side by side as in an X-ray picture, without and with the gene. In the second one a red glow spreads from the bones', 'medium', cut='smash', why='Full noisy picture against one quiet animal', sound='sub .1, breath 1', music='stop')),
]),
's04': ('Everybody has one', [
  l('So the obvious idea was to block the switch. It runs on fuel, which drops into a slot. Put something else in the slot, and it stops.', 1.1, s('slot', 'The machine from the front: a yellow fuel ball drops into the slot, lamp on. Then a white piece sits there, the fuel bounces off, lamp off', 'close', sound='drop 3.2, click 3.5, clunk 6.4, bonk 7.4', music='low'), beat='test'),
  l('In Basel, a small team at Ciba-Geigy tried exactly that. Many experts said it could not work.', .5, s('basel', 'A test plate in front of a wide window. Drafts of the molecule appear above it and are crossed out one after the other. The wells turn red, one turns green. The drop sits beside it and does not look convinced', 'wide', sound='room, water soft, clink 1.2')),
  l('Their reason was good. The body has about five hundred such switches, all with nearly the same slot. Block one, and you might block them all.', .6, s('field', 'The machine is one of hundreds, in rows to the horizon, all lamps on. Then the lamps go out, row after row', 'wide', sound='hum', move='pull'), s('field_2', 'Close: one machine goes dark', 'close', at=5.9, cut='action', sound='click .25'), s('field_3', 'From above: row after row goes dark', 'wide', at=7.0, cut='action', sound='click .1, click .4, sub .8')),
  l('And a body with everything switched off is not cured.', 1.9, s('dark', 'A body made of thousands of small lights, every heartbeat runs through them. They go out from the hands and feet to the heart, the line goes flat', 'medium', cut='match', why='The switches went out in the field, now they go out in the body', sound='sub .3, sub 1.2, click 1.7, click 2.1, click 2.5, drone 2.9')),
  l('The team changed its molecule, piece by piece, until it blocked this switch and left nearly all the others alone.', .5, s('tinker', 'The white piece changes shape: a knob more, a corner less, three times too big or crooked, then it fits', 'detail', sound='clink 1, bonk 1.8'), s('tinker_2', 'From the other side: another shape, it bumps again', 'close', at=2.6, cut='action', sound='clink .3, bonk 1.1'), s('tinker_3', 'Very close: the last piece is added, and it slides in', 'detail', at=4.4, cut='action', sound='clink .5, clunk 1.6')),
  l('Later it became clear why. The molecule grips the switch while it is off. And in that position, the slots do differ.', .8, s('differ', 'Three machines side by side with their lamps off. Their slots have different shapes. The piece fits only the middle one', 'medium', sound='blip 2, blip 4.6, clunk 6.4')),
]),
's05': ('Fifty-four people', [
  l('In 1998, a doctor named Brian Druker gave it to the first patients. Their usual treatment no longer worked.', .6, s('doctor', 'A window sill in a hospital, morning: a bottle, a paper cup, a glass of water. A single capsule drops onto the sill', 'medium', sound='room, clink 3.5')),
  l('Fifty-four of them got one of the higher doses.', 1.6, s('people', 'Fifty-four tubes of blood in rows. In all of them the pale layer of white cells is far too thick', 'wide', sound='room, blip 1')),
  l('In fifty-three, the blood counts went back to normal.', 3.6, s('green', 'In one row after the other the pale layer shrinks to a thin line', 'wide', cut='action', sound='blip .5, blip .8, blip 1.1, blip 1.4, blip 1.7, blip 2', music='stop', move='drift'), s('green_2', 'Close: in one single tube the pale layer stays thick', 'close', at=2.7, sound='sub .1'), s('green_3', 'All of them from further away: 53 of 54, blood counts back to normal', 'wide', at=4.5)),
  l('Most healthy cells can do without this switch. The cancer cells depended on it.', .6, s('alone', 'Between calm white cells, a red one: its lamp goes out, it shrinks and is gone', 'medium', sound='click 3.4, psh 4', music='low')),
  l('The drug is called imatinib. Before it, most patients died within a few years. Today, many live almost as long as everybody else.', 1.0, s('walk', 'A walk along a path between trees. The seasons change: green, gold, white, green again. The years go by', 'wide', sound='birds', move='follow')),
]),
's06': ('The other pocket', [
  l('But in some patients, the cancer came back.', .6, s('back', 'A dark red cell grows again between white ones', 'medium', sound='drone soft, pop 2.2', music='stop'), beat='twist'),
  l('Cells make copying mistakes when they divide. In a few cancer cells, one block in the slot had become bigger. The pill no longer fitted, and those cells grew on.', .5, s('bump', 'One rung of the DNA changes its colour. Then, in the slot, a small block grows thicker, and the white piece bumps against it', 'detail', sound='click 5, bonk 6.6, bonk 7.3')),
  l('Most newer pills failed here too, because they used the same slot.', .6, s('same', 'Three newer molecules try the slot one after the other, each bumps against the thick block', 'close', sound='bonk .9'), s('same_2', 'The second one, from the other side', 'detail', at=1.15, cut='action', sound='bonk .85'), s('same_3', 'The third one, from above', 'close', at=2.25, cut='action', sound='bonk .85')),
  l('So researchers looked for another way in. And at the back of the switch, there was still an empty pocket.', 1.8, s('around', 'The view travels round the machine. At the back: an empty pocket with a soft glow', 'close', sound='swish 1, sub 5', move='follow')),
  l('The pocket for the brake. The one that was lost when the chromosomes broke.', 1.0, s('ghost', 'The yellow tail appears in the pocket like a ghost, then it fades', 'close', sound='blip .6')),
  l('So they built a molecule that sits exactly there, and does what the tail used to do.', 2.4, s('tuck', 'A small yellow piece flies in and sits in the pocket. The lamp goes out', 'close', cut='action', sound='swish 2, clunk 3.6, click 4.1')),
]),
's07': ('A glass of water', [
  l('Most cancers are not like this. They have many broken parts at once, and no single switch. And why these two chromosomes break, in most patients nobody knows.', .9, s('many', 'Many machines, half of them with a red lamp, of quite different shapes and broken in different ways', 'wide', sound='hum soft', move='pull', music='low'), beat='verdict'),
  l('But this one can be treated. And it began with cells rinsed in tap water.', 1.0, s('tap2', 'The tap from the beginning. This time a glass stands under it', 'close', cut='match', why='The same tap in the same place as at the beginning', sound='squeak .2, water')),
  l('Most patients take the pill once a day.', .6, s('pill', 'The orange pill on a kitchen table, beside it the glass', 'detail', sound='clink 1', music='stop')),
  l('With a glass of water.', 3.4, s('drink', 'The pill is gone, the glass half empty. Newspaper, a steaming mug, morning light in the window. The drop sits beside the glass and closes its eyes', 'medium', sound='clink .1, room')),
]),
}
story = dict(type='mystery', seconds=240, brief=dict(
  thing='One chromosome in the blood cells of leukemia patients is far too small. One can see it under the microscope.',
  obvious='Block the broken switch. Against it: the body has about 500 switches with nearly the same slot.',
  witness='Nowell and Hungerford 1960, Janet Rowley 1972, the mouse experiment 1990, the first trial 1998 to 2001. Papers and reviews in facts.md.',
  verdict='The small chromosome was the cause. Open: why it breaks. Most cancers do not have one single switch.'),
  ideas=['A chromosome that is too small leads over a dining table in Chicago to a pill from Basel that most experts thought impossible, and when it fails, the lost piece shows the way to the next one.',
         'Elephants have far more cells than we do, so they should get far more cancer. Why do they not?',
         'A tumour that has outlived its dog by thousands of years, because it jumps from dog to dog.'],
  beats=[
   dict(id='thing', link='', what='1960: one chromosome in the cells of leukemia patients is far too small.', why='Tap water had made the cells swell, so chromosomes could be counted for the first time.', change='The question is there: cause or only damage?'),
   dict(id='story', link='therefore', what='Rowley finds that two chromosomes swapped their ends. This glues two genes together, and a growth switch is stuck on.', why='The break cut away the beginning of the switch, and that is where its brake was.', change='It is the cause. And one knows what has to be blocked.'),
   dict(id='test', link='but', what='Experts say a blocker would hit all 500 switches. The team in Basel finds one that does not. 53 of 54 patients have normal blood counts.', why='It grips the switch in the off position, and there the slots differ. Cancer cells depend on this one switch, healthy cells do not.', change='A pill works where nobody expected it.'),
   dict(id='twist', link='but', what='In some patients the cancer comes back. The next drug uses another pocket, at the back.', why='A copying mistake made the slot narrower. The pocket at the back belonged to the brake that was lost in the beginning.', change='The lost piece is replaced.'),
   dict(id='verdict', link='therefore', what='What is known and what is not. The patient takes the pill, with a glass of tap water.', why='Most cancers have many faults at once, this one has a single one.', change='The water from the beginning comes back.')])
story['idea'] = story['ideas'][0]
if __name__ == '__main__':
    w = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8'))
    w(D / 'story.json', story)
    w(D / 'reel.json', dict(kind='film', scenes=list(S), title='The pill that should not have worked', settings=dict(engine='three')))
    w(D / 'script.json', dict(title='The pill that should not have worked', voice='am_michael', speed=1.1, key_words=[], music='music/industrial_cinematic.mp3'))
    for k, (t, lines) in S.items():
        w(D / 'scenes' / k / 'script.json', dict(title=t, voice='am_michael', speed=1.1, key_words=[], say={'Ciba-Geigy': 'Seeba Guy-ghee'}, lines=lines))
        w(D / 'scenes' / k / 'reel.json', dict(kind='explainer', title=t, settings=dict(engine='three')))
    n = ' '.join(x[0] for _, L in S.values() for x in L); print(len(n.split()), 'words', sum(len(x[2].get('shots', [])) for _, L in S.values() for x in L if len(x) > 2), 'shots')
    (D / 'build').mkdir(exist_ok=True); (D / 'build/text.md').write_text('\n'.join(f'[{"; ".join(q["see"] for q in x[2].get("shots", []))}]\n{x[0]}\n' for _, L in S.values() for x in L), encoding='utf-8')
