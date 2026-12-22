# Is She In?

Listen to a beehive for its queen. Record the hive with a phone or open a file, and the page looks for the calls young queens make. It shows where they are, lets you hear them, and says "Cannot tell" when there is no evidence.

![The app with a tooting queen](submission/shots/1-toot.png)

## The problem

A beekeeper who wants to know whether a colony has its queen opens the hive and searches. In the days after a swarm that has a cost: opening the hive can disturb the way the colony keeps rival young queens apart ([Ramsey et al. 2020](https://doi.org/10.1038/s41598-020-66115-5)).

Several tools and papers say a missing queen can be heard in the ordinary hum. That was tested first, on open data, and it did not hold on hives the model had not met (see [Evaluation](#evaluation)). So this project uses a signal that does carry over: **queen piping**. A free young queen *toots*, and queens still sealed in their cells *quack*. Either one is direct evidence of a living queen.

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

@@HUM@@

The first three rows use NU-Hive, Open Source Beehives and UrBAN recordings (@@REC@@ recordings, 16 hives). The rest use the MSPB 2.0 sensor logs, where @@EV@@ inspections of @@EC@@ colonies noted no laying queen. That label was derived from the beekeepers' notes.

### Do the calls carry over? Yes, when they are loud enough

Five-fold test. Calls are grouped by source video and hive sound by hive, so nothing from a test video or test hive is seen in training. Real calls are mixed into real hive sound at a set loudness. Both methods are set to about one false alarm per hour.

@@CALLS@@

@@FALSE@@ The threshold was chosen on this same held-out sound, so expect a somewhat different rate elsewhere.

The mixing makes this a controlled test, not a field trial. One recording outside all training data (Gerard Allan, 2017) is found correctly, and the app opens with it.

**The hive check** has a cut-off of 0.25, chosen on held-out data. There it keeps 82% of true call clips and 92% of all hive sound, and it casts doubt on 67% of the noise that sets off a false call. The Gerard Allan recording passes narrowly, at about 0.27. The cut-off was lowered from 0.30 after that recording had been seen, so it is an outside test for the call detector but not for the hive check.

## Limitations

@@LIM@@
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
