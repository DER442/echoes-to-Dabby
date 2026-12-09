# ECHOES — status report (honest)

Setup: `conda env create -f environment.yml && conda activate echoes`
Run tests: `python -m pytest -q`  (23 pass)
(`requirements.txt` is kept as a pip-only alternative.)

## Complete and tested
| Phase | Module(s) | Notes |
|---|---|---|
| 3 MIDI | midi_reader, midi_parser, note_mapper | tempo map, velocity-0 offs, overlapping notes, CC64, drum channel skipped, 88-key geometry |
| 3/6 timing | midi_scheduler | event timeline + `PlaybackClock` (absolute, no incremental drift, pause/seek/speed). Swap its time source for the audio stream's sample counter |
| 5 Fingering | hand_splitter, fingering_optimizer, fingering, hand_position | Viterbi hand split; DP finger assignment (thumb-under/over, chords, black keys, stretch); palm-position timeline |
| 4 (partial) | sample_mapper, sample_decoder, ncw_loader | explicit JSON zone map (never guessed), WAV decode, NCW detection |

Known limits: fingering uses a heuristic cost model (not trained on real fingering data);
held notes that overlap later onsets are not considered; hand split is beam-1 Viterbi.

## NOT implemented (needs assets and/or substantial work)
- **NCW decoding**: not done. Export samples from Kontakt to WAV/FLAC and write a zone JSON from the NKI.
- piano_engine, voice_manager, audio_mixer (realtime playback, pedal, release, polyphony)
- Blender scene, grand piano, character, rig, IK, facial animation, cloth/hair
- Camera system, PySide6 UI, environment effects
- Required assets: licensed/original character + piano models (.blend/.fbx/.glb), your reference image, exported samples.
