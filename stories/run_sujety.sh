#!/bin/bash
cd "$(dirname "$0")"; export GIGA_KEY="$1"; shift
for p in "$@"; do
  [ -f "results/sujety_$p.json" ] && continue
  echo "== $p $(date +%H:%M)"
  python3 -I -u code/sujet.py "$p" 110 30 > "results/sujet_$p.log" 2>&1 || { echo "ОШИБКА $p: $(tail -n 1 results/sujet_$p.log | cut -c1-200)"; continue; }
  python3 -I -u code/values.py "$p" >> "results/sujet_$p.log" 2>&1 || echo "колонка ценностей не посчиталась: $p"
  grep -E "проверено|вопросов о связи" "results/sujet_$p.log" | cut -c1-160
done
echo "ВСЕ $(date +%H:%M)"
