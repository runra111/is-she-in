# Is She In?

**Live page:** https://runra111.github.io/is-she-in/ | **Video:** https://youtu.be/LD6-bGWMQA4

Listen to a beehive for its queen. Record the hive with a phone or open a file, and the page looks for the calls young queens make. It shows where they are, lets you hear them, and says "Cannot tell" when there is no evidence.

![The app with a tooting queen](submission/shots/1-toot.png)

## The problem

A beekeeper who wants to know whether a colony has its queen opens the hive and searches. In the days after a swarm that has a cost: opening the hive can disturb the way the colony keeps rival young queens apart ([Ramsey et al. 2020](https://doi.org/10.1038/s41598-020-66115-5)).

Several tools and papers say a missing queen can be heard in the ordinary hum. That was tested first, on open data, and it did not hold on hives the model had not met (see [Evaluation](#evaluation)). A much larger study with 3,285 hives does better, AUROC 0.81 on unseen hives but 0.63 on unseen apiaries ([Abdollahi et al. 2026](https://arxiv.org/abs/2609.37845)), so the hum may carry some signal that 16 hives are too few to show. So this project uses a signal that does carry over: **queen piping**. A free young queen *toots*, and queens still sealed in their cells *quack*. Either one is direct evidence of a living queen.

It is meant for hobby and small-scale beekeepers, in the weeks around swarming.

## What the page does

1. Takes a recording from the microphone or a file. Sound never leaves the device.
2. Finds toots and quacks and draws the recording as a 3D frame of comb. Left to right is time, bottom to top is pitch, dark honey is loud, white caps are toots, red caps are quacks.
3. Shows a close-up of each call and which patches of sound the answer rests on.
4. Plays labelled reference sounds to compare by ear.
5. Suggests next steps, each with its source.
6. Declines to answer when the recording is silent, overloaded, unlike a hive, or simply holds no call.

It never says that a queen is missing.

## How it works

```
microphone / file -> 8 kHz mono -> 64-band spectrogram (150-2800 Hz) -> network -> calls -> answer
                                            |                                |
                                            +-> "is this a hive?" check      +-> hide-a-patch explanation
```

| Part | File |
|---|---|
| Decoding, microphone, playback | `app/js/audio.js` |
| Spectrogram | `app/js/dsp.js` |
| Network engine, plain JavaScript | `app/js/model.js` |
| Sliding windows, calls, pitch, explanation, hive check | `app/js/detect.js` |
| Background thread | `app/js/worker.js` |
| 3D comb (three.js), flat fallback | `app/js/comb.js`, `app/js/flat.js` |
| Wording, next steps, evidence charts | `app/js/copy.js` |
| Training and evaluation | `train/` |

**The network** has 71,148 parameters: four strided 2-D convolutions over time and pitch, then three 1-D convolutions over time. It gives a toot and a quack probability every 160 ms. It was trained from scratch in PyTorch on 44 real call clips from 13 online videos (36 toots, 8 quacks). They were mixed into real hive sound at varied loudness, speed and tone. Speech, street noise, synthetic engines and horns, and decoys pasted in the same way but holding no call teach it what to ignore. Batch normalisation is folded into the weights, which ship as a 139 kB int16 file. A unit test checks that the JavaScript engine agrees with PyTorch.

**The hive check** is a logistic regression on 128 numbers (average spectrum and its variation).

**The explanation** hides one patch of the spectrogram at a time, runs the network again, and records how far the score falls.

## Run and test

No build step and no server code. You need Node 20 or later for the local file server and the unit tests.

```
npm start            # http://127.0.0.1:8106/
npm test             # unit tests
npm run smoke        # browser test; needs Python, Playwright and Microsoft Edge
```

To deploy, publish the folder as static files. All paths are relative, so a sub-path such as GitHub Pages works.

To retrain, create a Python environment with `torch scikit-learn scipy numpy pandas imageio-ffmpeg`, fetch the data with the `train/get_*.py` scripts, then run `pipe_train.py` for folds 0 to 4 and `all`, `pipe_eval.py`, `control.py`, `gate.py`, `eval_hum.py`, `report.py`, `export.py` and `fill.py`. The raw results are in `docs/results/`. `fill.py` writes the numbers into this file and the Devpost text.

## Evaluation

### Can the hum tell? No

Scores are AUROC: 0.5 is guessing, 1.0 is perfect. Each row shows the better of two methods (extra trees, logistic regression).

| Test | AUROC (95% interval) |
|---|---|
| Random split, same hives in training and test | 1.00 (1.00 to 1.00) |
| Hives not in training | 0.49 (0.32 to 0.77) |
| Projects not in training | 0.34 (0.17 to 0.64) |
| MSPB, 92 colonies not in training | 0.52 (0.43 to 0.64) |
| MSPB, compared with neighbouring hives | 0.66 (0.54 to 0.77) |
| MSPB, compared with the hive's own past | 0.63 (0.49 to 0.75) |

The first three rows use NU-Hive, Open Source Beehives and UrBAN recordings (183 recordings, 16 hives). The rest use the MSPB 2.0 sensor logs, where 24 inspections of 13 colonies noted no laying queen. That label was derived from the beekeepers' notes.

### Do the calls carry over? Yes, when they are loud enough

Five-fold test. Calls are grouped by source video and hive sound by hive, so nothing from a test video or test hive is seen in training. Real calls are mixed into real hive sound at a set loudness. Both methods are set to about one false alarm per hour.

| Call against the hum | Toots found | Quacks found | Loudest-tone method, both |
|---|---|---|---|
| -6 dB | 92% | 28% | 5% |
| 0 dB | 97% | 47% | 9% |
| +6 dB | 100% | 47% | 12% |
| +12 dB | 100% | 53% | 15% |
| +20 dB | 95% | 44% | 26% |

**Control.** The mixing itself could give the calls away. So noise with the colour of each call, but none of its notes, was mixed in the same way at 6 dB. It sets the detector off 0% of the time. Before such decoys were added to the training it was 47%. The decoys are made the same way as this control, so it shows that the shortcut is closed and is not an independent test. Pieces of other hives set it off 2% of the time.

In 8.27 hours of sound from 16 hives with no known calls it raised 8 false alarms, about 1.0 per hour. The threshold was chosen on this same held-out sound, so expect a somewhat different rate elsewhere.

The mixing makes this a controlled test, not a field trial. One recording outside all training data (Gerard Allan, 2017) is found correctly, and the app opens with it.

**The hive check** has a cut-off of 0.25, chosen on held-out data. There it keeps 82% of true call clips and 92% of all hive sound, and it casts doubt on 67% of the noise that sets off a false call. The Gerard Allan recording passes narrowly, at about 0.27. The cut-off was lowered from 0.30 after that recording had been seen, so it is an outside test for the call detector but not for the hive check.

## Limitations

- Quacks are its weak side. There were 8 quack clips from 3 videos to learn from. It finds 47% of them at 6 dB above the hum, and gives 33% of those the right name. The rest it takes for toots.
- It hears young queens, in the days around a swarm. A laying queen is usually silent, so most recordings end in “cannot tell”.
- Away from a hive it is easily misled: 3 of 7 noisy places tested set off a false call, so record at the hive.
- The check for “not a hive” is rough. It turned away all speech but let 58% of street and room noise through.
- All 44 call clips came from 13 online videos. It has not been tested by beekeepers in the field.
- Up to 20 minutes per recording are analysed.
- Some phones process the microphone signal and may remove hive sound. The page asks the browser to turn this off and says so when it cannot.

It supports an inspection and does not replace one.

## Comparable work

- [Fourer and Orlowska 2022](https://hal.science/hal-03793759) built the call dataset and a research detector for toots and quacks. This project adds a tool people can use: on the device, with explanations and refusals.
- [Bee Health Guru](https://missoulacurrent.com/hive-health-app) is a phone app that reports several conditions, including queenlessness, from hive sound. This page answers one narrower question and publishes its error rates.
- The search for this project found no other browser tool that detects queen calls, but it was not exhaustive.

## Credits and licences

Code: MIT, Arnur Kuyanov. Data, audio, fonts and libraries: [docs/SOURCES.md](docs/SOURCES.md). The tooting example is CC BY-SA 4.0.

## AI use

The code, the training scripts and the texts were written with Claude Code (Anthropic) under the entrant's direction. The app itself calls no AI service; its two models were trained for this project and run in the browser.
