#!/bin/sh
# caldaia-snap.sh - aggiorna /var/www-redirect/dashboard/caldaia/data.json e storico.csv dai sensori HA
T=$(cat /etc/caldaia_token 2>/dev/null)
[ -n "$T" ] || exit 1
# URL di Home Assistant: /etc/caldaia_ha_url (scritto dal deploy) oppure default
HA=$(cat /etc/caldaia_ha_url 2>/dev/null)
[ -n "$HA" ] || HA=http://homeassistant.local:8123
D=/var/www-redirect/dashboard/caldaia
OUT=$D/data.json
TMP=$D/.data.tmp
get() { timeout 8 busybox wget -q -O - --header="Authorization: Bearer $T" "$HA/api/states/$1" 2>/dev/null; }
st() { get "$1" | sed -n 's/.*"state": *"\([^"]*\)".*/\1/p' | head -n 1; }
TS=$(date '+%d/%m/%Y %H:%M:%S')
STATE=$(st sensor.stato_caldaia)
RICHIESTA=$(st binary_sensor.richiesta_caldaia_cronotermostati)
MODIFICA=$(st input_boolean.caldaia_modifica_abilitata)
LOG=$(st input_boolean.log_caldaia)
PROG=$(st sensor.stato_programmazione_caldaia)
SERIALE=$(st switch.caldaia_seriale)
CG=$(st binary_sensor.cronotermostato_giorno)
CN=$(st binary_sensor.cronotermostato_notte)
CT=$(st binary_sensor.cronotermostato_taverna)
CL=$(get climate.edilkamin)
CSTATE=$(printf '%s' "$CL" | sed -n 's/.*"state":"\([^"]*\)".*/\1/p' | head -n 1)
CSET=$(printf '%s' "$CL" | sed -n 's/.*"temperature":\([0-9.-]*\).*/\1/p' | head -n 1)
CCUR=$(printf '%s' "$CL" | sed -n 's/.*"current_temperature":\([0-9.-]*\).*/\1/p' | head -n 1)
CACT=$(printf '%s' "$CL" | sed -n 's/.*"hvac_action":"\([^"]*\)".*/\1/p' | head -n 1)
TM_SH=''; SET_SH=''; POT_SH=''; CONS_SH=''
{
  printf '{"ts":"%s","state":"%s","richiesta":"%s","modifica":"%s","log":"%s","programma":"%s","seriale":"%s","crono":{"giorno":"%s","notte":"%s","taverna":"%s"},"clima":{"state":"%s","set":"%s","cur":"%s","action":"%s"},"s":{' \
    "$TS" "$STATE" "$RICHIESTA" "$MODIFICA" "$LOG" "$PROG" "$SERIALE" "$CG" "$CN" "$CT" "$CSTATE" "$CSET" "$CCUR" "$CACT"
  sep=''
  for k in tm tm_num set tfumi cand_1bd cand_16e tb potenza aria pascal consumo_reale consumo autonomia flag_on flag_16 ora start_ac pell_kg kg time_go_p1 time_go_p2 time_go_p3 time_go_p4 time_go_p5; do
    v=$(st sensor.calgary_$k)
    case "$k" in
      tm_num) TM_SH="$v";;
      set) SET_SH="$v";;
      potenza) POT_SH="$v";;
      consumo_reale) CONS_SH="$v";;
    esac
    printf '%s"%s":"%s"' "$sep" "$k" "$v"
    sep=','
  done
  P=$(timeout 10 busybox wget -q -O - --header="Authorization: Bearer $T" "$HA/api/states/sensor.caldaia_parametri" 2>/dev/null)
  PTS=$(printf '%s' "$P" | sed -n 's/.*"state": *"\([^"]*\)".*/\1/p')
  VALS=$(printf '%s' "$P" | sed -n 's/.*"vals": *\({[^}]*}\).*/\1/p')
  [ -z "$VALS" ] && VALS='{}'
  printf '},"params_ts":"%s","vals":%s}\n' "$PTS" "$VALS"
} > "$TMP" && mv -f "$TMP" "$OUT"
touch "$D/storico.csv"
printf '%s;%s;%s;%s;%s;%s\n' "$TS" "$STATE" "$TM_SH" "$SET_SH" "$POT_SH" "$CONS_SH" >> "$D/storico.csv"
tail -n 2880 "$D/storico.csv" > "$D/.st.tmp" && mv -f "$D/.st.tmp" "$D/storico.csv"
