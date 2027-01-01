#!/bin/sh
echo "Content-Type: application/json"
echo ""
T=$(cat /etc/caldaia_token 2>/dev/null)
[ -n "$T" ] || { echo '{"ok":false,"msg":"token mancante"}'; exit 0; }
HA=$(cat /etc/caldaia_ha_url 2>/dev/null)
[ -n "$HA" ] || HA=http://homeassistant.local:8123
QS="$QUERY_STRING"
getv() { echo "$QS" | tr '&' '\n' | sed -n "s/^$1=//p" | head -n 1; }
on=$(getv on)
if [ "$on" = "get" ]; then
  R=$(timeout 10 busybox wget -q -O - --header="Authorization: Bearer $T" "$HA/api/states/input_boolean.caldaia_modifica_abilitata" 2>/dev/null)
  ST=$(printf '%s' "$R" | sed -n 's/.*"state": *"\([^"]*\)".*/\1/p' | head -n 1)
  [ -n "$ST" ] || ST=unknown
  printf '{"ok":true,"state":"%s"}\n' "$ST"
  exit 0
fi
case "$on" in 0|1) ;; *) echo '{"ok":false,"msg":"valore non valido"}'; exit 0;; esac
if [ "$on" = "1" ]; then SVC=turn_on; else SVC=turn_off; fi
BODY='{"entity_id":"input_boolean.caldaia_modifica_abilitata"}'
RESP=$(timeout 15 busybox wget -q -O - --header="Authorization: Bearer $T" --header="Content-Type: application/json" --post-data="$BODY" "$HA/api/services/input_boolean/$SVC" 2>/dev/null)
case "$RESP" in
  \[*) sh /usr/local/sbin/caldaia-snap.sh >/dev/null 2>&1; echo '{"ok":true}' ;;
  *) echo '{"ok":false,"msg":"HA non raggiungibile o errore"}' ;;
esac
