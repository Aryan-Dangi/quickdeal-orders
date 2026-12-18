# Samples

This folder holds output from a real scenario S1 to S11 run:

- `app.log`: copy of the project's app.log after the run (the original is git-ignored)
- `report.json`: written by menu option 9 at step S11

How to produce them:
```bash
python main.py --init          # answer yes if asked; set passwords for meera and karthik
python main.py                 # run steps S1 to S11 from the assessment brief, then 0 Exit
cp app.log samples/app.log     # Windows: copy app.log samples\app.log
cp report.json samples/report.json
```
