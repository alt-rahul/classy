#!/bin/bash
# Submit submissions/submission.csv to Kaggle santa-2026 if it validates, beats our best Kaggle score,
# and at least $GAP minutes (default 50) have passed since our last submission. Auth is injected by the session proxy.
# Usage: bash src/kaggle_submit.sh "description"   (add FORCE=1 to skip the score check)
cd /home/user/classy/elf
F=submissions/submission.csv
LOG=store/logs/kaggle_submissions.log
API=https://www.kaggle.com/api/v1
TMP=$(mktemp -d)
OUT=$(python3 src/validate.py data/puzzles.csv $F)
echo "$OUT"
echo "$OUT" | grep -q "invalid 0" || { echo "NOT VALID, not submitting"; exit 1; }
LOCAL=$(echo "$OUT" | awk '{print $4}')
# 15 Dec: Kaggle's burst limit (429) is often still in force right after the public refresh's API calls and clears
# within a minute, so retry a 429 a few times instead of skipping the whole hour. Anything else still fails closed.
for TRY in 1 2 3 4; do
  CODE=$(curl -s --max-time 60 -w '%{http_code}' "$API/competitions/submissions/list/santa-2026" -o $TMP/subs.json) || { echo "list failed"; exit 1; }
  [ "$CODE" = "429" ] && [ $TRY -lt 4 ] || break
  echo "list HTTP 429 (try $TRY), retrying in 45 s"; sleep 45
done
if [ "$CODE" = "200" ]; then
read BEST AGE PENDING < <(python3 -I -c "
import json,datetime
d=json.load(open('$TMP/subs.json'))
sc=[int(s['publicScore']) for s in d if s.get('publicScore')]
now=datetime.datetime.now(datetime.timezone.utc)
ages=[(now-datetime.datetime.fromisoformat(s['date'].replace('Z','+00:00'))).total_seconds()/60 for s in d]
pend=sum(1 for s in d if s.get('status')=='pending')
print(min(sc) if sc else 10**9, int(min(ages)) if ages else 10**6, pend)")
elif [ "$CODE" = "429" ]; then
  # 22 Dec: the list stayed rate-limited for hours while uploads still worked. Read the state from our own log instead
  # (every submission goes through this script): best = lowest local score Kaggle accepted, age = minutes since the
  # last line, pending = 0 (scoring takes about a minute; the GAP check below still applies). A logged submission that
  # later failed scoring only makes best too low, which skips a submission (fails safe).
  echo "list HTTP 429 after 4 tries: reading the submission state from $LOG"
  read BEST AGE PENDING < <(python3 -I -c "
import re,datetime
best=last=None
for line in open('$LOG'):
    m=re.match(r'(\S+Z) local=(\d+) .*result=(.*)$', line.strip())
    if not m: continue
    t=datetime.datetime.fromisoformat(m.group(1).replace('Z','+00:00')); last=t if last is None or t>last else last
    if 'Successfully' in m.group(3): best=int(m.group(2)) if best is None else min(best,int(m.group(2)))
now=datetime.datetime.now(datetime.timezone.utc)
print(best if best is not None else 'x', int((now-last).total_seconds()/60) if last else 'x', 0)")
else
  echo "list HTTP $CODE, not submitting"; head -c 200 $TMP/subs.json; echo; exit 1
fi
echo "local $LOCAL, best kaggle $BEST, minutes since last submission $AGE, pending $PENDING"
# Fail closed (13 Dec fix): a rate-limited (429) list once left these empty, every check below errored as false and
# the script went on to upload. Never submit unless all four values are plain integers.
for v in "$LOCAL" "$BEST" "$AGE" "$PENDING"; do
  [[ "$v" =~ ^[0-9]+$ ]] || { echo "could not read submission state ('$v'), not submitting"; exit 1; }
done
GAP=${GAP:-50}
if [ "$AGE" -lt "$GAP" ]; then echo "last submission was $AGE min ago (<$GAP), not submitting"; exit 0; fi
if [ "$PENDING" -gt 0 ]; then echo "a submission is still pending, not submitting"; exit 0; fi
if [ -z "$FORCE" ] && [ "$LOCAL" -ge "$BEST" ]; then echo "not better than $BEST, not submitting"; exit 0; fi
SZ=$(stat -c %s $F); MT=$(stat -c %Y $F)
cp $F $TMP/submission.csv
for TRY in 1 2 3 4; do
  UC=$(curl -s --max-time 60 -w '%{http_code}' -X POST --form-string "fileName=submission.csv" "$API/competitions/santa-2026/submissions/url/$SZ/$MT" -o $TMP/up.json)
  [ "$UC" = "429" ] && [ $TRY -lt 4 ] || break
  echo "upload url HTTP 429 (try $TRY), retrying in 45 s"; sleep 45
done
URL=$(python3 -I -c "import json;print(json.load(open('$TMP/up.json'))['createUrl'])") || { echo "no upload url"; cat $TMP/up.json; exit 1; }
TOK=$(python3 -I -c "import json;print(json.load(open('$TMP/up.json'))['token'])")
curl -s --max-time 300 -X PUT -H "Content-Type: application/octet-stream" --data-binary @$TMP/submission.csv "$URL" -o /dev/null -w "upload %{http_code}\n"
RES=$(curl -s --max-time 60 -X POST --form-string "blobFileTokens=$TOK" --form-string "submissionDescription=${1:-auto} local $LOCAL" "$API/competitions/submissions/submit/santa-2026")
echo "$RES"
echo "$(date -u +%FT%TZ) local=$LOCAL prev_best=$BEST result=$RES" >> $LOG
rm -rf $TMP
