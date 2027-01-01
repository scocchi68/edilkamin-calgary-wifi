#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deploy della dashboard Caldaia su un NAS Linux/BusyBox (es. Iomega StorCenter ix2).

Copia via SSH/SCP (paramiko):
  - nas/caldaia-snap.sh                  -> /usr/local/sbin/caldaia-snap.sh (cron ogni minuto)
  - nas/cgi-bin/caldaia_set.sh           -> /var/www-redirect/cgi-bin/ (scrittura parametri)
  - nas/cgi-bin/caldaia_flag.sh          -> /var/www-redirect/cgi-bin/ (lettura/imposta flag modifica)
  - nas/site/index.html                  -> /var/www-redirect/dashboard/caldaia/index.html
  - token HA e URL HA                    -> /etc/caldaia_token, /etc/caldaia_ha_url

Variabili d'ambiente:
  NAS_HOST        host del NAS (obbligatorio)
  NAS_USER        utente SSH (default: root)
  NAS_PASS        password SSH (obbligatoria; se manca viene chiesta)
  HA_URL          URL Home Assistant visto dal NAS (default: http://homeassistant.local:8123)
  HA_TOKEN        token long-lived HA (oppure HA_TOKEN_FILE)
  HA_TOKEN_FILE   file contenente il token (default: /config/.caldaia_token)
  NAS_CRON_FILE   file cron di BusyBox (default: /etc/nas-ddns/cron/root; se non esiste salta il cron)

Dipendenze: pip install paramiko   (solo lato PC, il NAS non richiede nulla)
Nota BusyBox: alcuni comandi (wget -T, timeout applet) possono andare in segfault sul
kernel vecchio dello StorCenter: gli script usano `timeout N busybox wget -q`.
"""
import getpass
import hashlib
import os
import sys
import time

import paramiko

HERE = os.path.dirname(os.path.abspath(__file__))
REMOTE = {
    'snap': '/usr/local/sbin/caldaia-snap.sh',
    'set': '/var/www-redirect/cgi-bin/caldaia_set.sh',
    'flag': '/var/www-redirect/cgi-bin/caldaia_flag.sh',
    'page': '/var/www-redirect/dashboard/caldaia/index.html',
    'token': '/etc/caldaia_token',
    'ha_url': '/etc/caldaia_ha_url',
}
CRON_LINE = '* * * * * /usr/local/sbin/caldaia-snap.sh >/run/caldaia-snap.log 2>&1'


def conn(host, user, password):
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, username=user, password=password, timeout=10, allow_agent=False, look_for_keys=False)
    return c


def run(c, cmd, stdin_data=None, timeout=60):
    i, o, e = c.exec_command(cmd, timeout=timeout)
    if stdin_data is not None:
        i.write(stdin_data)
        i.channel.shutdown_write()
    rc = o.channel.recv_exit_status()
    return rc, o.read().decode('utf-8', 'replace'), e.read().decode('utf-8', 'replace')


def put_file(c, local_bytes, remote, mode):
    tmp = remote + '.tmp'
    cmd = 'mkdir -p "$(dirname "%s")" && cat > "%s" && chmod %o "%s" && mv -f "%s" "%s"' % (remote, tmp, mode, tmp, tmp, remote)
    rc, _, err = run(c, cmd, stdin_data=local_bytes)
    if rc != 0:
        raise SystemExit('upload fallito %s: %s' % (remote, err[:200]))
    _, out, _ = run(c, 'sha256sum "%s"' % remote)
    digest = out.split()[0] if out.strip() else ''
    if digest != hashlib.sha256(local_bytes).hexdigest():
        raise SystemExit('sha256 non corrispondente per %s' % remote)
    print('  %-40s %6d byte  sha256 OK  mode %o' % (remote, len(local_bytes), mode))


def main():
    host = os.environ.get('NAS_HOST')
    if not host:
        raise SystemExit('Imposta NAS_HOST (e NAS_USER/NAS_PASS)')
    user = os.environ.get('NAS_USER', 'root')
    password = os.environ.get('NAS_PASS') or getpass.getpass('Password SSH %s@%s: ' % (user, host))
    ha_url = os.environ.get('HA_URL', 'http://homeassistant.local:8123').rstrip('/')

    token = os.environ.get('HA_TOKEN', '').strip()
    if not token:
        tf = os.environ.get('HA_TOKEN_FILE', '/config/.caldaia_token')
        if os.path.exists(tf):
            token = open(tf, encoding='utf-8').read().strip()
    if not token:
        raise SystemExit('Token HA mancante: imposta HA_TOKEN o HA_TOKEN_FILE')

    files = [
        (os.path.join(HERE, 'caldaia-snap.sh'), REMOTE['snap'], 0o755),
        (os.path.join(HERE, 'cgi-bin', 'caldaia_set.sh'), REMOTE['set'], 0o755),
        (os.path.join(HERE, 'cgi-bin', 'caldaia_flag.sh'), REMOTE['flag'], 0o755),
        (os.path.join(HERE, 'site', 'index.html'), REMOTE['page'], 0o644),
    ]
    page = os.path.join(HERE, 'site', 'index.html')
    if not os.path.exists(page):
        raise SystemExit('Manca nas/site/index.html: esegui prima "python nas/build_dashboard.py"')

    c = conn(host, user, password)
    try:
        print('deploy su %s:' % host)
        put_file(c, token.encode(), REMOTE['token'], 0o600)
        put_file(c, (ha_url + '\n').encode(), REMOTE['ha_url'], 0o644)
        for local, remote, mode in files:
            put_file(c, open(local, 'rb').read(), remote, mode)

        cron_file = os.environ.get('NAS_CRON_FILE', '/etc/nas-ddns/cron/root')
        rc, out, _ = run(c, 'cat "%s" 2>/dev/null' % cron_file)
        if rc != 0 or not out.strip():
            print('cron file %s assente: salto configurazione cron' % cron_file)
        elif 'caldaia-snap.sh' in out:
            print('cron gia presente in %s' % cron_file)
        else:
            run(c, 'cp -p "%s" "%s.bak-caldaia-%s"' % (cron_file, cron_file, time.strftime('%Y%m%d-%H%M%S')))
            newc = out.rstrip('\n') + '\n' + CRON_LINE + '\n'
            rc2, _, err2 = run(c, 'cat > "%s"' % cron_file, stdin_data=newc.encode())
            print('cron aggiornato rc=%d %s' % (rc2, err2[:100]))

        rc, out, err = run(c, 'sh /usr/local/sbin/caldaia-snap.sh; echo snap_rc=$?; ls -la /var/www-redirect/dashboard/caldaia/ 2>/dev/null; head -c 300 /var/www-redirect/dashboard/caldaia/data.json 2>/dev/null; echo')
        print(out)
        if err.strip():
            print('stderr:', err[:300])
    finally:
        c.close()


if __name__ == '__main__':
    main()
