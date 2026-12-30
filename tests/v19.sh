#!/bin/bash
# acceptance test of the Zuluru appliance, on a booted machine
set -euo pipefail

result=${TKL_TEST_RESULT:?}
export TKL_TEST_APP_PASS=${TKL_TEST_APP_PASS:?}
web=/var/www/zuluru
base=https://www.example.com
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fail() { echo "zuluru: $*" >&2; exit 1; }
get() { curl -ksS -m 60 --resolve www.example.com:443:127.0.0.1 "$@"; }

for unit in apache2 mariadb cron postfix; do
    systemctl --quiet is-active $unit || fail "$unit not running"
done
for hook in 20regen-zuluru-secrets 40zuluru; do
    grep -q "\[$hook\] successfully completed" /var/log/inithooks.log || fail "$hook"
done
grep -qF -- "$TKL_TEST_APP_PASS" /var/log/inithooks.log && fail "password in the log"
[[ $(get -o /dev/null -w '%{http_code}' $base/users/login) == 200 ]] || fail "login page"

# versions
[[ $(php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;') == 8.3 ]] || fail "PHP of the command line"
[[ $(php -r "echo json_decode(file_get_contents('$web/vendor/composer/installed.json'),true)['dev'] ? 'dev' : 'prod';") == prod ]] \
    || fail "development packages"

# rights
[[ $(stat -c '%a %U %G' $web/config/.env) == '640 root www-data' ]] || fail "rights of .env"
[[ -z $(find $web -xdev ! -type l -perm -o+w -print -quit) ]] || fail "files writable by anybody"
[[ -z $(find $web/src $web/vendor $web/config $web/webroot/js -user www-data -print -quit) ]] \
    || fail "program writable by the web server"
grep -q 'DEBUG="false"' $web/config/.env || fail "debug mode"

# not for the web
for u in config/.env ../config/.env composer.json logs/error.log vendor/autoload.php \
    upload/ .htaccess src/Application.php; do
    get --path-as-is -o "$work/out" "$base/$u"
    grep -qE 'SQL_PASSWORD|"require"|ClassLoader|namespace App' "$work/out" && fail "/$u is served"
done
for u in installer/ installer/install 'login?x=/installer/' 'INSTALLER/'; do
    [[ $(get -o /dev/null -w '%{http_code}' "$base/$u") == 403 ]] || fail "installer: /$u"
done
echo '<?php echo "exec"."uted";' >$web/webroot/files/tkl-test.php
chmod 644 $web/webroot/files/tkl-test.php
get "$base/files/tkl-test.php" | grep -q executed && fail "PHP in files is executed"
rm $web/webroot/files/tkl-test.php

# periodic tasks, in the zone of the system
[[ $(mariadb -Ne "SELECT CONVERT_TZ('2027-01-01 12:00','UTC','Europe/Rome') IS NOT NULL") == 1 ]] || fail "time zones"
old=$(timedatectl show -p Timezone --value 2>/dev/null || readlink -f /etc/localtime | sed 's|/usr/share/zoneinfo/||')
ln -sfn /usr/share/zoneinfo/Europe/Rome /etc/localtime
rm -f $web/tmp/cron_scheduler.json
/usr/local/lib/turnkey-zuluru/cron || fail "periodic tasks"
grep -qx 'export APP_DEFAULT_TIMEZONE="Europe/Rome"' $web/config/.env || fail "time zone"
grep -q FinalizeGames $web/tmp/cron_scheduler.json || fail "periodic tasks not run"
[[ $(stat -c %U $web/tmp/cron_scheduler.json) == www-data ]] || fail "owner of the tasks"

python3 "$(dirname "$0")/league.py"

ln -sfn "/usr/share/zoneinfo/$old" /etc/localtime
/usr/local/lib/turnkey-zuluru/cron
grep -hE 'PHP (Fatal|Parse)' /var/log/apache2/error.log && fail "PHP errors"
grep -hE ' error: ' $web/logs/*.log 2>/dev/null | grep -v MethodNotAllowed && fail "errors of Zuluru"
echo ok >"$result"
