#!/bin/sh
echo "Content-Type: application/json"
echo ""
T=$(cat /etc/caldaia_token 2>/dev/null)
[ -n "$T" ] || { echo '{"ok":false,"msg":"token mancante"}'; exit 0; }
HA=$(cat /etc/caldaia_ha_url 2>/dev/null)
[ -n "$HA" ] || HA=http://homeassistant.local:8123
QS="$QUERY_STRING"
getv() { echo "$QS" | tr '&' '\n' | sed -n "s/^$1=//p" | head -n 1; }
addr=$(getv addr); size=$(getv size); val=$(getv val)
case "$addr" in [0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f]) ;; *) echo '{"ok":false,"msg":"indirizzo non valido"}'; exit 0;; esac
case "$size" in u8|u16) ;; *) echo '{"ok":false,"msg":"tipo non valido"}'; exit 0;; esac
case "$val" in ''|*[!0-9]*) echo '{"ok":false,"msg":"valore non valido"}'; exit 0;; esac
BODY=$(printf '{"parametro":"(0x%s, %s)","valore":%s}' "$addr" "$size" "$val")
timeout 30 busybox wget -q -O /tmp/caldaia_set_out.$$ --header="Authorization: Bearer $T" --header="Content-Type: application/json" --post-data="$BODY" "$HA/api/services/script/caldaia_scrivi_diretto" 2>/dev/null
if [ $? -eq 0 ]; then echo '{"ok":true}'; else echo '{"ok":false,"msg":"HA non raggiungibile"}'; fi
rm -f /tmp/caldaia_set_out.$$
